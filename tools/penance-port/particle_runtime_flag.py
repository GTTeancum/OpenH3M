r"""Set the particle-system runtime flag (bit 14, 0x4000) on Penance's converted effects, as Halo 3's own tool leaves it on
every stock particle system. Evidence: stock Valhalla waterfall effects read particle-system flags 16384 / 16388 in the
retail 360 cache while their H3EK source tag stores 4 (guerilla lists only bits 0-12 for this field: freeze when
offscreen ... gpu occlusion), so bit 14 is written at cache build; every particle system ho2h3 converted for Penance reads
0. Its meaning is not documented; this is a measured experiment (does it stop unseen effects costing frames?).

Writes only the 16-bit flags field of particle systems (effe Events 0x2C (0x44 each) -> Particle Systems +0x38 (0x5C
each) -> Flags +0x22), in effects whose name starts with the given prefix; bounds-checked by the block reader. The caller
re-seals the map's integrity data. Usage: particle_runtime_flag.py <map> <effect name prefix> [mask, default 0x4000]"""
import struct, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\warlock-conversion\snapshot\tools')
from cache_reader import Cache
path, prefix = sys.argv[1], sys.argv[2]
mask = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x4000   # bit to set; 0x1 = guerilla's 'particles freeze when offscreen'
c = Cache(path)
writes, effects = [], 0
for i, t in c.tags.items():
    if t['group'] != 'effe' or not (c.name(i) or '').startswith(prefix): continue
    effects += 1
    for e in c.block(t['offset'] + 0x2C, 0x44):
        for p in c.block(e + 0x38, 0x5C):
            f = c.unpack('H', p + 0x22)[0]
            if f & mask != mask: writes.append((p + 0x22, f | mask))
c.close()
with open(path, 'r+b') as fh:
    for at, v in writes: fh.seek(at); fh.write(struct.pack('>H', v))
print(f'{effects} effects, {len(writes)} particle systems given flag bits {mask:#x}')
