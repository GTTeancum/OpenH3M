r"""Penance (user 2026-11-28, "try to rebuild them"): four Reach effects use the custom-points emitter shape (11), which
original Halo 3 lacks: its particle setup (guest sub_821546F8) switches on shapes 0-10 and traps on 11, the PC-port load
crash 0xC000001D. Each custom-point set (Halo Online package, pecp tags) lies on the emitter's local X = 0 plane:
  waterfall_sheets_down_center(_sm): 60 points, local Y within +-0.5, Z within +-0.05, normals +X
  ca_damnation_mist_01:              120 points, Y within +-1.0, Z within +-0.1
  ca_damnation_coolant_steam (x2):   360 points filling Y +-3.30, Z +-2.69, normals +X
Halo 3's line shape (9) places a particle at local (0, u*R, 0), u uniform in [-1, 1], R = the emission radius, with the
same random direction cone as the other shapes (sub_821546F8, case 9). Each emitter becomes a line along local Y whose
half-length is the point set's Y extent: shape 11 -> 9 and the emission-radius function's two values both set to the
extent. The custom points are taken as the shape itself, not scaled by the Reach emission radius: scaled, the coolant
steam (radius 3) would span about 20 units, against pipes a few units across. Not verified against Reach's own code. The thin Z spread of the sheets and mist (5-10% of their length) is
dropped; the steam keeps its 6.6-unit width but loses its 5.4-unit height (Halo 3 has no filled-rectangle shape).

Writes only inside each emitter's own fields: the shape byte (checked to be 11 first) and the two floats of its emission
radius function (data size checked; header byte checked). The caller re-finalizes the map's integrity data afterwards
(ReachPort set). Usage: custom_points_to_line.py <converted 360 map>"""
import struct, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\warlock-conversion\snapshot\tools')
from cache_reader import Cache

# effe layout (ReachPort Layouts\Halo3\effe.xml): Events 0x2C (0x44 each), Particle Systems +0x38 (0x5C), Emitters +0x4C
# (0x2F0); Emission Shape +0x4 (enum8); Emission Radius function data reference +0x8C (size +0, pointer +0xC).
FX = 'levels\\dlc\\cex_damnation\\fx\\'
EDITS = [(FX + 'waterfall_sheets_down_center', 0, 0, 0, 0.5), (FX + 'waterfall_sheets_down_center_sm', 0, 0, 0, 0.5),
         (FX + 'ca_damnation_mist_01', 0, 0, 0, 1.0),
         (FX + 'ca_damnation_coolant_steam', 0, 0, 0, 3.30), (FX + 'ca_damnation_coolant_steam', 0, 1, 0, 3.30)]

path = sys.argv[1]
c = Cache(path)
byname = {c.name(i): t for i, t in c.tags.items() if t['group'] == 'effe'}
writes = []
for name, ev, ps, em, k in EDITS:
    if name not in byname: print(f'{name}: not in this map (left out), skipped'); continue
    t = byname[name]
    e = c.block(t['offset'] + 0x2C, 0x44)[ev]
    p = c.block(e + 0x38, 0x5C)[ps]
    m = c.block(p + 0x4C, 0x2F0)[em]
    shape = c.data[m + 4]
    if shape != 11: raise SystemExit(f'{name} {ev}/{ps}/{em}: shape {shape}, expected 11 (custom points); refused')
    size, ptr = c.u(m + 0x8C), c.u(m + 0x8C + 0xC)
    d = c.offset(ptr)
    if size != 32 or c.data[d] != 1: raise SystemExit(f'{name}: radius function data size {size} / header {c.data[d]}: not the expected 32-byte two-value function; refused')
    lo, hi = c.unpack('ff', d + 4)
    writes += [(m + 4, struct.pack('>B', 9)), (d + 4, struct.pack('>ff', k, k))]
    print(f'{name} event {ev} system {ps} emitter {em}: custom points -> line, radius {lo:g}..{hi:g} -> {k:g} (point extent)')
c.close()
with open(path, 'r+b') as f:
    for at, b in writes:
        f.seek(at); f.write(b)
print('patched', len(writes), 'fields')
