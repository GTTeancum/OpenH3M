"""Stage new retail tag/resource tables and explicit BSP residency manifests."""
import hashlib
import struct
import zlib
import xml.etree.ElementTree as ET
from pathlib import Path
from string_ids import StringTable


class CacheRegistry:
    def __init__(self, builder, salt):
        if len(salt) != 34:
            raise ValueError('Expected the retail 34-byte resource hash salt')
        self.builder, self.cache, self.salt = builder, builder.cache, salt
        c = self.cache
        self.zone = next(t['offset'] for t in c.tags.values() if t['group'] == 'zone')
        self.play = next(t['offset'] for t in c.tags.values() if t['group'] == 'play')
        self.index = c.pointer(c.u(16))
        self.first_tag = c.u(self.index + 8)
        at = c.pointer(c.u(self.index + 12))
        self.tags = bytearray(c.data[at:at + self.first_tag * 8])
        self.resources = self.table(self.zone + 0x58, 64)
        self.first_resource = len(self.resources) // 64
        self.pages = self.table(self.play + 0x18, 88)
        self.locations = self.table(self.play + 0x30, 16)
        self.streaming = self.table(self.play + 0x24, 16)
        schema = ET.parse(Path(__file__).resolve().parents[1] / 'reference/plugins/zone.xml').getroot()
        self.control_field = self.zone + int(next(f for f in schema if f.get('name') == 'Native Resource Control Data').get('offset'), 0)
        at = c.pointer(c.u(self.control_field + 12))
        self.control = bytearray(c.data[at:at + c.u(self.control_field)])
        strings = StringTable(c)
        self.types = {strings.text(c.u(row + 24)): i for i, row in enumerate(c.block(self.zone + 4, 28))}
        self.manifest_field = self.zone + int(next(f for f in schema if f.get('name') == 'Static BSP Zone Manifests').get('offset'), 0)
        self.added_bytes = 0
        # Exact contributions keyed by pre-compaction resource index. Copiers
        # bypassing add_resource make no entry and must never be guessed.
        self.added_resource_bytes = {}
        self.closed = False

    def recycle_old_tables(self):
        """Opt-in (2026-12-11): the tables finalize() rewrites (resources, pages, streaming, locations, control data, tag
        index) are copied into this registry at load; their old copies in the map become dead once finalize() repoints
        the fields, so the builder may hand their space to new allocations. Returns the bytes made available."""
        c, b, total = self.cache, self.builder, 0
        for field, stride in ((self.zone + 0x58, 64), (self.play + 0x18, 88), (self.play + 0x24, 16), (self.play + 0x30, 16)):
            if b.recycle(c.u(field + 4), c.u(field) * stride):
                total += c.u(field) * stride
        if b.recycle(c.u(self.control_field + 12), c.u(self.control_field)):
            total += c.u(self.control_field)
        if b.recycle(c.u(self.index + 12), self.first_tag * 8):
            total += self.first_tag * 8
        return total

    def table(self, offset, stride):
        return bytearray(b''.join(self.builder.read(self.address(x), stride) for x in self.cache.block(offset, stride)))

    def address(self, offset):
        return offset - self.cache.start + self.cache.base

    def newtag(self, group, payload):
        if self.closed:
            raise ValueError('Registry already finalized')
        index = len(self.tags) // 8
        if index >= 65535:
            raise ValueError('Retail tag index exhausted')
        address = self.builder.alloc(payload)
        salt = 0x9000
        self.tags.extend(struct.pack('>HHI', self.cache.groups.index(group), salt, address))
        return (salt << 16) | index, address

    def add_resource(self, owner, type_name, resource):
        if self.closed:
            raise ValueError('Registry already finalized')
        index = owner & 65535
        if index >= len(self.tags) // 8:
            raise ValueError('Resource owner tag does not exist')
        group, tag_salt = struct.unpack_from('>HH', self.tags, index * 8)
        if tag_salt != owner >> 16:
            raise ValueError('Resource owner salt mismatch')
        rid, page, location = len(self.resources) // 64, len(self.pages) // 88, len(self.locations) // 16
        if rid >= 65535 or page >= 32767 or location >= 32767:
            raise ValueError('Retail resource index exhausted')
        control, raw = resource['control'], resource['raw']
        sound = type_name == 'sound_resource_definition'
        if sound and (control or resource['root'] != 0 or resource['interops']
                      or resource['fixups'] != [(12, 0x40000000)]):
            raise ValueError('Unexpected sound resource layout')
        # Native sound resources serialize no control bytes. Their single fixup
        # addresses the data pointer in the runtime-created 20-byte dataref.
        control_size = 20 if sound else len(control)
        if not 0 <= resource['root'] < control_size:
            raise ValueError('Resource root outside control payload')
        for at, target in resource['fixups']:
            segment, offset = target & 0xe0000000, target & 0x1fffffff
            bound = len(control) if segment == 0x20000000 else len(raw) if segment == 0x40000000 else -1
            if not 0 <= at <= control_size - 4 or not 0 <= offset < bound:
                raise ValueError('Invalid new resource fixup')
        reused = None
        if raw and getattr(self, 'reuse_identical_pages', False):
            # opt-in (2026-12-11, Chateau pieces on the installed Forge Gulch): a new resource whose bytes equal an
            # existing local page's whole content (same salted SHA-1 and size) points at that page instead of a copy
            if not hasattr(self, '_page_index'):
                self._page_index = {}
                for j in range(len(self.pages) // 88):
                    e = self.pages[j * 88:(j + 1) * 88]
                    if struct.unpack_from('>h', e, 4)[0] == -1:
                        self._page_index.setdefault((bytes(e[24:44]), struct.unpack_from('>I', e, 16)[0]), j)
            reused = self._page_index.get((hashlib.sha1(self.salt + raw).digest(), len(raw)))
            if reused is not None:
                page = reused
                self.reused_page_bytes = getattr(self, 'reused_page_bytes', 0) + len(raw)
        if raw and reused is None:
            compressed = zlib.compress(raw)[2:-4]
            offset = self.builder.append_raw(compressed)
            entry = bytearray(88)
            struct.pack_into('>hBBhhIIII', entry, 0, 0, 1, 0, -1, 0, offset, len(compressed), len(raw), zlib.crc32(raw) ^ 0xffffffff)
            entry[24:84] = b''.join(hashlib.sha1(self.salt + x).digest() for x in (raw, raw[:1024], raw[-1024:]))
            struct.pack_into('>hh', entry, 84, 1, -1)
            self.pages.extend(entry)
            if hasattr(self, '_page_index'):
                self._page_index.setdefault((bytes(entry[24:44]), len(raw)), page)
        # Empty render controls are real resources, not empty enabled pages.
        # Shipping Blackout/Midship/etc. serialize their 48-byte controls with
        # both page indices -1 and flags zero. Elongation has the same shape.
        self.locations.extend(struct.pack('>hhIIhh', page if raw else -1, -1, 0, 0, -1, -1))
        row = bytearray(64)
        row[:4] = self.cache.groups[group].encode('ascii')
        struct.pack_into('>I', row, 12, owner)
        resource_salt = 0x9100
        struct.pack_into('>HBBIIIHhI', row, 16, resource_salt, self.types[type_name], 2,
                         0 if sound else len(self.control), len(control), 0 if sound else 0xffffffff,
                         1 if raw else 0, location, 0x20000000 | resource['root'])
        for field, pairs in ((40, resource['fixups']), (52, resource['interops'])):
            data = b''.join(struct.pack('>II', *pair) for pair in pairs)
            struct.pack_into('>III', row, field, len(pairs), self.builder.alloc(data) if data else 0, 0)
        self.control.extend(control)
        self.resources.extend(row)
        self.added_bytes += len(raw)
        self.added_resource_bytes[rid] = len(raw)
        return (resource_salt << 16) | rid

    def finalize(self, bsp_index=0):
        if self.closed:
            raise ValueError('Registry already finalized')
        manifests = self.cache.block(self.manifest_field, 120)
        if not 0 <= bsp_index < len(manifests):
            raise ValueError('Selected BSP has no static residency manifest')
        b = self.builder
        self.stage_simulation_definitions()
        for at, stride, payload in ((self.zone + 0x58, 64, self.resources),
                                   (self.play + 0x18, 88, self.pages),
                                   (self.play + 0x24, 16, self.streaming),
                                   (self.play + 0x30, 16, self.locations)):
            b.put(self.address(at), 'III', len(payload) // stride, b.alloc(payload), 0)
        b.put(self.address(self.control_field), 'I', len(self.control))
        b.put(self.address(self.control_field + 12), 'I', b.alloc(self.control))
        b.put(self.address(self.index + 8), 'II', len(self.tags) // 8, b.alloc(self.tags))
        manifest = manifests[bsp_index]
        for field, indices in ((0, range(self.first_resource, len(self.resources) // 64)),
                               (0x54, range(self.first_tag, len(self.tags) // 8)),
                               (0x60, range(self.first_tag, len(self.tags) // 8))):
            if not indices:
                continue
            bits = self.table(manifest + field, 4)
            required = (indices[-1] // 32 + 1) * 4
            bits.extend(bytes(max(0, required - len(bits))))
            for index in indices:
                at = (index // 32) * 4
                value = struct.unpack_from('>I', bits, at)[0]
                mask = 1 << (index % 32)
                if field in (0x54, 0x60):
                    group, _, address = struct.unpack_from('>HHI', self.tags, index * 8)
                    value = value & ~mask if group == 65535 or not address else value | mask
                else:
                    value |= mask
                struct.pack_into('>I', bits, at, value)
            b.put(self.address(manifest + field), 'III', len(bits) // 4, b.alloc(bits), 0)
        b.put(self.address(manifest + 0x30), 'I', self.cache.u(manifest + 0x30) + self.added_bytes)
        self.closed = True

    def stage_simulation_definitions(self):
        """Keep definitions sorted for the original engine's binary-search encoder."""
        schema = ET.parse(Path(__file__).resolve().parents[1] / 'reference/plugins/scnr.xml').getroot()
        field = next(x for x in schema if x.get('name') == 'Simulation Definition Table')
        scenario = next(t['offset'] for t in self.cache.tags.values() if t['group'] == 'scnr')
        at = scenario + int(field.get('offset'), 0)
        original = self.table(at, 4)
        payload = bytearray(b''.join(original[j:j + 4] for j in range(0, len(original), 4)
            if struct.unpack_from('>H', self.tags, (struct.unpack_from('>I', original, j)[0] & 65535) * 8)[0] != 65535))
        groups = {'bipd', 'vehi', 'weap', 'eqip', 'garb', 'proj', 'scen', 'mach',
                  'ctrl', 'lifi', 'ssce', 'bloc', 'crea', 'term', 'efsc', 'effe', 'jpt!'}
        self.simulation_added = []
        for index in range(self.first_tag, len(self.tags) // 8):
            group, salt, address = struct.unpack_from('>HHI', self.tags, index * 8)
            if group == 65535 or not address:
                continue
            if self.cache.groups[group] in groups:
                datum = (salt << 16) | index
                payload.extend(struct.pack('>I', datum))
                self.simulation_added.append(datum)
        values = sorted(set(struct.unpack('>' + 'I' * (len(payload) // 4), payload)))
        if len(values) > 4095:
            raise ValueError('Simulation definitions exceed the native 12-bit wire index')
        # 82425660 searches with 8234D568: signed 32-bit (key - element).
        # Check that exact comparison, including wraparound, for every entry.
        for expected, key in enumerate(values):
            lo, hi = 0, len(values)
            while lo < hi:
                mid = (lo + hi) // 2
                delta = ((key - values[mid] + 0x80000000) & 0xffffffff) - 0x80000000
                if delta == 0:
                    break
                if delta < 0:
                    hi = mid
                else:
                    lo = mid + 1
            else:
                raise ValueError(f'Simulation datum {key:08x} fails native binary search')
            if mid != expected:
                raise ValueError('Simulation lookup returned the wrong wire index')
        payload = b''.join(struct.pack('>I', value) for value in values)
        if payload != original:
            self.builder.put(self.address(at), 'III', len(payload) // 4, self.builder.alloc(payload), 0)
