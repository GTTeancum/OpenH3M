"""Translate an original Halo 4 Forge layout (MCC mvar, major 50) to a native Halo 3 saved layout.

Written 2026-12-11 for Relay (343 Industries' stock Impact layout, ca_forge_bonanza_relay.mvar) on Impacted, the
Halo 3 conversion of Impact's Forge pieces. As convert_reach_layout.py: every source object is either mapped or named in
the exclusion report, no tag or object limit is raised, and the layout is written by h3_saved_layout.write.

  names     Halo 4 quota index = the scenario's map variant palette entries in order (palette, entry), variant = the
            entry's variant; read from a TagEdit dump of the Halo 4 scenario (--h4-palette)
  pieces    Impact's Forge Island building set fw_unsc_c_X -> Impacted's fi_X (the same models, converted for Awash);
            Impact's own pieces fw_bonanza_X -> bonanza_X
  gameplay  stock Halo 3 items (binding asset policy): man cannon -> Sandbox's man_cannon_forge; spawns, respawn zones,
            flag stands, hills and oddball spots -> Halo 3's per-mode spawners and goals (as the Reach converter)
  ordnance  Halo 4 drops its weapons by ordnance (initial and random drop points; no weapon is placed). Each drop point
            becomes a placed stock Halo 3 weapon: the Halo 3 counterpart of the drop's first ordnance choice that has one
            (globals\\ordnance_list order, H4EK)
  left out  Halo 4 only: Extraction objects (crates, site decals and sites labelled ext_*), soft kill/safe and kill
            volumes (Impacted keeps its own kill volume), anti-respawn zones (no Halo 3 Forge counterpart), cinematic
            cameras
  kept      --keep-scenery name,... (2026-12-12): the map's own scenery placements of those objects stay when the layout
            loads (Impacted's asteroids and mining facility, fixed scenery of the map). Every other object the map places is
            removed by the layout, as before (h3_saved_layout: keep_scenario)
Usage: convert_h4_layout.py --layout <mvar> --h4-palette <scenario dump> --map <target .map> --assets <map_palette json>
       --output <bin> --report <json> --name <name> --home <map name> --bounds x0,x1,y0,y1,z0,z1 [--signature-hash <hash>]
       [--description text] [--names-from <H3EK scenario dump>]
       [--keep-scenery asteroid_main,asteroid_second,mining_facility]
"""
import argparse
import hashlib
import json
import re
import zlib
import xml.etree.ElementTree as ET
from pathlib import Path
from cache_reader import Cache
from h4_forge_variant import read_variant
from forge_variant_pose import man_cannon_axes, reach_axes
from h3_saved_layout import write, native_quotas
from convert_reach_layout import ENGINE, thin_spawns


def signature_hash(map_bytes):
    """A saved layout's map signature hash: the bitwise NOT of the CRC-32 of the map header's 256-byte RSA signature
    (0x36c..0x46c). The game discards a saved layout's objects when it does not match the map (seen 2026-12-11: Relay
    with Sandbox's 0x59a2a65c on Impacted, which carries Valhalla's signature, loaded empty). Sandbox, Forge Gulch,
    Forge Cove and Installation 08 keep Sandbox's signature: 0x59a2a65c; Valhalla and Impacted: 0xa9494ae8."""
    return ~zlib.crc32(map_bytes[0x36c:0x46c]) & 0xffffffff

# Halo 4 labels -> Halo 3 game engine flags (Reach's table, plus Halo 4's Flood spawn label)
ENGINE = dict(ENGINE, fld_spawn=256)
# globals\ordnance_list.game_globals_ordnance_list order (H4EK) -> stock Halo 3 weapon tag leaf
ORDNANCE = ['spartan_laser', 'rocket_launcher', 'sniper_rifle', 'energy_blade', 'gravity_hammer', 'needler',
            'brute_shot',        # concussion rifle (as Reach's concussion rifle)
            None,                # rail gun: no Halo 3 counterpart
            'flak_cannon',       # fuel rod cannon (Halo 3's fuel rod gun)
            'brute_shot',        # sticky detonator (as Reach's grenade launcher)
            'beam_rifle', None, 'shotgun',
            None, None, None, None, None, None,   # overshield, grenades, speed, damage: not weapon drops
            'shotgun',           # scattershot
            None,                # binary rifle
            None,                # saw
            None,                # forerunner grenades
            'assault_rifle', 'smg', 'battle_rifle', 'magnum', 'plasma_pistol', 'plasma_rifle', 'covenant_carbine',
            'battle_rifle', 'battle_rifle', 'magnum']
