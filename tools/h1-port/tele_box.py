"""Give the CE wall teleporter in the bundle's private basis map (Inject360 port of Halo Generational Combat's
custom\\objects\\scen\\mp_obj\\hce_tele_flat_wide\\hce_tele_2_way_flat_wide) the oriented-box trigger the installed Chiron
and Boarding Action conversions use (tools/warlock-conversion/CHIRON.md, assemble_scenario.py): the source cylinder of
radius 0.2 misses the portal's edges. Box X 0.4, +2, -0.5 as theirs; Y 1.22, the widest of the bundle's alcoves plus
0.1 past each wall (alcove_widths.py; each placed teleporter carries its own alcove's length, make_layouts.py).
Writes only that object's one multiplayer-object row (196 bytes), after checking it is the authored cylinder.
Usage: tele_box.py <basis map>"""
import struct, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\warlock-conversion\snapshot\tools')
from cache_reader import Cache
NAME = r'custom\objects\scen\mp_obj\hce_tele_flat_wide\hce_tele_2_way_flat_wide'
BOX = (0.4, 1.22, 2.0, 0.5)
path = sys.argv[1]; c = Cache(path)
tags = [v for k, v in c.tags.items() if v['group'] == 'scen' and c.name(k) == NAME]
if len(tags) != 1: raise SystemExit('wall teleporter not found once in the basis')
rows = c.block(tags[0]['offset'] + 0xec, 196)
if len(rows) != 1: raise SystemExit('expected one multiplayer object row')
row = rows[0]
if c.data[row + 2] != 9 or c.data[row + 6] != 2 or [round(x, 4) for x in c.unpack('4f', row + 12)] != [0.2, 0.0, 2.0, 0.5]:
    raise SystemExit('not the authored two-way cylinder: refusing to write')
c.close()
with open(path, 'r+b') as f:
    size = f.seek(0, 2)
    if row + 28 > size: raise SystemExit('row outside the file')
    f.seek(row + 6); f.write(bytes([3]))
    f.seek(row + 12); f.write(struct.pack('>4f', *BOX))
print('wall teleporter trigger: box', BOX)
