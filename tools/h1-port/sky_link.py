r"""Give every cluster of a finished 360 map the scenario's sky as its visible sky (run on the converted map, before the payload).

Weapons, players and other objects take their light from the visible sky's default lightprobe. The kit marks a section
with no sky faces "visible sky -1": Chiron TL-34's nine clusters and the base box, where every object was pure black
(user 2026-12-20: "Chiron seems to have no lighting on weapons"). Stock maps mark every cluster of the main BSP with sky 0
and keep "attached sky" -1 indoors (Guardian 26 of 26 visible, 1 attached), so only the visible index is changed.
Usage: sky_link.py <map> <default.xex>   (edits in place, same size)"""
import os, sys
from pathlib import Path
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\warlock-conversion\snapshot\tools')
from build_scenario_checkpoint import resource_salt
from map_builder import MapBuilder

path = Path(sys.argv[1]); salt = resource_salt(Path(sys.argv[2]))
b = MapBuilder(str(path), 0); c = b.cache
try:
    scnr, = (t['offset'] for t in c.tags.values() if t['group'] == 'scnr')
    if len(c.block(scnr + 0x30, 0x14)) < 1: raise ValueError('no sky in the scenario')
    fixed = 0
    for zone in c.block(scnr + 0x3C, 0x2C):                 # zone set potentially visible sets
        for bsp in c.block(zone + 0x14, 0x54):              # per structure BSP
            for at in c.block(bsp + 0x24, 1):               # visible sky index per cluster
                if c.unpack('b', at)[0] < 0: b.put(at - c.start + c.base, 'b', 0); fixed += 1
    out = b.finish(salt)
finally:
    b.close()
if len(out) != path.stat().st_size: raise ValueError('size changed')
tmp = path.with_suffix('.pending'); tmp.write_bytes(out); os.replace(tmp, path)
print('visible sky 0 given to', fixed, 'clusters')
