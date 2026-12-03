"""PROTOTYPE Forge palette for Awash in the H3EK scenario (TagEdit): stock Last Resort's seven Forge lists, limits, prices and
budget (the slot's own stock Halo 3 palette, as --stock-forge-palette would give), plus the converted H2A natural pieces
(pieces.txt) at the end of the scenery list, and Halo 4 Forge Island building pieces (pieces-fi.txt, user 2026-12-02:
"Halo 4's") after the stock entries of the teleporter and then the goal menu (Halo 3's menus hold 64 each; as Void).
Placed for test runs: nine natural pieces and a stock crate in a ring 30 units out, the Forge grid at the centre, and the
a showcase of 12 building pieces in a ring 48 units out. build.sh then converts this authored palette (no --stock-forge-palette).
Usage: forge_palette.py"""
import re, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92); wp = lambda *p: B.join(p)
T = wp('levels', 'test', 'awash', 'awash.scenario')
DUMP = r'C:\Programming\GitHub\OpenH3M\.local\awash\xml\zanzibar.scenario.txt'
W = B.join(['C:', 'Programming', 'GitHub', 'OpenH3M', '.local', 'awash'])
PIECES = [l.split(';')[2] for l in open(W + B + 'pieces.txt').read().splitlines() if l.strip()]   # the 37 H2A natural pieces
crate = lambda n: wp('levels', 'test', 'awash', 'objects', n, n + '.crate')
PRICE = lambda n: 10 if n.startswith('terrain_') else 6 if n.startswith(('rock_arch', 'rock_seastack', 'tree_02')) else 3
SHOW = ['terrain_cliff_lg', 'terrain_flat_lg', 'terrain_hill_lg', 'rock_arch', 'rock_seastack', 'rock_spire', 'rock_01_large',
        'tree_01_lg', 'tree_02_lg',
        wp('objects', 'gear', 'human', 'military', 'crate_packing_giant', 'crate_packing_giant_mp.crate')]
# placed in a ring (just above the floor, -45.54) so a test run sees them; the last is a stock Halo 3 Forge crate as a lighting reference
BLOCKS = ['mv vehicle palette', 'mv weapon palette', 'mv equipment palette', 'mv scenery palette', 'mv teleporters palette',
          'mv goals palette', 'mv spawners palette']
rows = {b: {} for b in BLOCKS}
for line in open(DUMP, encoding='utf-8').read().split('\n'):
    m = re.match(r'Block:(mv [a-z ]+palette)\[(\d+)\]/(name|display_name|maximum allowed|price per instance)\t\w+\t(.*)', line)
    if m and m.group(1) in rows: rows[m.group(1)].setdefault(int(m.group(2)), {})[m.group(3)] = m.group(4)
for n in PIECES:
    rows['mv scenery palette'][len(rows['mv scenery palette'])] = {'name': crate(n), 'display_name': n, 'maximum allowed': '8', 'price per instance': str(PRICE(n))}
import os
BUILD = [l.split(';')[2] for l in open(W + B + 'pieces-fi.txt').read().splitlines() if l.strip()] if os.path.exists(W + B + 'pieces-fi.txt') else []
for n in BUILD:
    b = next(b for b in ('mv teleporters palette', 'mv goals palette') if len(rows[b]) < 64)
    rows[b][len(rows[b])] = {'name': crate(n), 'display_name': n, 'maximum allowed': '8', 'price per instance': '5'}
assert all(len(r) <= 64 for r in rows.values()), {b: len(r) for b, r in rows.items()}
ops = [{'op': 'set', 'tag': T, 'field': 'sandbox budget', 'value': '700'}]
for b in BLOCKS:
    ops += [{'op': 'clear', 'tag': T, 'block': 'Block:' + b}, {'op': 'add', 'tag': T, 'block': 'Block:' + b, 'count': len(rows[b])}]
    for i in sorted(rows[b]):
        for k, v in rows[b][i].items():
            ops.append({'op': 'set', 'tag': T, 'field': f'Block:{b}[{i}]/{k}', 'value': v})
import math
# Forge grid (H2A fw_grid, Forge World's grid texture; 35.1 x 35.1 units, top surface at its origin) laid at the centre
# 1 unit above the water (-45.44); every spawn stands on it (gameplay.py). User 2026-12-02: "Lay down one of the grids like
# Forge World has. Place all the spawns there."
GRID_Z = -44.4
# The map ships with only the grid placed (user 2026-12-03: "a clean version with just the grid deployed" ... "grid and
# spawns"; spawns: gameplay.py). AWASH_TEST_PLACEMENTS=1 adds the test rings used for checks (natural pieces and a stock
# crate 30 units out, building pieces 48 out)
TEST = os.environ.get('AWASH_TEST_PLACEMENTS') == '1'
place = [(crate('grid'), (0, 0, GRID_Z))]
if TEST: place += [(n if B in n else crate(n), (30 * math.cos(i * math.tau / len(SHOW)), 30 * math.sin(i * math.tau / len(SHOW)), -45.3)) for i, n in enumerate(SHOW)]
# test showcase of building pieces (all are in the Forge menus)
SHOWB = [n for n in ('fi_dish', 'fi_plat_5x5_flat', 'fi_bunker_covered', 'fi_tower', 'fi_wall_2x2_window', 'fi_room_double', 'fi_ramp_circle_small',
                     'fi_railing_2', 'fi_room_triple', 'fi_pyramid', 'fi_tower_tall', 'fi_base_round') if n in BUILD]
if TEST: place += [(crate(n), (48 * math.cos(i * math.tau / len(SHOWB) + 0.3), 48 * math.sin(i * math.tau / len(SHOWB) + 0.3), GRID_Z)) for i, n in enumerate(SHOWB)]
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:crates'}, {'op': 'clear', 'tag': T, 'block': 'Block:crate palette'},
        {'op': 'add', 'tag': T, 'block': 'Block:crate palette', 'count': len(place)}]
for i, (tag, pos) in enumerate(place):
    c = f'Block:crates[{i}]/'; o = c + 'Struct:object data[0]/'
    ops += [{'op': 'set', 'tag': T, 'field': f'Block:crate palette[{i}]/name', 'value': tag},
            {'op': 'add', 'tag': T, 'block': 'Block:crates', 'count': 1},
            {'op': 'set', 'tag': T, 'field': c + 'type', 'value': str(i)},
            {'op': 'set', 'tag': T, 'field': o + 'position', 'value': '%.2f,%.2f,%.2f' % pos},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/unique id', 'value': str(6000 + i)},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/origin bsp index', 'value': '0'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/type', 'value': 'crate'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/source', 'value': 'editor'}]
print(te.edit(ops, timeout=1200)[-60:], {b: len(rows[b]) for b in BLOCKS})
