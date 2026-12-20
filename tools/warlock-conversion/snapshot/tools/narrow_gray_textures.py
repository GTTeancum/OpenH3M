"""Store a finished native map's grayscale ARGB textures in Halo 3's own two-byte luminance+alpha format (A8Y8), and
keep each identical resource page once. Lossless: only textures whose every mip has R == G == B are converted, and each
converted texture is decoded back and compared pixel for pixel before the map is written.

Written 2026-12-11 for the installed Forge Gulch (forge_gulch.map), whose converted Reach Forge World textures were
expanded from grayscale sources to 4-byte X8R8G8B8. Stock H3 holds such textures as A8Y8 (e.g. construct.map's
plasma_large_red_mask); the hardware format words below are copied from stock textures of the same curve.
The original map is never edited; the output is a new file, checked against the original Xbox 360 budget.
Usage: narrow_gray_textures.py <map> <output> --report out.json [--reserve 0x80000] [--xex default.xex]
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
# stock A8Y8 hardware format words (construct.map plasma_large_red_mask curve 1, sandbox.map plasma_noise_horiz curve 3)
A8Y8_GPU = {0: 0x08007F4A, 1: 0x08007F4A, 3: 0x0800014A}


def untile_chain(payload, w, h, count, bpb):
    """Logical little-endian texels of every mip, inverse of tile_chain (8-in-32 for 4-byte, 8-in-16 for 2-byte)."""
    if count == 1:
        return [untile_base(payload, w, h, 11 if bpb == 4 else 22)]
    rows, _ = layout(w, h, count, bpb, 1)
    data = np.frombuffer(payload, dtype=np.uint8)
    out = []
    for pos, length in rows:
        texels = data[pos.reshape(-1, 1) + np.arange(bpb)]
        out.append(texels.reshape(-1, bpb)[:, ::-1].tobytes())
    return out


SWAP = False   # --swap: alpha first (test of the A8Y8 byte order)


def convert(c, row, resource):
    w, h = c.unpack('hh', row + 4)
    count = c.data[row + 0x14] + 1
    levels = untile_chain(resource.raw[0], w, h, count, 4)
    y_a = []
    for lv in levels:
        px = np.frombuffer(lv, dtype=np.uint8).reshape(-1, 4)          # B, G, R, A
        if not (np.array_equal(px[:, 0], px[:, 1]) and np.array_equal(px[:, 1], px[:, 2])):
            return None
        y_a.append(np.stack([px[:, 3], px[:, 2]] if SWAP else [px[:, 2], px[:, 3]], 1).tobytes())   # TagTool DecodeA8Y8: luminance, alpha
    payload = b''.join(y_a)
    raw = tile_chain(payload, w, h, count, 22) if count > 1 else tile_base(payload, w, h, 22)
    # independent check: decode the new storage and compare with the original texels
    back = untile_chain(raw, w, h, count, 2)
    for lv, new in zip(levels, back):
        px = np.frombuffer(lv, dtype=np.uint8).reshape(-1, 4)
        ya = np.frombuffer(new, dtype=np.uint8).reshape(-1, 2)
        y, al = (ya[:, 1], ya[:, 0]) if SWAP else (ya[:, 0], ya[:, 1])
        if not (np.array_equal(y, px[:, 2]) and np.array_equal(al, px[:, 3])):
            raise ValueError('A8Y8 round trip differs')
    return raw


def narrow_new_resource(control, raw):
    """For importers (stage_forge_layout_assets.py --reuse-pages): a single-segment linear X8R8G8B8 2D texture whose
    every mip is grayscale, as (control, raw) in A8Y8, else None. Same conversion and round-trip check as the map pass."""
    if len(control) < 0x34:
        return None
    gpu = struct.unpack_from('>I', control, 0x30)[0]
    if gpu != 0x18280186:                   # linear 8_8_8_8 only (gamma textures stay: in-game check 2026-12-11)
        return None
    w, h = struct.unpack_from('>HH', control, 0x28)
    depth, count = control[0x2C], control[0x2D]
    if depth != 1 or not count or (w & (w - 1)) or (h & (h - 1)) or w * h < 128 * 128:
        return None
    size = struct.unpack_from('>I', control, 0)[0]
    levels = untile_chain(raw[:size], w, h, count, 4)
    y_a = []
    for lv in levels:
        px = np.frombuffer(lv, dtype=np.uint8).reshape(-1, 4)
        if not (np.array_equal(px[:, 0], px[:, 1]) and np.array_equal(px[:, 1], px[:, 2])):
            return None
        y_a.append(np.stack([px[:, 2], px[:, 3]], 1).tobytes())
    payload = b''.join(y_a)
    new = tile_chain(payload, w, h, count, 22) if count > 1 else tile_base(payload, w, h, 22)
    for lv, back in zip(levels, untile_chain(new, w, h, count, 2)):
        px = np.frombuffer(lv, dtype=np.uint8).reshape(-1, 4); ya = np.frombuffer(back, dtype=np.uint8).reshape(-1, 2)
        if not (np.array_equal(ya[:, 0], px[:, 2]) and np.array_equal(ya[:, 1], px[:, 3])):
            raise ValueError('A8Y8 round trip differs')
    control = bytearray(control)
    struct.pack_into('>I', control, 0, len(new))
    struct.pack_into('>I', control, 0x30, A8Y8_GPU[3])
    return bytes(control), new


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('map', type=Path); p.add_argument('output', type=Path)
    p.add_argument('--report', type=Path, required=True)
    p.add_argument('--swap', action='store_true')
    p.add_argument('--curves', default='0,1,3', help='bitmap curves to convert (2026-12-11: curve 1 A8Y8 changed terrain blending in game)')
    p.add_argument('--reserve', type=lambda v: int(v, 0), default=0x80000, help='new metadata space (multiple of 0x10000)')
    p.add_argument('--xex', type=Path, default=Path('C:/Programming/GitHub/OpenH3M/.local/xenia-canary/game-local/default.xex'))
    a = p.parse_args()
    for out in (a.output, a.report):
        if out.exists() or not out.resolve().is_relative_to(ROOT):
            raise SystemExit('outputs must be new paths inside the repository')
    global SWAP; SWAP = a.swap
    salt = resource_salt(a.xex)
    b = MapBuilder(str(a.map), a.reserve)
    r = CacheRegistry(b, salt)
    recyclable = r.recycle_old_tables()   # the old copies of the tables finalize() rewrites
    c = b.cache
    changes, deltas, skipped = [], {}, []
    for i, t in sorted(c.tags.items()):
        if t['group'] != 'bitm':
            continue
        rows, hws = c.block(t['offset'] + 0x60, 0x30), c.block(t['offset'] + 0x8C, 8)
        for k, row in enumerate(rows):
            fmt, kind, curve = c.unpack('h', row + 0xC)[0], c.unpack('h', row + 0xA)[0], c.data[row + 0x15]
            w, h = c.unpack('hh', row + 4)
            if fmt != 11 or kind != 0 or c.data[row + 8] != 1 or k >= len(hws) or w * h < 128 * 128:
                continue
            name = '%04x/%d %dx%d' % (i, k, w, h)
            if (w & (w - 1)) or (h & (h - 1)) or curve not in A8Y8_GPU or str(curve) not in a.curves.split(','):
                skipped.append(dict(texture=name, reason='non power of two or curve %d' % curve)); continue
            rid = c.u(hws[k]) & 65535
            try:
                old = Resource(c, c.u(hws[k]))
            except ValueError as e:
                skipped.append(dict(texture=name, reason=str(e))); continue
            if len(old.raw) < 1 or not old.raw[0] or (len(old.raw) > 1 and old.raw[1]) or old.fix != {0xC: 0x40000000, 0x34: 0x20000000}:
                skipped.append(dict(texture=name, reason='resource layout not single-segment')); continue
            size = old.unpack('I', 0)[0]
            old_raw = old.raw[0][:size]
            raw = convert(c, row, type('R', (), {'raw': [old_raw]})())
            if raw is None:
                skipped.append(dict(texture=name, reason='color')); continue
            if rid in deltas:
                raise ValueError('resource shared between bitmap images')
            control = bytearray(old.data)
            struct.pack_into('>I', control, 0, len(raw))
            struct.pack_into('>I', control, 0x30, A8Y8_GPU[curve])
            old_salt = bytes(r.resources[rid * 64 + 16:rid * 64 + 18])
            r.add_resource((t['salt'] << 16) | i, 'bitmap_texture_interop_resource',
                           dict(control=bytes(control), raw=raw, root=52, fixups=[(12, 0x40000000), (52, 0x20000000)],
                                interops=[(0x20000034, 2)]))
            replacement = r.resources[-64:]
            replacement[16:18] = old_salt
            del r.resources[-64:]
            r.resources[rid * 64:(rid + 1) * 64] = replacement
            b.put(r.address(row + 0xC), 'H', 3)
            b.put(r.address(row + 0xE), 'H', 1)
            b.put(r.address(row + 0x1C), 'I', len(raw))
            deltas[rid] = len(raw) - size
            changes.append(dict(texture=name, curve=curve, mips=c.data[row + 0x14] + 1, bytes_before=size, bytes_after=len(raw)))
    if not changes and a.curves:
        raise SystemExit('nothing to convert')
    # per-manifest residency sizes follow the resources each manifest holds (as restore_authored_mips.py)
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
    # repack the local pages: unreferenced pages dropped, pages with identical stored bytes kept once
    used = set()
    for at in range(0, len(r.resources), 64):
        li = struct.unpack_from('>h', r.resources, at + 34)[0]
        if li >= 0:
            used.update(x for x in struct.unpack_from('>hh', r.locations, li * 16) if x >= 0)
    start = (c.u(0x484) + c.u(0x470)) & 0xffffffff
    source = c.data[start:start + c.u(0x488)] + b.raw
    packed, by_hash, dropped, duplicate_bytes, stored = bytearray(), {}, 0, 0, set()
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
        elif (offset, size) not in stored:
            duplicate_bytes += size
        stored.add((offset, size))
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
                  sha256=hashlib.sha256(payload).hexdigest(), converted=changes, skipped=skipped,
                  texture_bytes_saved=-sum(deltas.values()), unreferenced_pages_dropped=dropped,
                  duplicate_page_bytes_dropped=duplicate_bytes, metadata_reserve=a.reserve, metadata_used=metadata_used, recyclable_bytes=recyclable, recycled_bytes=getattr(b, 'recycled', 0), within_360_limit=budget['file']['within_limit'], budget=budget)
    a.report.write_text(json.dumps(report, indent=1))
    print(json.dumps({k: report[k] for k in ('source_bytes', 'output_bytes', 'texture_bytes_saved', 'unreferenced_pages_dropped',
                                              'duplicate_page_bytes_dropped', 'metadata_used', 'within_360_limit')}), len(changes), 'converted', len(skipped), 'skipped')


if __name__ == '__main__':
    main()
