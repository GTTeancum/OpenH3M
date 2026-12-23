"""Impact's H3EK scenario (TagEdit, official ManagedBlam): multiplayer settings, Void's sky, spawns, kill volume and the
Forge menus. User 2026-12-04: "Keep its scenery items, but all other items should be Halo 3's. The world geometry itself
can go. Reuse void's skybox, give it the same starting treatment for spawns and the grid."
  settings   multiplayer; Forge budget 10,000 (BUDGET; Relay fits with room for edits); Void's camera exposure and haze (void_lighting.py: Impact's own tags
             with Void's values) and the stock Valhalla object lighting and performance settings Void itself uses
  sky        Void's sky (build_sky.py)
  spawns     as Awash: 8 starting points and 16 respawn points in a ring on the grid, centred on the grid at GRID_XY
  fixed      Impact's second asteroid (asteroids.py), which Relay stands on, as scenery placed where Halo 4 has it; the main
             asteroid and its mining facility were taken out on 2026-12-22 (user);
             not on the Forge menu (user 2026-12-12: "Impacted will have its two stock asteroids in their stock place, no
             Forging" / "The building on Impacted's asteroid will also be implemented, also not forgable")
  grid       Awash's Forge grid (its glowing Forge World grid, 35.1 x 35.1 units, top surface at its origin) at Z_GRID
  kill       one kill volume under the whole level, top KILL_TOP (a player who falls off the grid dies on the way down;
             dropped objects come to rest on the invisible catch floor below it, make_level.py)
  Forge      Halo 3's own (Last Resort's) vehicles, weapons, equipment, teleporters, goals and spawners with their limits
             and prices. Scenery menu: Halo 3's three gameplay objects there (fusion coil, propane tank, permanent grav
             lift) and Sandbox's stock man cannon, then Impact's scenery (its 25 props, 7 rocks and 23 own structure pieces, pieces.py) and the grid;
             Halo 3's decorative crates, barrels and barriers give way to Impact's. Impact's Forge Island/Forge World
             building set (Awash's 99 converted pieces) after the stock teleporter entries, then the goal entries (Halo 3
             menus hold 64 each), as on Awash.
Usage: scenario.py"""
import math, os, re, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92); wp = lambda *p: B.join(p)
T = wp('levels', 'test', 'impact', 'impact.scenario')
W = B.join(['C:', 'Programming', 'GitHub', 'OpenH3M', '.local'])
Z_GRID = 0.0; Z = Z_GRID + 0.1; KILL_TOP = -60.0
# The grid and the spawn ring stood at the world origin until 2026-12-12, where Halo 4's mining facility stands now that it is
# placed (see 'fixed'): the grid cut through its tower (.local\forge-layouts\asteroid-fix\runs\grid1-sheet.png). Moved to
# open space between the two asteroids, clear of both (asteroid_main reaches y 66, asteroid_second x 21), in view of each.
GRID_XY = (80.0, 130.0)
# Forge budget (2026-12-11): 3,000, raised from Awash's 700 so the stock Halo 4 Relay layout fits (convert_h4_layout.py:
# its 209 building pieces at 5 and both asteroids); Halo 3's own Sandbox allows 4,500. Raised to 10,000 the same day,
# as Installation 08 (user: "If you need to up budgets, do so. People may want to make modifications of baked in Forge
# variants"): Relay leaves about 4,900 for edits. The Impacted_20261211_v3 package got it by set_forge_budget.py.
BUDGET = 10000
SKY = wp('levels', 'test', 'impact', 'sky', 'impact_sky.scenery')
GRID = wp('levels', 'test', 'awash', 'objects', 'grid', 'grid.crate')
ops = [{'op': 'set', 'tag': T, 'field': 'type', 'value': 'multiplayer'},
       {'op': 'set', 'tag': T, 'field': 'sandbox budget', 'value': str(BUDGET)},
       {'op': 'set', 'tag': T, 'field': 'custom object names', 'value': wp('levels', 'test', 'impact', 'strings', 'impact_forge.multilingual_unicode_string_list')},
       {'op': 'clear', 'tag': T, 'block': 'Block:skies'}, {'op': 'add', 'tag': T, 'block': 'Block:skies', 'count': 1},
       {'op': 'set', 'tag': T, 'field': 'Block:skies[0]/sky', 'value': SKY},
       {'op': 'set', 'tag': T, 'field': 'atmospheric', 'value': wp('levels', 'test', 'impact', 'impact.sky_atm_parameters')},
       {'op': 'set', 'tag': T, 'field': 'camera effects', 'value': wp('levels', 'test', 'impact', 'impact.camera_fx_settings')}]