# Halo 3 respawn times for the placed weapons (seconds; Halo 4 drops on its game type's ordnance timer instead)
RESPAWN = {'rocket_launcher': 180, 'spartan_laser': 180, 'sniper_rifle': 120, 'beam_rifle': 120, 'shotgun': 120,
           'energy_blade': 120, 'gravity_hammer': 120, 'flak_cannon': 120, 'brute_shot': 90}
GOALS = {'ctf_flag_return': ('ctf_flag_return_area', 'ctf_flag_spawn_point'), 'koth_hill': ('koth_hill_static',),
         'oddball_ball': ('oddball_ball_spawn_point',)}


def h4_palette(text):
    entries = {}
    for line in text.split('\n'):
        m = re.match(r'Block:map variant palettes\[(\d+)\]/Block:entries\[(\d+)\]/Block:variants\[(\d+)\]/object\t\w+\t(.*)',
                     line.strip())
        if m:
            entries.setdefault((int(m[1]), int(m[2])), []).append(m[4].strip())
    return [entries[k] for k in sorted(entries)]


BLOCKS = ['mv vehicle palette', 'mv weapon palette', 'mv equipment palette', 'mv scenery palette', 'mv teleporters palette',
          'mv goals palette', 'mv spawners palette']


def fill_names(palette, dump_text):
    """Name the menu entries the built map leaves unnamed (Impacted's own pieces) from the source scenario's Forge menus
    (a TagEdit dump of the H3EK scenario the map was built from): same menu, same row."""
    rows = {}
    for line in dump_text.split('\n'):
        m = re.match(r'Block:(mv [a-z ]+palette)\[(\d+)\]/name\t\w+\t(.*)', line.strip())
        if m and m[1] in BLOCKS: rows[(BLOCKS.index(m[1]) + 1, int(m[2]))] = m[3].strip().rsplit('.', 1)[0]
    for entry in palette:
        source = rows.get((entry['kind'], entry['index']))
        if source is None: raise ValueError('Menu entry %d/%d not in the source scenario' % (entry['kind'], entry['index']))
        # named entries keep the map's own name (the 360 conversion swaps some MCC-only stock variants, smg_silenced -> smg)
        if not entry['name']:
            if not source.split('\\')[-1]: raise ValueError('Unnamed source menu row %d/%d' % (entry['kind'], entry['index']))
            entry['name'] = source


# Halo 3 holds 20 starting spawns per type; Relay has 63 (free for all 15, teams 0-3 eight each, teams 4-7 four each).
# Starting points go first to free for all and the first two teams, the common Halo 3 games: up to 8 neutral, 4 each for
# teams 0 and 1, 2 each for teams 2 and 3, then any room left round the teams in that order; within a team the points
# nearest its centre and then the most isolated, as thin_spawns does
FIRST = {8: 8, 0: 4, 1: 4, 2: 2, 3: 2}


def thin_starts(objects, quotas):
    removed = []
    for index, q in enumerate(quotas):
        rows = [o for o in objects if o['quota'] == index]
        limit = min(255, q['maximum'])
        if len(rows) <= limit or not q['name'].endswith('initial_spawn_point'): continue
        teams = {}
        for o in rows: teams.setdefault(o['team'], []).append(o)
        order = [t for t in (8, 0, 1, 2, 3, 4, 5, 6, 7) if t in teams]
        share = {t: min(FIRST.get(t, 0), len(teams[t])) for t in order}
        while sum(share.values()) < limit:
            grew = False
            for t in order:
                if sum(share.values()) < limit and share[t] < len(teams[t]): share[t] += 1; grew = True
            if not grew: break
        def distance(a, b): return sum((x - y) ** 2 for x, y in zip(a['position'], b['position']))
        keep = []
        for t in order:
            group, chosen = teams[t], []
            if not share[t]: continue
            centre = {'position': [sum(o['position'][k] for o in group) / len(group) for k in range(3)]}
            chosen.append(min(group, key=lambda o: (distance(o, centre), o['source_slot'])))
            while len(chosen) < share[t]:
                chosen.append(max((o for o in group if o not in chosen),
                                  key=lambda o: (min(distance(o, c) for c in chosen), -o['source_slot'])))
            keep += chosen
        removed += [o for o in rows if o not in keep]
        q['count'] = len(keep)
    return [o for o in objects if o not in removed], removed


