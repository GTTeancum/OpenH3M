"""PROTOTYPE Forge palette for Awash in the H3EK scenario (TagEdit): stock Last Resort's seven Forge lists, limits, prices and
budget (the slot's own stock Halo 3 palette, as --stock-forge-palette would give), plus the 37 converted H2A natural pieces
at the end of the scenery list. Nine of them are placed in a ring 30 units out so a test run sees them.
build.sh then converts this authored palette (no --stock-forge-palette). Usage: forge_palette.py"""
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
assert all(len(r) <= 64 for r in rows.values()), {b: len(r) for b, r in rows.items()}
ops = [{'op': 'set', 'tag': T, 'field': 'sandbox budget', 'value': '700'}]
for b in BLOCKS:
    ops += [{'op': 'clear', 'tag': T, 'block': 'Block:' + b}, {'op': 'add', 'tag': T, 'block': 'Block:' + b, 'count': len(rows[b])}]
    for i in sorted(rows[b]):
        for k, v in rows[b][i].items():
            ops.append({'op': 'set', 'tag': T, 'field': f'Block:{b}[{i}]/{k}', 'value': v})
import math
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:crates'}, {'op': 'clear', 'tag': T, 'block': 'Block:crate palette'},
        {'op': 'add', 'tag': T, 'block': 'Block:crate palette', 'count': len(SHOW) + 1}]
for i, n in enumerate(SHOW):
    ang = i * math.tau / len(SHOW); c = f'Block:crates[{i}]/'; o = c + 'Struct:object data[0]/'
    ops += [{'op': 'set', 'tag': T, 'field': f'Block:crate palette[{i}]/name', 'value': n if B in n else crate(n)},
            {'op': 'add', 'tag': T, 'block': 'Block:crates', 'count': 1},
            {'op': 'set', 'tag': T, 'field': c + 'type', 'value': str(i)},
            {'op': 'set', 'tag': T, 'field': o + 'position', 'value': '%.2f,%.2f,-45.3' % (30 * math.cos(ang), 30 * math.sin(ang))},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/unique id', 'value': str(6000 + i)},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/origin bsp index', 'value': '0'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/type', 'value': 'crate'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/source', 'value': 'editor'}]
# Forge grid (H2A fw_grid, Forge World's grid texture; 35.1 x 35.1 units, top surface at its origin) laid at the centre
# 1 unit above the water (-45.44); every spawn stands on it (gameplay.py). User 2026-12-02: "Lay down one of the grids like
# Forge World has. Place all the spawns there."
GRID_Z = -44.4
g = len(SHOW); c = f'Block:crates[{g}]/'; o = c + 'Struct:object data[0]/'
ops += [{'op': 'set', 'tag': T, 'field': f'Block:crate palette[{g}]/name', 'value': crate('grid')},
        {'op': 'add', 'tag': T, 'block': 'Block:crates', 'count': 1},
        {'op': 'set', 'tag': T, 'field': c + 'type', 'value': str(g)},
        {'op': 'set', 'tag': T, 'field': o + 'position', 'value': '0,0,%.2f' % GRID_Z},
        {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/unique id', 'value': str(6000 + g)},
        {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/origin bsp index', 'value': '0'},
        {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/type', 'value': 'crate'},
        {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/source', 'value': 'editor'}]
print(te.edit(ops, timeout=1200)[-60:], {b: len(rows[b]) for b in BLOCKS})
