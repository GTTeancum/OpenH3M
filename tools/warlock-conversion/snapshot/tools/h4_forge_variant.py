"""Read original Halo 4 (MCC) Forge layouts (BLF mvar chunk, major version 50) without modifying the source files.

Written 2026-12-11 for Relay (ca_forge_bonanza_relay.mvar) on the Impacted conversion. The bit layout follows the
published description in Sopitive/HaloMapStudio's docs and h4 codec (derived there from halo4.dll and checked against
the shipped variants); this is an independent reader built on that description and checked here against Relay itself
(object count, label table, quota table end, world bounds). Unknown tails fail closed.
"""
import math
import struct

from reach_forge_variant import Bits, chunks, labels

SLOTS = 651


def axis_bits(extents):
    step2 = 2 * (0.0083333338 / 2 ** (21 - 16))
    out = []
    for e in extents:
        v = min(0x400000, math.ceil(e / step2))
        out.append(0 if v <= 0 else min(26, (v - 1).bit_length()))
    return out


def read_header(bits):
    content_type = bits.read(4) - 1
    bits.read(32 + 4 * 64)
    activity, mode, engine = bits.read(2), bits.read(3), bits.read(3)
    bits.read(32 + 8)
    for _ in range(2):
        bits.read(64 + 64)
        bits.string(16)
        bits.read(1)
    title, description = bits.string(128, True), bits.string(128, True)
    if content_type in (3, 4):
        bits.read(32)
    elif content_type == 6:
        bits.read(8)
    if activity == 2:
        bits.read(16)
    if engine == 3:
        bits.read(8 + 2 + 2 + 8 + 32)
    elif engine == 4:
        bits.read(2 + 32)
    return content_type, title, description


def read_variant(data):
    records = [(major, body) for sig, major, _, body in chunks(data) if sig == b'mvar']
    if len(records) != 1 or records[0][0] != 50 or len(records[0][1]) < 24:
        raise ValueError('Expected one Halo 4 (major 50) mvar chunk')
    body = records[0][1]
    payload_length = struct.unpack_from('>I', body, 20)[0]
    bits = Bits(body[24:24 + payload_length])
    content_type, title, description = read_header(bits)
    version = bits.read(8)
    if content_type != 5 or version not in (50, 51):
        raise ValueError(f'Expected a Halo 4 map variant, got content {content_type} version {version}')
    checksum, palette_crc = bits.read(32), bits.read(32)
    quota_count, map_id = bits.read(9), bits.read(32)
    built_in, from_xml = bits.read(1), bits.read(1)
    bounds = [bits.real() for _ in range(6)]
    if not all(math.isfinite(v) for v in bounds) or any(bounds[i] >= bounds[i + 1] for i in (0, 2, 4)):
        raise ValueError('Invalid world bounds')
    max_budget, spent_budget = bits.read(32), bits.read(32)
    strings = labels(bits)
    if version >= 51:
        bits.read(128)
    extents = [bounds[i + 1] - bounds[i] for i in (0, 2, 4)]
    axes = axis_bits(extents)
    objects = []
    for slot in range(SLOTS):
        if not bits.read(1):
            continue
        flags, quota, variant = bits.read(2), bits.index(8), bits.index(5)
        in_bounds = bits.read(1)
        position = [(bits.read(n) + 0.5) * extents[i] / (1 << n) + bounds[2 * i] for i, n in enumerate(axes)]
        global_up = bits.read(1)
        up = None if global_up else bits.read(20)
        angle, parent, scale = bits.read(14), bits.read(10) - 1, bits.read(6)
        lock, shape = bits.read(1), bits.read(2)
        boundary = [bits.read(16) for _ in range((0, 1, 3, 4)[shape])]
        kind, placement = bits.read(6), bits.read(10)
        obj = dict(slot=slot, flags=flags, quota=quota, variant=variant, in_bounds=in_bounds, position=position,
                   up=up, angle=angle, parent=parent, scale=scale, lock=lock, shape=shape, boundary=boundary,
                   kind=kind, placement=placement, team=-1, respawn=0, color=-1, sequence=0, user=0, labels=[])
        if kind == 32:
            obj.update(team=bits.read(4) - 1, ordnance=[bits.read(8)], timing=bits.read(16))
        elif kind == 33:
            obj['ordnance'] = [bits.read(8) for _ in range(8)]
        elif kind == 34:
            obj['lead'] = bits.read(8)
            obj['ordnance'] = [bits.read(8) for _ in range(8)]
        elif kind != 35:
            obj['team'], obj['respawn'] = bits.read(4) - 1, bits.read(8)
            obj['color'] = bits.index(3)
            obj['sequence'] = struct.unpack('b', bytes([bits.read(8)]))[0]
            obj['user'] = struct.unpack('b', bytes([bits.read(8)]))[0]
            obj['labels'] = [strings[i] if 0 <= i < len(strings) else None
                             for i in (bits.index(8) for _ in range(4))]
            if kind in (1, 12, 20):
                obj['extra'] = bits.read(8)
            elif kind == 31:
                obj['extra'] = bits.read(5)
            else:
                obj['channel'], obj['passability'] = bits.read(5), bits.read(5)
        objects.append(obj)
    quotas = [dict(minimum=bits.read(8), maximum=bits.read(8), placed=bits.read(8)) for _ in range(quota_count)]
    return dict(title=title, description=description, version=version, checksum=checksum, palette_crc=palette_crc,
                map_id=map_id, built_in=built_in, bounds=bounds, axis_bits=axes, max_budget=max_budget,
                spent_budget=spent_budget, labels=strings, objects=objects, quotas=quotas, end_bit=bits.pos,
                payload_bits=payload_length * 8)


if __name__ == '__main__':
    import collections
    import sys
    v = read_variant(open(sys.argv[1], 'rb').read())
    print(v['title'], v['version'], 'map', v['map_id'], 'objects', len(v['objects']), 'quotas', len(v['quotas']),
          'end', v['end_bit'], 'of', v['payload_bits'], 'axes', v['axis_bits'])
    print(collections.Counter(o['kind'] for o in v['objects']))
    print(collections.Counter(o['quota'] for o in v['objects']).most_common(40))
