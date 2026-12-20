"""Halve chosen textures of a finished native Halo 3 map by dropping their top mip level.

Written 2026-12-12 (user: "Yes, both maps", approving room for the five Reach layouts' missing Forge World pieces on Forge
Gulch and Forge Cove by halving the largest textures). Every halved texture keeps its own authored smaller levels: the
new base is the old second level, byte for byte, so nothing is re-encoded or resampled; only the full-size level goes.
Only single-image 2D textures with at least two mips stored in one resource segment are taken (arrays, cubes,
volumes and single-mip textures are refused, not resampled). Each new chain is untiled again and compared with the old
levels it came from before the map is written. Resource IDs stay; the bitmap rows (size, mips, byte count) and the
resource control (size, width, height, mips) follow; per-manifest residency sizes and the local pages are repacked as
narrow_gray_textures.py does. The original map is never edited; the output is a new file, checked against the original
Xbox 360 budget.
Usage: halve_textures.py <map> <output> --bitmaps <tag index>,... --report out.json [--reserve 0x80000] [--xex default.xex]
"""
import argparse, hashlib, json, struct
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from map_builder import MapBuilder
from cache_registry import CacheRegistry
from build_scenario_checkpoint import resource_salt
from resource_reader import Resource
from cache_reader import Cache
from xbox_bitmap import tile_base, untile_base
from xbox_mip_chain import layout, tile_chain
from console_cache_limits import inspect_native_budget

ROOT = Path(__file__).resolve().parents[4]
FORMATS = (11, 14, 15, 16, 22, 26, 28, 33)      # the formats xbox_mip_chain can tile


def geometry(fmt):
    bpb = 2 if fmt == 22 else 4 if fmt in (11, 26) else 8 if fmt in (14, 28) else 16
    return bpb, (1 if fmt in (11, 22, 26, 28) else 4), (4 if fmt in (11, 26) else 2)