for f, v in (('chocalate mountain', 'riverworld.chocolate_mountain_new'), ('performance throttles', 'riverworld.performance_throttles')):
    ops.append({'op': 'set', 'tag': T, 'field': f, 'value': wp('levels', 'multi', 'riverworld', v)})
# spawns (as Awash's gameplay.py)
ops.append({'op': 'clear', 'tag': T, 'block': 'Block:player starting locations'})
for i in range(8):
    a = i * math.tau / 8
    ops += [{'op': 'add', 'tag': T, 'block': 'Block:player starting locations', 'count': 1},
            {'op': 'set', 'tag': T, 'field': 'Block:player starting locations[%d]/position' % i, 'value': '%.3f,%.3f,%.3f' % (GRID_XY[0] + 4 * math.cos(a), GRID_XY[1] + 4 * math.sin(a), Z)},
            {'op': 'set', 'tag': T, 'field': 'Block:player starting locations[%d]/facing' % i, 'value': '%.4f' % math.degrees(a)}]
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:scenery'}, {'op': 'clear', 'tag': T, 'block': 'Block:scenery palette'},
        {'op': 'add', 'tag': T, 'block': 'Block:scenery palette', 'count': 1},
        {'op': 'set', 'tag': T, 'field': 'Block:scenery palette[0]/name', 'value': wp('objects', 'multi', 'spawning', 'respawn_point.scenery')}]
for i in range(16):
    a = i * math.tau / 16; r = 8 if i % 2 else 12
    b = 'Block:scenery[%d]/' % i; o = b + 'Struct:object data[0]/'; m = b + 'Struct:multiplayer data[0]/'
    ops += [{'op': 'add', 'tag': T, 'block': 'Block:scenery', 'count': 1},
            {'op': 'set', 'tag': T, 'field': b + 'type', 'value': '0'},
            {'op': 'set', 'tag': T, 'field': o + 'position', 'value': '%.3f,%.3f,%.3f' % (GRID_XY[0] + r * math.cos(a), GRID_XY[1] + r * math.sin(a), Z)},
            {'op': 'set', 'tag': T, 'field': o + 'rotation', 'value': '%.4f,0,0' % math.degrees(a + math.pi)},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/unique id', 'value': str(5000 + i)},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/origin bsp index', 'value': '0'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/type', 'value': 'scenery'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/source', 'value': 'editor'},
            {'op': 'set', 'tag': T, 'field': m + 'owner team', 'value': ('defender', 'attacker')[int(math.cos(a) < 0)]}]
