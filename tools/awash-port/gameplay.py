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
# Forge menu names (forge_names.py): the scenario's custom object names string list carries each converted piece's
# authored English name from its source game; the 360 conversion publishes them into the Forge menu's strings
ops = [{'op': 'set', 'tag': T, 'field': 'custom object names', 'value': B.join(['levels', 'test', 'awash', 'strings', 'awash_forge.multilingual_unicode_string_list'])},
       {'op': 'set', 'tag': T, 'field': 'type', 'value': 'multiplayer'},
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
# Kill volumes: H2A Awash's six (ca_forge_skybox03_triggers.scenario, all named "kill", bounding boxes from their corner,
# H2A world units = these): four walls and a ceiling around the play space unchanged; the ocean one with its top lowered
# from the water surface (-45.45) so the kill comes at neck depth (see NECK/BODY) (user 2026-12-02: "not kill the player until
# they are neck deep in the water. That way forging in water can be part of the fun"); the floor under the water is now
# 20 units down (prepare_h3_scene.py)
NECK = 0.55   # Spartan neck height above the feet
BODY = 0.44   # the point Halo 3 tests against kill volumes: the biped's object position, 0.44 above the feet (measured
              # 2026-12-03 with the PC port's map track: body -43.96 standing on the grid at -44.4); so the kill volume's top
              # sits NECK - BODY under the surface and the kill comes when the water reaches the neck
KILL = [('kill_wall_east', (265.3134, -550.0081, -49.92411), (152.4289, 1066.668, 274.3333)),
        ('kill_wall_north', (-482.9575, 255.2762, -58.93861), (901.8815, 344.305, 273.3504)),
        ('kill_wall_south', (-557.3983, -666.8546, -59.88298), (919.7962, 382.1537, 289.7024)),
        ('kill_wall_west', (-640.6241, -518.2991, -57.72396), (335.4511, 1044.236, 274.3245)),
        ('kill_ocean', (-494.9767, -504.1426, -203.0069), (849.4434, 919.5204, (-45.44 - (NECK - BODY)) - (-203.0069))),
        ('kill_ceiling', (-511.1803, -487.4818, 166.3783), (870.9423, 1176.292, 145.2507))]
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
print(te.edit(ops, timeout=1200)[-120:])
