"""Four-cube prototype scenario (TagEdit, official ManagedBlam): multiplayer, Last Resort's sky, camera and atmosphere
settings, one zone set that holds all four cube sections, Last Resort's own Forge menus, and spawns in cube A (the base
"spawn room"; each cube's Forge layout brings its own spawns, make_layouts.py).
Usage: scenario.py"""
import math, re, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\quadcube\tagedit')
import te
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\quadcube')
B = chr(92); wp = lambda *p: B.join(p)
T = wp('levels', 'test', 'quadcube', 'quadcube.scenario')
ZAN = r'C:\Programming\GitHub\OpenH3M\.local\quadcube\zan.txt'   # TagEdit dump of levels\multi\zanzibar\zanzibar.scenario
PITCH = 19.0
CENTRE_A = (-PITCH / 2, -PITCH / 2)
BUDGET = 3000
ops = [{'op': 'set', 'tag': T, 'field': 'type', 'value': 'multiplayer'},
       {'op': 'set', 'tag': T, 'field': 'sandbox budget', 'value': str(BUDGET)},
       {'op': 'clear', 'tag': T, 'block': 'Block:skies'}, {'op': 'add', 'tag': T, 'block': 'Block:skies', 'count': 1},
       {'op': 'set', 'tag': T, 'field': 'Block:skies[0]/sky', 'value': wp('levels', 'multi', 'zanzibar', 'sky', 'sky.scenery')}]
for f, v in (('camera effects', wp('levels', 'multi', 'zanzibar', 'sky', 'zanzibar.camera_fx_settings')),
             ('atmospheric', wp('levels', 'multi', 'zanzibar', 'sky', 'zanzibar.sky_atm_parameters')),
             ('chocalate mountain', wp('levels', 'multi', 'zanzibar', 'zanzibar.chocolate_mountain_new')),
             ('performance throttles', wp('levels', 'multi', 'zanzibar', 'zanzibar.performance_throttles'))):
    ops.append({'op': 'set', 'tag': T, 'field': f, 'value': v})
for i in range(4):
    ops.append({'op': 'set', 'tag': T, 'field': 'Block:structure bsps[%d]/default sky' % i, 'value': '0'})
# one zone set with all four sections loaded together (the prototype's question is whether each draws only itself)
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:zone sets'}, {'op': 'add', 'tag': T, 'block': 'Block:zone sets', 'count': 1},
        {'op': 'set', 'tag': T, 'field': 'Block:zone sets[0]/name', 'value': 'quadcube'},
        {'op': 'set', 'tag': T, 'field': 'Block:zone sets[0]/bsp zone flags', 'value': '15'}]
# spawns in cube A: 4 starting points and 4 respawn points round its centre
ops.append({'op': 'clear', 'tag': T, 'block': 'Block:player starting locations'})
for i in range(4):
    a = i * math.tau / 4 + math.pi / 4
    ops += [{'op': 'add', 'tag': T, 'block': 'Block:player starting locations', 'count': 1},
            {'op': 'set', 'tag': T, 'field': 'Block:player starting locations[%d]/position' % i, 'value': '%.3f,%.3f,0.1' % (CENTRE_A[0] + 3 * math.cos(a), CENTRE_A[1] + 3 * math.sin(a))},
            {'op': 'set', 'tag': T, 'field': 'Block:player starting locations[%d]/facing' % i, 'value': '%.4f' % math.degrees(a)}]
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:scenery'}, {'op': 'clear', 'tag': T, 'block': 'Block:scenery palette'},
        {'op': 'add', 'tag': T, 'block': 'Block:scenery palette', 'count': 1},
        {'op': 'set', 'tag': T, 'field': 'Block:scenery palette[0]/name', 'value': wp('objects', 'multi', 'spawning', 'respawn_point.scenery')}]
for i in range(4):
    a = i * math.tau / 4
    b = 'Block:scenery[%d]/' % i; o = b + 'Struct:object data[0]/'; m = b + 'Struct:multiplayer data[0]/'
    ops += [{'op': 'add', 'tag': T, 'block': 'Block:scenery', 'count': 1},
            {'op': 'set', 'tag': T, 'field': b + 'type', 'value': '0'},
            {'op': 'set', 'tag': T, 'field': o + 'position', 'value': '%.3f,%.3f,0.1' % (CENTRE_A[0] + 5 * math.cos(a), CENTRE_A[1] + 5 * math.sin(a))},
            {'op': 'set', 'tag': T, 'field': o + 'rotation', 'value': '%.4f,0,0' % math.degrees(a + math.pi)},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/unique id', 'value': str(5000 + i)},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/origin bsp index', 'value': '0'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/type', 'value': 'scenery'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/source', 'value': 'editor'},
            {'op': 'set', 'tag': T, 'field': m + 'owner team', 'value': ('defender', 'attacker')[i % 2]}]
# Forge menus: Last Resort's own, unchanged
BLOCKS = ['mv vehicle palette', 'mv weapon palette', 'mv equipment palette', 'mv scenery palette', 'mv teleporters palette',
          'mv goals palette', 'mv spawners palette']
rows = {b: {} for b in BLOCKS}
for line in open(ZAN, encoding='utf-8', errors='replace').read().split('\n'):
    m = re.match(r'Block:(mv [a-z ]+palette)\[(\d+)\]/(name|display_name|maximum allowed|price per instance)\t\w+\t(.*)', line)
    if m and m.group(1) in rows: rows[m.group(1)].setdefault(int(m.group(2)), {})[m.group(3)] = m.group(4)
for b in BLOCKS:
    ops += [{'op': 'clear', 'tag': T, 'block': 'Block:' + b}, {'op': 'add', 'tag': T, 'block': 'Block:' + b, 'count': len(rows[b])}]
    for i in sorted(rows[b]):
        for k, val in rows[b][i].items():
            ops.append({'op': 'set', 'tag': T, 'field': f'Block:{b}[{i}]/{k}', 'value': val})
print(te.edit(ops, timeout=1800)[-80:], {b: len(rows[b]) for b in BLOCKS})