# Impact's asteroids and mining facility, fixed (see the header): each object's origin is the centre of its bounds in Halo 4's
# world (asteroids.py writes it), so placed there with no rotation it stands where Halo 4 has it
import json
FIXED = ('asteroid_second',)   # user 2026-12-22: "drop the asteroid with the base that's on Impacted" (asteroid_main, mining_facility)
ops += [{'op': 'add', 'tag': T, 'block': 'Block:scenery palette', 'count': len(FIXED)}]
for j, n in enumerate(FIXED):
    centre = json.load(open(W + B + 'impact' + B + 'objects' + B + n + '.json'))['centre_world_units']
    b = 'Block:scenery[%d]/' % (16 + j); o = b + 'Struct:object data[0]/'
    ops += [{'op': 'set', 'tag': T, 'field': 'Block:scenery palette[%d]/name' % (1 + j), 'value': wp('levels', 'test', 'impact', 'objects', n, n + '.scenery')},
            {'op': 'add', 'tag': T, 'block': 'Block:scenery', 'count': 1},
            {'op': 'set', 'tag': T, 'field': b + 'type', 'value': str(1 + j)},
            {'op': 'set', 'tag': T, 'field': o + 'position', 'value': '%.3f,%.3f,%.3f' % tuple(centre)},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/unique id', 'value': str(5100 + j)},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/origin bsp index', 'value': '0'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/type', 'value': 'scenery'},
            {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/source', 'value': 'editor'}]
# kill volume under the level (the sky shell runs from -547 to +887, about 5,600 units square)
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:scenario kill triggers'}, {'op': 'clear', 'tag': T, 'block': 'Block:trigger volumes'},
        {'op': 'add', 'tag': T, 'block': 'Block:trigger volumes', 'count': 1}, {'op': 'add', 'tag': T, 'block': 'Block:scenario kill triggers', 'count': 1}]
v = 'Block:trigger volumes[0]/'
ops += [{'op': 'set', 'tag': T, 'field': v + 'name', 'value': 'kill_below'},
        {'op': 'set', 'tag': T, 'field': v + 'forward', 'value': '1,0,0'}, {'op': 'set', 'tag': T, 'field': v + 'up', 'value': '0,0,1'},
        {'op': 'set', 'tag': T, 'field': v + 'position', 'value': '-2900,-2900,-600'},
        {'op': 'set', 'tag': T, 'field': v + 'extents', 'value': '5800,5800,%.1f' % (KILL_TOP + 600)},
        {'op': 'set', 'tag': T, 'field': 'Block:scenario kill triggers[0]/trigger volume', 'value': '0'}]
# Forge menus
BLOCKS = ['mv vehicle palette', 'mv weapon palette', 'mv equipment palette', 'mv scenery palette', 'mv teleporters palette',
          'mv goals palette', 'mv spawners palette']
rows = {b: {} for b in BLOCKS}
for line in open(W + B + 'awash' + B + 'xml' + B + 'zanzibar.scenario.txt', encoding='utf-8').read().split('\n'):
    m = re.match(r'Block:(mv [a-z ]+palette)\[(\d+)\]/(name|display_name|maximum allowed|price per instance)\t\w+\t(.*)', line)
    if m and m.group(1) in rows: rows[m.group(1)].setdefault(int(m.group(2)), {})[m.group(3)] = m.group(4)
KEEP = ('fusion_coil', 'propane_tank', 'gravlift_permanent')   # Halo 3 gameplay objects of the stock scenery menu
rows['mv scenery palette'] = {i: r for i, r in enumerate(r for _, r in sorted(rows['mv scenery palette'].items()) if any(k in r['name'] for k in KEEP))}
# Halo 3's stock Forge man cannon (Sandbox's own entry: limit 16, price 15; its menu name is in the Forge UI's strings), 2026-12-11:
# Relay's Halo 4 man cannons become this (stock asset policy), as Reach layouts' man cannons do on Installation 08
rows['mv scenery palette'][len(rows['mv scenery palette'])] = {'name': wp('objects', 'levels', 'dlc', 'shared', 'man_cannon_forge', 'man_cannon_forge.crate'),
    'display_name': 'man_cannon_forge', 'maximum allowed': '16', 'price per instance': '15'}
crate = lambda level, n: wp('levels', 'test', level, 'objects', n, n + '.crate')
IMPACT = [l.split(';')[2] for l in open(W + B + 'impact' + B + 'pieces.txt').read().splitlines() if l.strip()]
BUILD = [l.split(';')[2] for l in open(W + B + 'awash' + B + 'pieces-fi.txt').read().splitlines() if l.strip()]
def add(b, name, mx, price):
    rows[b][len(rows[b])] = {'name': name, 'display_name': name.split(B)[-1].rsplit('.', 1)[0], 'maximum allowed': str(mx), 'price per instance': str(price)}
for n in IMPACT:
    built = os.path.exists(W + B + 'h3ek-source' + B + 'tags' + B + crate('impact', n))
    if not built: print('not built, left out of the menu:', n); continue
    add('mv scenery palette', crate('impact', n), 64 if n.startswith('bonanza_') else 16, 5 if n.startswith('bonanza_') else 2)
add('mv scenery palette', GRID, 4, 10)
for n in BUILD:
    add(next(b for b in ('mv teleporters palette', 'mv goals palette') if len(rows[b]) < 64), crate('awash', n), 64, 5)
assert all(len(r) <= 64 for r in rows.values()), {b: len(r) for b, r in rows.items()}
for b in BLOCKS:
    ops += [{'op': 'clear', 'tag': T, 'block': 'Block:' + b}, {'op': 'add', 'tag': T, 'block': 'Block:' + b, 'count': len(rows[b])}]
    for i in sorted(rows[b]):
        for k, val in rows[b][i].items():
            ops.append({'op': 'set', 'tag': T, 'field': f'Block:{b}[{i}]/{k}', 'value': val})
# placed: the grid only
ops += [{'op': 'clear', 'tag': T, 'block': 'Block:crates'}, {'op': 'clear', 'tag': T, 'block': 'Block:crate palette'},
        {'op': 'add', 'tag': T, 'block': 'Block:crate palette', 'count': 1},
        {'op': 'set', 'tag': T, 'field': 'Block:crate palette[0]/name', 'value': GRID},
        {'op': 'add', 'tag': T, 'block': 'Block:crates', 'count': 1}]
c = 'Block:crates[0]/'; o = c + 'Struct:object data[0]/'
ops += [{'op': 'set', 'tag': T, 'field': c + 'type', 'value': '0'},
        {'op': 'set', 'tag': T, 'field': o + 'position', 'value': '%.2f,%.2f,%.2f' % (GRID_XY[0], GRID_XY[1], Z_GRID)},
        {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/unique id', 'value': '6000'},
        {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/origin bsp index', 'value': '0'},
        {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/type', 'value': 'crate'},
        {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/source', 'value': 'editor'}]
print(te.edit(ops, timeout=1800)[-80:], {b: len(rows[b]) for b in BLOCKS})
