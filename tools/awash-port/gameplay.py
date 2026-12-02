"""Awash gameplay in the H3EK scenario (TagEdit, official ManagedBlam): multiplayer type, a sky, player starting locations
and stock Halo 3 respawn points. PROTOTYPE: H2A's Forge maps keep their spawns in the map variant, not in the scenario,
so the starting and respawn points here are a ring around the stock layout's 5x5 platform position (the world origin),
on the Forge grid laid at the centre (forge_palette.py; top -44.4, 1 unit above the water at -45.44).
Sky: stock Last Resort (zanzibar) sky until Awash's own is converted.
Usage: gameplay.py"""
import math, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92)
T = B.join(['levels', 'test', 'awash', 'awash.scenario'])
SKY = B.join(['levels', 'test', 'awash', 'sky', 'awash_sky.scenery'])   # make_sky.py
RESPAWN = B.join(['objects', 'multi', 'spawning', 'respawn_point.scenery'])
Z = -44.3   # on the Forge grid (top -44.4, forge_palette.py; user 2026-12-02: all spawns on the grid)
ops = [{'op': 'set', 'tag': T, 'field': 'type', 'value': 'multiplayer'},
       {'op': 'clear', 'tag': T, 'block': 'Block:skies'}, {'op': 'add', 'tag': T, 'block': 'Block:skies', 'count': 1},
       {'op': 'set', 'tag': T, 'field': 'Block:skies[0]/sky', 'value': SKY},
       {'op': 'clear', 'tag': T, 'block': 'Block:player starting locations'}]
# PROTOTYPE: stock Last Resort camera exposure, haze, object lighting and performance settings (Awash's own not translated)
ZL = B.join(['levels', 'multi', 'zanzibar']) + B
for f, v in (('camera effects', 'sky' + B + 'zanzibar.camera_fx_settings'), ('atmospheric', 'sky' + B + 'zanzibar.sky_atm_parameters'),
             ('chocalate mountain', 'zanzibar.chocolate_mountain_new'), ('performance throttles', 'zanzibar.performance_throttles')):
    ops.append({'op': 'set', 'tag': T, 'field': f, 'value': ZL + v})
for i in range(8):
    a = i * math.tau / 8
    ops += [{'op': 'add', 'tag': T, 'block': 'Block:player starting locations', 'count': 1},
            {'op': 'set', 'tag': T, 'field': 'Block:player starting locations[%d]/position' % i, 'value': '%.3f,%.3f,%.3f' % (4 * math.cos(a), 4 * math.sin(a), Z)},
            {'op': 'set', 'tag': T, 'field': 'Block:player starting locations[%d]/facing' % i, 'value': '%.4f' % math.degrees(a)}]
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:scenery'}, {'op': 'clear', 'tag': T, 'block': 'Block:scenery palette'},
        {'op': 'add', 'tag': T, 'block': 'Block:scenery palette', 'count': 1},
        {'op': 'set', 'tag': T, 'field': 'Block:scenery palette[0]/name', 'value': RESPAWN}]
for i in range(16):
    a = i * math.tau / 16; r = 8 if i % 2 else 12
    team = ('defender', 'attacker')[int(math.cos(a) < 0)]
    b = 'Block:scenery[%d]/' % i; o = b + 'Struct:object data[0]/'; m = b + 'Struct:multiplayer data[0]/'
    ops += [{'op': 'add', 'tag': T, 'block': 'Block:scenery', 'count': 1},
            {'op': 'set', 'tag': T, 'field': b + 'type', 'value': '0'},
            {'op': 'set', 'tag': T, 'field': o + 'position', 'value': '%.3f,%.3f,%.3f' % (r * math.cos(a), r * math.sin(a), Z)},
            {'op': 'set', 'tag': T, 'field': o + 'rotation', 'value': '%.4f,0,0' % math.degrees(a + math.pi)},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/unique id', 'value': str(5000 + i)},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/origin bsp index', 'value': '0'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/type', 'value': 'scenery'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/source', 'value': 'editor'},
            {'op': 'set', 'tag': T, 'field': m + 'owner team', 'value': team}]
print(te.edit(ops, timeout=1200)[-120:])
