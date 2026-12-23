"""Halo 1 bundle scenario (TagEdit, official ManagedBlam; adapted from tools\\quadcube\\scenario.py): multiplayer, one zone
set that holds all five sections, Last Resort's own Forge menus (the converter adds the DMR and CE Magnum rows), and spawns
in the base box (section 0; each Halo 1 map's Forge layout brings its own spawns and gameplay, make_layouts.py).
Skies: Halo 1's own (h1_sky.py): Boarding Action's space, Prisoner's for its windows; Chiron TL-34 shows none. Camera exposure: Last Resort's, fixed (no auto exposure). No atmosphere fog (Halo 1's interiors have none).
Usage: scenario.py"""
import math, re, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\h1port\tagedit')
import te
B = chr(92); wp = lambda *p: B.join(p)
T = wp('levels', 'test', 'h1bundle', 'h1bundle.scenario')
ZAN = r'C:\Programming\GitHub\OpenH3M\.local\h1port\zan.txt'   # TagEdit dump of levels\multi\zanzibar\zanzibar.scenario
CENTRE_A = (-150.0, -150.0)   # base box centre (make_bundle.BASE)
BUDGET = 3000
ops = [{'op': 'set', 'tag': T, 'field': 'type', 'value': 'multiplayer'},
       {'op': 'set', 'tag': T, 'field': 'sandbox budget', 'value': str(BUDGET)},
       {'op': 'clear', 'tag': T, 'block': 'Block:skies'}, {'op': 'add', 'tag': T, 'block': 'Block:skies', 'count': 1},
       # Halo 1's own sky (h1_sky.py): Boarding Action's space. Prisoner's own (mp clear afternoon, ported to
       # levels\test\h1bundle\sky_prisoner) waits: as a second sky, the kit's cache file held none of its texture data
       {'op': 'set', 'tag': T, 'field': 'Block:skies[0]/sky', 'value': wp('levels', 'test', 'h1bundle', 'sky', 'sky.scenery')},
       ]
# Camera exposure fixed (user 2026-12-19: walls darker for a second, then lightening as you look at them, on all three
# maps: Last Resort's auto exposure re-adjusting in Halo 1's dim rooms; Halo 1 has none). Last Resort's settings with
# auto-adjust off at EXPOSURE (h1bundle.camera_fx_settings, written by cfx.py).
for f, v in (('camera effects', wp('levels', 'test', 'h1bundle', 'h1bundle.camera_fx_settings')),
             ('chocalate mountain', wp('levels', 'multi', 'zanzibar', 'zanzibar.chocolate_mountain_new')),
             ('performance throttles', wp('levels', 'multi', 'zanzibar', 'zanzibar.performance_throttles'))):
    ops.append({'op': 'set', 'tag': T, 'field': f, 'value': v})
# sections: 0 base, 1 Boarding Action, 2 Prisoner, 3 Chiron TL-35, 4 Chiron TL-34 (Chiron and the base box show no sky)
# Prisoner on sky 0 too for now: with Prisoner on sky 1 the kit's cache file held none of sky 1's texture data (2026-12-18)
for i, sky in enumerate((0, 0, 0, 0, 0)):
    ops.append({'op': 'set', 'tag': T, 'field': 'Block:structure bsps[%d]/default sky' % i, 'value': str(sky)})
# one zone set with all five sections loaded together
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:zone sets'}, {'op': 'add', 'tag': T, 'block': 'Block:zone sets', 'count': 1},
        {'op': 'set', 'tag': T, 'field': 'Block:zone sets[0]/name', 'value': 'h1bundle'},
        {'op': 'set', 'tag': T, 'field': 'Block:zone sets[0]/bsp zone flags', 'value': '31'}]
