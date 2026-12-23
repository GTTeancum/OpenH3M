"""One Forge layout per Halo 1 map of the bundle (Boarding Action, Prisoner, Chiron TL-35 and TL-34), from the Halo 1 scenario's own
gameplay placements, moved with its section (make_bundle.MAPS offsets). Each layout removes the base map's spawn markers
and places, in its own map only:
  respawn_point                Halo 1 player starting locations (Halo 1 respawns at any of them); team red/blue where the
                               Halo 1 map gives both teams starting locations, otherwise neutral
  <gametype>_initial_spawn_point  8 of those starting locations for each Halo 3 game type (slayer, ctf, koth, oddball,
                               territories, assault, vip, infection), so no game type starts players in the base box
  weapons, grenades, powerups  Halo 1 netgame equipment as the stock Halo 3 item (pistol -> CE Magnum, the Forge row the
                               converter adds as in Headlong; fuel rod -> Halo 3 fuel rod gun); health packs left out
                               (AGENTS.md: CE-style health packs removed)
  teleporters                  Halo 1 teleport from/to flags as stock sender/receiver on Halo 1's channel number
  CTF flag, oddball, hills     flag spawn point + return area, ball spawn point, one hill per Halo 1 hill (cylinder
                               round its markers)
Halo 1 scenery (teleporter shields, barricades, flag bases, oxygen tanks) is not placed (user 2026-12-18: no Halo 1/2
scenery). Written with h3_saved_layout against the built map; folder saves for a private user-data folder.
Usage: make_layouts.py <h1bundle.map extracted from the package> <output folder>"""
import os, collections, hashlib, json, math, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
T = Path(r'C:\Programming\GitHub\OpenH3M\tools\warlock-conversion\snapshot\tools'); sys.path.insert(0, str(T))
from cache_reader import Cache
from h3_saved_layout import write, native_quotas
from convert_h4_layout import signature_hash
import xml.etree.ElementTree as ET
import h1tags, alcove_widths
from make_bundle import MAPS
WEAPON_LIFT = 0.08
POWERUP_LIFT = 0.35

LAYOUTS = [('boardingaction', 'Boarding Action', 'levels\\test\\boardingaction\\boardingaction'),
           ('prisoner', 'Prisoner', 'levels\\test\\prisoner\\prisoner'),
           ('chiron', 'Chiron TL-35', 'chiron_connected'),
           ('chiron34', 'Chiron TL-34', 'levels\\test\\putput\\putput')]
ITEMS = {'assault rifle': 'assault_rifle', 'pistol': 'ce_magnum', 'sniper rifle': 'sniper_rifle',
         'rocket launcher': 'rocket_launcher', 'shotgun': 'shotgun', 'plasma rifle': 'plasma_rifle',
         'plasma pistol': 'plasma_pistol', 'needler': 'needler', 'flame thrower': 'reach_dmr',
         'plasma_cannon': 'rocket_launcher', 'frag grenades': 'frag_grenade', 'plasma grenades': 'plasma_grenade',
         'powerup super shield': 'powerup_red', 'powerup invisibility': 'powerup_blue', 'group all powerups': 'powerup_red',
         'powerup health pack': None}
# plasma_cannon is Halo 1's fuel rod gun; Halo 3's (flak_cannon) is not in the multiplayer Forge menu, so its spots hold
# rocket launchers, the nearest heavy explosive weapon (2026-12-18, agent's choice, reported to the user)
# flame thrower: the DMR in its spots (user 2026-12-18: "Flamethrowers > DMR")
INITIAL = ['slayer', 'ctf', 'koth', 'oddball', 'territories', 'assault', 'vip', 'infection']
# Halo 3 map-variant game engine flags (as convert_reach_layout.py): objective objects and each game type's initial spawns
# appear in their own game type only (user 2026-12-19: CTF flag stands showed in Slayer); everything else in all
ENGINE = {'ctf': 1, 'slayer': 2, 'oddball': 4, 'koth': 8, 'territories': 32, 'assault': 64, 'vip': 128, 'infection': 256}
BOUNDS = [-170.0, 180.0, -170.0, 370.0, -80.0, 80.0]

mp, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
target = Cache(mp)
root = next(t['offset'] for t in target.tags.values() if t['group'] == 'scnr')
schema = ET.parse(T.parent / 'reference/plugins/scnr.xml').getroot()
starts = [-1] * 14; scenario_count = 0
for kind, label in ((1, 'Vehicles'), (2, 'Weapons'), (3, 'Equipment'), (6, 'Scenery'), (10, 'Crates')):
    field = next(f for f in schema if f.get('name') == label)
    count = target.u(root + int(field.get('offset'), 0))
    if count: starts[kind] = scenario_count
    scenario_count += count
menu = {}
for k in range(7):
    for row in target.block(root + 0x1e8 + k * 12, 48):
        datum = target.u(row + 12)
        if datum == 0xFFFFFFFF: continue
        menu.setdefault((target.name(datum & 65535) or '').split('\\')[-1], (datum, target.unpack('i', row + 20)[0], target.unpack('f', row + 24)[0]))
