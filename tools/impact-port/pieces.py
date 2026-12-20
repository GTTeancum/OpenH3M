"""Impact's own Forge pieces (user 2026-12-04: "Keep its scenery items, but all other items should be Halo 3's").
Impact (Halo 4 ca_forge_bonanza) Forge menus, read from its scenario's map variant palettes with the H4EK's own
ManagedBlam (.local\\impact\\temp\\ca_forge_bonanza.scenario.txt, dump_h4.py):
  ff_scenery (palette 9)    25 props: barricades, crates and containers, sandbags, cone, pallets, stool -> converted here;
                            the folding chair left out (user 2026-12-04: "Folding chair can go away.")
  ff_structure (palette 11) 23 Impact pieces (fw_bonanza_*: corridors, buildings, plateaus, console, core, centre plug)
                            -> converted here; and the Forge Island/Forge World building set (fw_unsc_c_*): the same models
                            as the 99 fi_unsc_c_* pieces already converted for Awash (dish: identical collision, physics and
                            imposter sizes, render model within 32 bytes), reused as they are (levels\\test\\awash\\objects);
                            fw_unsc_c_door_2 (an animated door) left out, as on Awash
  not taken: Halo 4 weapons, vehicles, armor abilities, gadgets, spawning, ordnance, objectives, Dominion (-> stock Halo 3
            palette); palette 12's invisible blocker walls; palettes 13-16 ("thorage": later cross-map additions from other
            Halo 4 maps)
Writes .local\\impact\\pieces.txt (model;H3EK folder;name;max triangles, as Awash's) and extracts each piece's tag folder
from the packed H4EK (read only) into the minimal kit copy .local\\forge-compare\\H4EK.
Usage: pieces.py"""
import re, subprocess
from pathlib import Path
B = chr(92)
R = Path(r'C:\Programming\GitHub\OpenH3M'); W = R / '.local' / 'impact'; KIT = R / '.local' / 'forge-compare' / 'H4EK'
ARCH = r'Z:\SteamLibrary\steamapps\common\H4EK\H4EK.7z'; SEVEN = r'C:\Program Files\7-Zip\7z.exe'
dump = (W / 'temp' / 'ca_forge_bonanza.scenario.txt').read_text(encoding='utf-8')
objs = []
for pal in (9, 11):
    objs += re.findall(r'^Block:map variant palettes\[%d\]/Block:entries\[\d+\]/Block:variants\[\d+\]/object\t\w+\t(.*)$' % pal, dump, re.M)
listing = {l.split()[-1].lower() for l in (W / 'h4ek-list.txt').read_text(errors='replace').splitlines() if l.strip()}
lines, folders = [], []
for o in objs:
    o = o.strip(); stem = o.rsplit(B, 1)[1].rsplit('.', 1)[0]
    if 'fw_unsc_clean' in o or o.endswith(B + 'fw_grid.crate'): continue   # reused from Awash (above; the grid: Awash's glowing grid, user 2026-12-04 "the same starting treatment for spawns and the grid")
    if 'fw_chair_folding' in o: continue   # user 2026-12-04: "Folding chair can go away."
    model = o.rsplit('.', 1)[0] + '.model'
    if 'tags' + B + model.lower() not in listing: print('no model:', o); continue
    name = stem.replace('fw_bonanaza_', 'bonanza_').replace('fw_bonanza_', 'bonanza_').replace('fw_', '')
    lines.append(f'{model};levels{B}test{B}impact{B}objects{B}{name};{name};0')
    folders.append(o.rsplit(B, 1)[0])
(W / 'pieces.txt').write_text('\n'.join(lines) + '\n')
r = subprocess.run([SEVEN, 'x', '-y', ARCH, f'-o{KIT}'] + ['tags' + B + f + B + '*' for f in folders], capture_output=True, text=True)
print(len(lines), 'pieces; extract rc', r.returncode, r.stdout.strip().splitlines()[-3:])