# spawns in the base box (8 x 8 units): 4 starting points and 4 respawn points round its centre
ops.append({'op': 'clear', 'tag': T, 'block': 'Block:player starting locations'})
for i in range(4):
    a = i * math.tau / 4 + math.pi / 4
    ops += [{'op': 'add', 'tag': T, 'block': 'Block:player starting locations', 'count': 1},
            {'op': 'set', 'tag': T, 'field': 'Block:player starting locations[%d]/position' % i, 'value': '%.3f,%.3f,0.1' % (CENTRE_A[0] + 2 * math.cos(a), CENTRE_A[1] + 2 * math.sin(a))},
            {'op': 'set', 'tag': T, 'field': 'Block:player starting locations[%d]/facing' % i, 'value': '%.4f' % math.degrees(a)}]
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:scenery'}, {'op': 'clear', 'tag': T, 'block': 'Block:scenery palette'},
        {'op': 'add', 'tag': T, 'block': 'Block:scenery palette', 'count': 1},
        {'op': 'set', 'tag': T, 'field': 'Block:scenery palette[0]/name', 'value': wp('objects', 'multi', 'spawning', 'respawn_point.scenery')}]
for i in range(4):
    a = i * math.tau / 4
    b = 'Block:scenery[%d]/' % i; o = b + 'Struct:object data[0]/'; m = b + 'Struct:multiplayer data[0]/'
    ops += [{'op': 'add', 'tag': T, 'block': 'Block:scenery', 'count': 1},
            {'op': 'set', 'tag': T, 'field': b + 'type', 'value': '0'},
            {'op': 'set', 'tag': T, 'field': o + 'position', 'value': '%.3f,%.3f,0.1' % (CENTRE_A[0] + 3 * math.cos(a), CENTRE_A[1] + 3 * math.sin(a))},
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
# Halo 1 needs more of some items than Last Resort's menu allows (Chiron TL-34: 30 teleporter pairs; Boarding Action
# and Prisoner: 2 flamethrowers each). These are this scenario's own menu limits; nothing else changes.
RAISE = {'teleporter_sender': 32, 'teleporter_reciever': 32, 'flamethrower': 4}
for b in BLOCKS:
    for i, r in rows[b].items():
        if r.get('display_name') in RAISE:
            r['maximum allowed'] = str(max(int(r['maximum allowed']), RAISE[r['display_name']]))
for b in BLOCKS:
    ops += [{'op': 'clear', 'tag': T, 'block': 'Block:' + b}, {'op': 'add', 'tag': T, 'block': 'Block:' + b, 'count': len(rows[b])}]
    for i in sorted(rows[b]):
        for k, val in rows[b][i].items():
            ops.append({'op': 'set', 'tag': T, 'field': f'Block:{b}[{i}]/{k}', 'value': val})
# Kill volume (user 2026-12-19, Boarding Action mark 6: a player falling between the ships reached the bottom of the
# map, about 290 units down, alive): everything under Boarding Action more than 7 units below its lowest deck (-4.8;
# Halo 3 tests the biped's object position, 0.44 above the feet). Corner and size, bundle coordinates (make_bundle offset).
KILL = [('kill_boardingaction_fall', (-60.0, -40.0, -300.0), (140.0, 560.0, 300.0 - 7.0))]
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:scenario kill triggers'}, {'op': 'clear', 'tag': T, 'block': 'Block:trigger volumes'},
        {'op': 'add', 'tag': T, 'block': 'Block:trigger volumes', 'count': len(KILL)},
        {'op': 'add', 'tag': T, 'block': 'Block:scenario kill triggers', 'count': len(KILL)}]
for i, (name, pos, ext) in enumerate(KILL):
    v = 'Block:trigger volumes[%d]/' % i
    ops += [{'op': 'set', 'tag': T, 'field': v + 'name', 'value': name},
            {'op': 'set', 'tag': T, 'field': v + 'forward', 'value': '1,0,0'},
            {'op': 'set', 'tag': T, 'field': v + 'up', 'value': '0,0,1'},
            {'op': 'set', 'tag': T, 'field': v + 'position', 'value': '%.4f,%.4f,%.4f' % pos},
            {'op': 'set', 'tag': T, 'field': v + 'extents', 'value': '%.4f,%.4f,%.4f' % ext},
            {'op': 'set', 'tag': T, 'field': 'Block:scenario kill triggers[%d]/trigger volume' % i, 'value': str(i)}]
print(te.edit(ops, timeout=1800)[-80:], {b: len(rows[b]) for b in BLOCKS})