signature = signature_hash(mp.read_bytes()); maximum = target.unpack('f', root + 16)[0]; map_id = target.u(root + 8)
manifest = []
for key, name, tag in LAYOUTS:
    off = np.array(MAPS[key][1]); s = h1tags.read(tag + '.scenario')['Data']
    objects, quotas, qi, counts, skipped = [], [], {}, collections.Counter(), collections.Counter()
    def place(leaf, p, yaw, team=8, shared=0, spawn=0, shape=0, boundary=(0., 0., 0., 0.), engine=0x3ff):
        datum, mx, price = menu[leaf]
        if datum not in qi:
            qi[datum] = len(quotas); quotas.append(dict(datum=datum, name=leaf, count=0, maximum=min(255, mx) if mx > 0 else 255, price=price))
        quotas[qi[datum]]['count'] += 1; counts[leaf] += 1
        rows = target.block(target.tags[datum & 65535]['offset'] + 0xec, 196)
        kind = target.data[next(iter(rows)) + 2] if rows else 0
        q = np.asarray(p, float) + off
        forward, up = (math.cos(yaw), math.sin(yaw), 0.0), (0.0, 0.0, 1.0)
        if kind == 2:
            # weapons lie on their side, as Bungie's own Halo 3 placements do (up = forward x world up, a 90 degree roll);
            # with up = world up they stood on end (user 2026-12-19, Prisoner mark 4: "All weapons are standing on end").
            # A lying weapon's origin is its middle: start it WEAPON_LIFT above Halo 1's floor point, as the Halo 2 ports
            # do (h2_gameplay_to_h3.py), so it does not begin half inside the floor.
            up = (math.sin(yaw), -math.cos(yaw), 0.0); q = q + (0.0, 0.0, WEAPON_LIFT)
        objects.append(dict(quota=qi[datum], position=[float(x) for x in q], forward=forward, up=up,
                            engine_flags=engine, mp_flags=12, team=team, shared_storage=shared, spawn_time=spawn, object_type=kind,
                            shape=shape, boundary=list(boundary)))
    sl = s['player starting locations']
    teams = {p['team index'] for p in sl}
    two = {0, 1} <= teams
    for p in sl:
        place('respawn_point', p['position'], math.radians(p['facing']), p['team index'] if two and p['team index'] in (0, 1) else 8)
    # initial spawns: 8 per game type, spread over the map (for team maps 4 per team)
    groups = [[p for p in sl if p['team index'] == t] for t in (0, 1)] if two else [sl]
    picks = []
    for g in groups:
        pts = np.array([p['position'] for p in g]); chosen = [0]
        while len(chosen) < min(8 // len(groups), len(g)):
            d = np.min(np.linalg.norm(pts[:, None] - pts[chosen][None], axis=2), axis=1); chosen.append(int(d.argmax()))
        picks += [g[i] for i in chosen]
    for gt in INITIAL:
        for p in picks:
            place(gt + '_initial_spawn_point', p['position'], math.radians(p['facing']), p['team index'] if two and p['team index'] in (0, 1) else 8, engine=ENGINE[gt])
    for e in s['netgame equipment']:
        item = e['item collection']['path'].rsplit('\\', 1)[-1]; leaf = ITEMS[item]
        if leaf is None: skipped[item] += 1; continue
        pos = np.asarray(e['position'], float)
        # Halo 1 sets an item on the floor; Halo 3's power-up spheres stood half sunk there (user 2026-12-19, Prisoner
        # mark 14): lift them by their bounding offset (powerup_red/blue .equipment: 0,0,0.35)
        if leaf.startswith('powerup'): pos = pos + (0.0, 0.0, POWERUP_LIFT)
        place(leaf, pos, math.radians(e['facing']), spawn=min(255, int(e['spawn time'])))
    hills, balls, tele = collections.defaultdict(list), [], {6: {}, 7: {}}
    for f in s['netgame flags']:
        t, u, p = f['type']['value'], f['usage id'], np.array(f['position'])
        if t == 0:
            place('ctf_flag_spawn_point', p, math.radians(f['facing']), u if u in (0, 1) else 8, engine=ENGINE['ctf'])
            place('ctf_flag_return_area', p, math.radians(f['facing']), u if u in (0, 1) else 8, shape=2, boundary=(1.0, 0., 1.0, 0.5), engine=ENGINE['ctf'])
        elif t == 2: balls.append(p)
        elif t in (6, 7): tele[t][u] = p   # teleport from / to points: they pair the shields (below)
        elif t == 8: hills[u].append(p)
        else: skipped['flag type %d' % t] += 1
    # Teleporters (user 2026-12-18: Halo 1 style, as the installed Chiron and Boarding Action conversions): each Halo 1
    # teleporter shield is their CE wall teleporter (two-way, box trigger; build.sh), at the shield's own position and angle. Each shield has a
    # 'teleport from' and a 'teleport to' point beside it; entering a shield's 'from' channel brings you out at the other
    # shield holding that channel's 'to' point, so a shield pair is one two-way channel.
    pal = [q['name']['path'] for q in s['scenery palette']]
    shields = [q for q in s['scenery'] if 0 <= q['type'] < len(pal) and pal[q['type']] == 'scenery\\teleporter_shield\\teleporter']
    near = lambda pts, q: min(pts, key=lambda c: np.linalg.norm(np.array(pts[c]) - np.array(q['position'])))
    ends = [(near(tele[6], q), near(tele[7], q)) for q in shields] if shields else []
    pairs = sorted({frozenset(e) for e in ends}, key=min)
    if len(pairs) * 2 != len(shields): raise SystemExit(f'{name}: teleporter shields do not pair up: {ends}')
    # each box reaches both walls of its own alcove (alcove_widths.py; user 2026-12-18: a player walking along an alcove's
    # side must still be teleported)
    ends_at = [(*(np.asarray(q['position'], float) + off), math.radians(q['rotation'][0])) for q in shields]
    reach = alcove_widths.widths(key, ends_at) if shields else []
    facing = alcove_widths.outward(key, ends_at) if shields else []
    for q, e, (left, right), yaw in zip(shields, ends, reach, facing):
        if os.environ.get('H1_TELE_DEBUG'): print(name, 'channel', pairs.index(frozenset(e)), [round(float(x), 2) for x in np.asarray(q['position']) + off], round(q['rotation'][0], 1), '->', round(math.degrees(yaw), 1))
        place('hce_tele_2_way_flat_wide', q['position'], yaw, shared=pairs.index(frozenset(e)), shape=3,
              boundary=(0.4, alcove_widths.box(left, right), 2.0, 0.5))
    if shields: counts['teleporter pairs'] = len(pairs)
    # Halo 3 Forge holds 8 ball spawns and 8 hills; Boarding Action has 10 and 9: keep the 8 most spread out
    def spread(points, n=8):
        pts = np.array(points); chosen = [0]
        while len(chosen) < min(n, len(pts)):
            d = np.min(np.linalg.norm(pts[:, None] - pts[chosen][None], axis=2), axis=1); chosen.append(int(d.argmax()))
        return sorted(chosen)
    keep = spread(balls) if balls else []
    if len(balls) > len(keep): skipped['oddball spawn over 8'] += len(balls) - len(keep)
    for k in keep: place('oddball_ball_spawn_point', balls[k], 0.0, engine=ENGINE['oddball'])
    rings = []
    for u, pts in sorted(hills.items()):
        pts = np.array(pts); c = pts.mean(0); r = float(np.max(np.linalg.norm(pts[:, :2] - c[:2], axis=1)))
        rings.append(((c[0], c[1], pts[:, 2].min()), r))
    keep = spread([c for c, r in rings]) if rings else []
    if len(rings) > len(keep): skipped['hill over 8'] += len(rings) - len(keep)
    for k in keep:
        c, r = rings[k]
        place('koth_hill_static', c, 0.0, shape=2, boundary=(max(r, 1.0), 0., 2.0, 0.5), engine=ENGINE['koth'])
    over = {q['name']: (q['count'], q['maximum']) for q in quotas if q['count'] > q['maximum']}
    if over: raise SystemExit(f'{name}: over the Forge maximum: {over}')
    spent = sum(q['count'] * q['price'] for q in quotas)
    uid = int.from_bytes(hashlib.sha256(('OpenH3M:h1bundle:' + name).encode()).digest()[:8], 'big')
    layout = dict(name=name, description='%s, its own spawns and items.' % {'Chiron TL-34': 'Halo 1 Chiron TL-34', 'Chiron TL-35': 'Chiron TL-35 by Ludus: the rooms joined, no teleporters'}.get(name, 'Halo 1 ' + name + ' (literal port)'), unique_id=uid, date=1797552000,
                  map_id=map_id, signature_hash=signature, scenario_count=scenario_count, type_starts=starts, bounds=BOUNDS,
                  maximum_budget=maximum, spent_budget=spent, objects=objects, quotas=quotas)
    layout['quotas'], layout['objects'] = native_quotas(target, root, layout['quotas'], layout['objects'])
    data = write(layout)
    folder = out / 'saves' / ('usermap%016X0' % uid); folder.mkdir(parents=True, exist_ok=True)
    (folder / 'sandbox.map').write_bytes(data)
    manifest.append(dict(name=name, folder=folder.name, objects=len(objects), spent=spent, counts=dict(counts), skipped=dict(skipped),
                         sha256=hashlib.sha256(data).hexdigest()))
(out / 'layouts.json').write_text(json.dumps(dict(map=str(mp), map_sha256=hashlib.sha256(mp.read_bytes()).hexdigest(), map_id=map_id,
    signature_hash=hex(signature), scenario_count=scenario_count, budget=maximum, layouts=manifest), indent=1))
print(json.dumps(manifest, indent=1))