def untile_levels(raw, w, h, count, fmt):
    """Logical (linear, little-endian) bytes of every level, the inverse of tile_chain/tile_base."""
    if count == 1:
        return [untile_base(raw, w, h, fmt)]
    bpb, extent, swap = geometry(fmt)
    rows, _ = layout(w, h, count, bpb, extent)
    data = np.frombuffer(raw, dtype=np.uint8)
    out = []
    for pos, length in rows:
        blocks = data[pos.reshape(-1, 1) + np.arange(bpb)]
        out.append(blocks.reshape(-1, bpb // swap, swap)[:, :, ::-1].tobytes())
    return out


def halve(raw, w, h, count, fmt):
    levels = untile_levels(raw, w, h, count, fmt)
    nw, nh, n = w // 2, h // 2, count - 1
    payload = b''.join(levels[1:])
    new = tile_chain(payload, nw, nh, n, fmt) if n > 1 else tile_base(payload, nw, nh, fmt)
    if untile_levels(new, nw, nh, n, fmt) != levels[1:]:
        raise ValueError('halved chain does not read back as the old levels')
    return new, nw, nh, n


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('map', type=Path); p.add_argument('output', type=Path)
    p.add_argument('--bitmaps', required=True, help='bitmap tag indices (decimal), comma separated')
    p.add_argument('--report', type=Path, required=True)
    p.add_argument('--reserve', type=lambda v: int(v, 0), default=0x80000, help='new metadata space (multiple of 0x10000)')
    p.add_argument('--xex', type=Path, default=Path('C:/Programming/GitHub/OpenH3M/.local/xenia-canary/game-local/default.xex'))
    a = p.parse_args()
    for out in (a.output, a.report):
        if out.exists() or not out.resolve().is_relative_to(ROOT):
            raise SystemExit('outputs must be new paths inside the repository')
    wanted = [int(x) for x in a.bitmaps.split(',') if x.strip()]
    salt = resource_salt(a.xex)
    b = MapBuilder(str(a.map), a.reserve)
    r = CacheRegistry(b, salt)
    recyclable = r.recycle_old_tables()
    c = b.cache
    changes, deltas = [], {}
    for i in wanted:
        t = c.tags.get(i)
        if not t or t['group'] != 'bitm':
            raise ValueError('not a bitmap tag: %d' % i)
        rows, hws = c.block(t['offset'] + 0x60, 0x30), c.block(t['offset'] + 0x8C, 8)
        if len(rows) != 1 or len(hws) != 1:
            raise ValueError('%d: only single-image bitmaps are halved' % i)
        row = rows[0]
        w, h = c.unpack('hh', row + 4)
        depth, kind, fmt = c.data[row + 8], c.unpack('h', row + 0xA)[0], c.unpack('h', row + 0xC)[0]
        count = c.data[row + 0x14] + 1
        if depth != 1 or kind != 0 or fmt not in FORMATS or count < 2 or (w & (w - 1)) or (h & (h - 1)) or min(w, h) < 64:
            raise ValueError('%d: %dx%d depth %d type %d format %d mips %d cannot be halved losslessly' % (i, w, h, depth, kind, fmt, count))
        rid = c.u(hws[0]) & 65535
        old = Resource(c, c.u(hws[0]))
        if old.unpack('I', 20)[0] or old.fix != {0xC: 0x40000000, 0x34: 0x20000000} or len(old.data) != 64:
            raise ValueError('%d: resource is not one segment' % i)
        if old.unpack('HHBB', 0x28) != (w, h, 1, count):
            raise ValueError('%d: resource control disagrees with the bitmap row' % i)
        size = old.unpack('I', 0)[0]
        raw, nw, nh, n = halve(old.raw[0][:size], w, h, count, fmt)
        if rid in deltas:
            raise ValueError('resource shared between bitmaps')
        control = bytearray(old.data)
        struct.pack_into('>I', control, 0, len(raw))
        struct.pack_into('>HHBB', control, 0x28, nw, nh, 1, n)
        old_salt = bytes(r.resources[rid * 64 + 16:rid * 64 + 18])
        r.add_resource((t['salt'] << 16) | i, 'bitmap_texture_interop_resource',
                       dict(control=bytes(control), raw=raw, root=52, fixups=[(12, 0x40000000), (52, 0x20000000)],
                            interops=[(0x20000034, 2)]))
        replacement = r.resources[-64:]
        replacement[16:18] = old_salt
        del r.resources[-64:]
        r.resources[rid * 64:(rid + 1) * 64] = replacement
        b.put(r.address(row + 4), 'hh', nw, nh)
        b.put(r.address(row + 0x14), 'B', n - 1)
        b.put(r.address(row + 0x1C), 'I', len(raw))
        deltas[rid] = len(raw) - size
        changes.append(dict(bitmap=i, format=fmt, before='%dx%d/%d' % (w, h, count), after='%dx%d/%d' % (nw, nh, n),
                            bytes_before=size, bytes_after=len(raw)))
    # per-manifest residency sizes follow the resources each manifest holds (as narrow_gray_textures.py)
    updates = []
    schema = ET.parse(Path(__file__).resolve().parents[1] / 'reference/plugins/zone.xml').getroot()
    for field in schema:
        if field.tag.lower() != 'tagblock' or 'Manifest' not in field.get('name', ''):
            continue
        for manifest in c.block(r.zone + int(field.get('offset'), 0), 120):
            for category in range(4):
                words = [c.u(x) for x in c.block(manifest + category * 12, 4)]
                delta = sum(d for rid, d in deltas.items() if rid // 32 < len(words) and words[rid // 32] & (1 << (rid % 32)))
                if delta:
                    updates.append((r.address(manifest + 48 + category * 4), c.u(manifest + 48 + category * 4) + delta))
    # repack the local pages: unreferenced pages dropped, identical stored pages kept once
    used = set()
    for at in range(0, len(r.resources), 64):
        li = struct.unpack_from('>h', r.resources, at + 34)[0]
        if li >= 0:
            used.update(x for x in struct.unpack_from('>hh', r.locations, li * 16) if x >= 0)
    start = (c.u(0x484) + c.u(0x470)) & 0xffffffff
    source = c.data[start:start + c.u(0x488)] + b.raw
    packed, by_hash, dropped = bytearray(), {}, 0
    for pi in range(len(r.pages) // 88):
        at = pi * 88
        if struct.unpack_from('>h', r.pages, at + 4)[0] != -1:
            continue
        offset, size = struct.unpack_from('>II', r.pages, at + 8)
        if pi not in used:
            struct.pack_into('>III', r.pages, at + 8, 0, 0, 0); dropped += 1; continue
        if offset + size > len(source):
            raise ValueError('page outside raw section')
        data = bytes(source[offset:offset + size])
        key = hashlib.sha256(data).digest(), size
        if key not in by_hash:
            packed.extend(bytes((-len(packed)) % 4096))
            by_hash[key] = len(packed)
            packed.extend(data)
        struct.pack_into('>I', r.pages, at + 8, by_hash[key])
    packed.extend(bytes((-len(packed)) % 4096))
    b.compacted_raw = packed
    r.finalize()
    for address, value in updates:
        b.put(address, 'I', value)
    metadata_used = b.used
    payload = b.finish(salt)
    b.close()
    a.output.write_bytes(payload)
    check = Cache(str(a.output))
    try:
        budget = inspect_native_budget(check, a.output)
    finally:
        check.close()
    report = dict(source=str(a.map), output=str(a.output), source_bytes=a.map.stat().st_size, output_bytes=len(payload),
                  sha256=hashlib.sha256(payload).hexdigest(), halved=changes, texture_bytes_saved=-sum(deltas.values()),
                  unreferenced_pages_dropped=dropped, metadata_reserve=a.reserve, metadata_used=metadata_used,
                  recyclable_bytes=recyclable, recycled_bytes=getattr(b, 'recycled', 0),
                  within_360_limit=budget['file']['within_limit'], budget=budget)
    a.report.write_text(json.dumps(report, indent=1))
    print(json.dumps({k: report[k] for k in ('source_bytes', 'output_bytes', 'texture_bytes_saved', 'metadata_used',
                                              'within_360_limit')}), len(changes), 'halved')


if __name__ == '__main__':
    main()