def choose(name, obj):
    """Target tag leaves for one Halo 4 object, or (None, reason)."""
    leaf = name.split('\\')[-1].rsplit('.', 1)[0]
    labels = [l for l in obj['labels'] if l]
    label = labels[0] if labels else None
    # Extraction-only objects; team spawns labelled both team_spawn and extraction serve the team modes too and stay
    if any(l.startswith('ext_') or (l == 'extraction' and leaf != 'initial_spawn_point') for l in labels):
        return None, 'Halo 4 Extraction mode object (%s); Halo 3 has no Extraction' % leaf
    if leaf in ('kill_volume', 'soft_kill_volume', 'soft_safe_volume'):
        return None, 'Halo 4 %s; Impacted keeps its own kill volume under the level' % leaf
    if leaf == 'weak_anti_respawn_zone':
        return None, 'Halo 4 anti-respawn zone has no Halo 3 Forge counterpart'
    if leaf == 'mp_cinematic_camera':
        return None, 'Halo 4 cinematic camera marker has no saved-layout counterpart'
    if leaf.startswith('fw_unsc_c_'):
        return ['fi_' + leaf[10:]], None
    if leaf.startswith('fw_bonanza_'):
        return ['bonanza_' + leaf[11:]], None
    if leaf == 'fw_cannon_man':
        return ['man_cannon_forge'], None
    if leaf == 'initial_spawn_point':
        return ['infection_initial_spawn_point' if 'fld_spawn' in labels else 'slayer_initial_spawn_point'], None
    if leaf == 'respawn_point':
        return ['respawn_point'], None
    if leaf == 'respawn_zone':
        return [{'ctf_res_zone': 'ctf_flag_at_home_respawn_zone', 'ctf_res_zone_away': 'ctf_flag_away_respawn_zone'}
                .get(label, 'slayer_respawn_zone')], None
    if leaf in ('initial_drop_point', 'random_drop_point'):
        for o in obj['ordnance']:
            if o < len(ORDNANCE) and ORDNANCE[o]:
                return [ORDNANCE[o]], None
        return None, 'Halo 4 ordnance drop with no Halo 3 weapon counterpart: %s' % obj['ordnance']
    if label in GOALS and leaf in ('ctf_flag_stand', 'mp_hill_beacon', 'storm_mp_circle'):
        return list(GOALS[label]), None
    raise ValueError('Unreviewed Halo 4 object %s (labels %s)' % (name, labels))


def convert(args):
    repo = Path(__file__).resolve().parents[4]
    for p in (args.output, args.report):
        if not p.resolve().is_relative_to(repo): raise ValueError('Output outside repository')
    source_bytes = args.layout.read_bytes()
    v = read_variant(source_bytes)
    palette = h4_palette(args.h4_palette.read_text(encoding='utf-8'))
    assets = json.loads(args.assets.read_text())
    if args.names_from: fill_names(assets['palette'], args.names_from.read_text(encoding='utf-8'))
    target = Cache(args.map)
    try:
        signature = signature_hash(args.map.read_bytes())
        if args.signature_hash is not None and int(args.signature_hash, 0) != signature:
            raise ValueError('Map signature hash is %#x, not %s' % (signature, args.signature_hash))
        if hashlib.sha256(args.map.read_bytes()).hexdigest() != assets['sha256']:
            raise ValueError('Base map does not match palette manifest')
        root = next(t['offset'] for t in target.tags.values() if t['group'] == 'scnr')
        schema = ET.parse(Path(__file__).resolve().parents[1] / 'reference/plugins/scnr.xml').getroot()
        starts = [-1] * 14; scenario_count = 0
        for kind, label in ((1, 'Vehicles'), (2, 'Weapons'), (3, 'Equipment'), (6, 'Scenery'), (10, 'Crates')):
            field = next(f for f in schema if f.get('name') == label)
            count = target.u(root + int(field.get('offset'), 0))
            if count: starts[kind] = scenario_count
            scenario_count += count
        bounds = [float(x) for x in args.bounds.split(',')]
        keep = []
        if args.keep_scenery:
            wanted = set(args.keep_scenery.split(','))
            pal = list(target.block(root + 0xC8, 0x30))          # scenery palette (scnr.xml), tag reference at +0
            # the built map keeps no names for the map's own new tags: those come from the H3EK scenario dump, same row
            dumped = {}
            if args.names_from:
                for line in args.names_from.read_text(encoding='utf-8', errors='replace').splitlines():
                    m = re.match(r'Block:scenery palette\[(\d+)\]/name\t\w+\t(.*)$', line)
                    if m: dumped[int(m[1])] = m[2].strip()
                if dumped and len(dumped) != len(pal): raise ValueError('Scenery palette of the dump and the map differ')
            for i, row in enumerate(target.block(root + 0xBC, 0xB4)):   # scenery placements (scnr.xml)
                k = target.unpack('h', row)[0]
                if not 0 <= k < len(pal): continue
                datum = target.u(pal[k] + 12)
                name = (target.name(datum & 65535) or dumped.get(k, '')).split('\\')[-1].split('.')[0]
                if name not in wanted: continue
                position = list(target.unpack('3f', row + 8))
                yaw, pitch, roll = target.unpack('3f', row + 0x14)
                if abs(yaw) + abs(pitch) + abs(roll) > 1e-6: raise ValueError(f'{name}: kept scenery must be unrotated')
                keep.append(dict(slot=starts[6] + i, name=name, position=position))
                wanted.discard(name)
            if wanted: raise ValueError('Scenery to keep not placed in the map: ' + ', '.join(sorted(wanted)))

        def entry_for(leaf):
            found = [p for p in assets['palette'] if (p['name'] or '').split('\\')[-1] == leaf]
            if len(found) != 1: raise ValueError('No unique native match for %s (%d)' % (leaf, len(found)))
            return found[0]

        objects, quotas, quota_index, excluded, coverage = [], [], {}, [], []

        def place(entry, source_slot, position, forward, up, team=8, engine=0x3ff, mp_flags=12, spawn=0, sequence=0,
                  shape=0, boundary=(0., 0., 0., 0.), channel=0):
            datum = entry['datum']
            if datum not in quota_index:
                quota_index[datum] = len(quotas)
                quotas.append(dict(datum=datum, name=entry['name'], count=0,
                                   maximum=min(255, entry['maximum']) if entry['maximum'] > 0 else 255,
                                   price=entry['price']))
            quota = quota_index[datum]; quotas[quota]['count'] += 1
            rows = target.block(target.tags[datum & 65535]['offset'] + 0xec, 196)
            kind = target.data[next(iter(rows)) + 2] if rows else 0
            shared = channel if kind in (9, 10, 11) else sequence & 255
            objects.append(dict(source_slot=source_slot, quota=quota, position=list(position), forward=forward, up=up,
                                engine_flags=engine, mp_flags=mp_flags, team=team, shared_storage=shared,
                                spawn_time=spawn, object_type=kind, shape=shape, boundary=list(boundary)))

        for obj in v['objects']:
            name = palette[obj['quota']][obj['variant']]
            chosen, reason = choose(name, obj)
            if reason:
                excluded.append(dict(slot=obj['slot'], source=name, reason=reason)); continue
            if obj['parent'] != -1: raise ValueError('Relative authored placement needs explicit conversion')
            if obj['scale'] != 7: raise ValueError('Scaled Halo 4 placement has no Halo 3 counterpart: %s' % name)
            labels = [l for l in obj['labels'] if l]
            mode = [l for l in labels if l in ENGINE]
            forward, up = reach_axes(dict(global_up=obj['up'] is None, up_quantized=obj['up'], angle_quantized=obj['angle']))
            if chosen == ['man_cannon_forge']: forward, up = man_cannon_axes(forward, up)
            # Halo 4 boundaries are 16-bit, 256 per world unit (storm_mp_circle's default cylinder: radius 1, top 0.5)
            dims = [q / 256 for q in obj['boundary']]
            boundary = ([0., 0., 0., 0.] if obj['shape'] == 0 else [dims[0], 0., 0., 0.] if obj['shape'] == 1 else
                        [dims[0], 0., dims[1], dims[2]] if obj['shape'] == 2 else dims)
            for leaf in chosen:
                entry = entry_for(leaf)
                weapon = obj['kind'] in (32, 33)
                place(entry, obj['slot'], obj['position'], forward, up, team=obj['team'] if obj['team'] >= 0 else 8,
                      engine=ENGINE[mode[0]] if mode else 0x3ff, mp_flags=obj['placement'] & 15,
                      spawn=RESPAWN.get(leaf, 45) if weapon else obj['respawn'], sequence=obj.get('sequence', 0),
                      shape=0 if leaf == 'ctf_flag_spawn_point' or weapon else obj['shape'],
                      boundary=[0.] * 4 if leaf == 'ctf_flag_spawn_point' or weapon else boundary,
                      channel=obj.get('channel', 0))
                coverage.append(dict(slot=obj['slot'], source=name, target=entry['name']))
        objects, trimmed = thin_starts(objects, quotas)
        objects, more = thin_spawns(objects, quotas)
        trimmed += more
        for o in trimmed:
            excluded.append(dict(slot=o['source_slot'], source=quotas[o['quota']]['name'],
                                 reason='Redundant spawn pruned to retain stock Halo 3 palette limit'))
        retained = {o['source_slot'] for o in objects}
        coverage = [row for row in coverage if row['slot'] in retained]
        for q in quotas:
            if q['count'] > min(255, q['maximum']):
                raise ValueError(f'Native quota exceeded: {q["name"]} {q["count"]}/{q["maximum"]}')
        spent = sum(q['count'] * q['price'] for q in quotas)
        maximum = target.unpack('f', root + 16)[0]
        if spent > maximum: raise ValueError(f'Native Forge budget exceeded: {spent}/{maximum}')
        if len(objects) > 640: raise ValueError('More than 640 objects')
        layout = dict(name=args.name, description=args.description or f'Halo 4 {args.name}, adapted for Halo 3 on {args.home}.',
                      unique_id=int.from_bytes(hashlib.sha256(('OpenH3M:' + args.name).encode()).digest()[:8], 'big'),
                      date=1792713600, map_id=target.u(root + 8), signature_hash=signature,
                      scenario_count=scenario_count, type_starts=starts, bounds=bounds,
                      maximum_budget=maximum, spent_budget=spent, objects=objects, quotas=quotas, keep_scenario=keep)
        # one quota per menu row, in the game's order (h3_saved_layout.native_quotas)
        layout['quotas'], layout['objects'] = native_quotas(target, root, layout['quotas'], layout['objects'])
        data = write(layout)
        report = dict(name=args.name, home=args.home, map_sha256=assets['sha256'],
                      source_sha256=hashlib.sha256(source_bytes).hexdigest(), source_title=v['title'],
                      bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), layout=layout, coverage=coverage,
                      excluded=excluded,
                      notes=['Stock Halo 3 gameplay items; Halo 4 ordnance drop points become placed stock Halo 3 weapons.',
                             'Halo 4 team/FFA spawn labels: Halo 3 uses the spawn team (neutral for free for all).'])
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data); args.report.write_text(json.dumps(report, indent=2))
        print(f'{args.name}: {len(objects)} placements, {len(excluded)} explicit exclusions, '
              f'{spent:g}/{maximum:g} Forge budget, {len(data):,} bytes')
    finally:
        target.close()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('layout', 'h4_palette', 'map', 'assets', 'output', 'report'):
        p.add_argument('--' + key.replace('_', '-'), dest=key, type=Path, required=True)
    p.add_argument('--name', required=True); p.add_argument('--home', required=True)
    p.add_argument('--bounds', required=True); p.add_argument('--signature-hash', help='optional check: must equal the hash computed from --map')
    p.add_argument('--description')
    p.add_argument('--names-from', type=Path, help='TagEdit dump of the source H3EK scenario: names unnamed menu entries')
    p.add_argument('--keep-scenery', help="comma-separated object names: the map's own placements of these stay")
    convert(p.parse_args())
