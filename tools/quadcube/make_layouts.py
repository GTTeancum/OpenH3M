"""One Forge layout per cube of the four-cube prototype (Cube A Red, Cube B Green, Cube C Blue, Cube D Yellow): each
removes the base map's spawns (cube A) and places, in its own cube, 4 respawn points, 2 slayer starting points and one
packing crate (a movable object, to show how a cube's light falls on objects). Written with h3_saved_layout (original
Halo 3 saved-layout format) against the built map, and laid out as folder saves for a private user-data folder.
Usage: make_layouts.py <quadcube.map extracted from the package> <output folder>"""
import hashlib, json, math, sys
from pathlib import Path
T = Path(r'C:\Programming\GitHub\OpenH3M\tools\warlock-conversion\snapshot\tools'); sys.path.insert(0, str(T))
from cache_reader import Cache
from h3_saved_layout import write, native_quotas
from convert_h4_layout import signature_hash
import xml.etree.ElementTree as ET
PITCH = 19.0
CUBES = [('a', 'Cube A Red', (-PITCH / 2, -PITCH / 2)), ('b', 'Cube B Green', (PITCH / 2, -PITCH / 2)),
         ('c', 'Cube C Blue', (-PITCH / 2, PITCH / 2)), ('d', 'Cube D Yellow', (PITCH / 2, PITCH / 2))]
BOUNDS = [-30.0, 30.0, -30.0, 30.0, -10.0, 20.0]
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
for key, name, (cx, cy) in CUBES:
    objects, quotas, qi = [], [], {}
    def place(leaf, x, y, yaw, z=0.1):
        datum, mx, price = menu[leaf]
        if datum not in qi:
            qi[datum] = len(quotas); quotas.append(dict(datum=datum, name=leaf, count=0, maximum=min(255, mx), price=price))
        quotas[qi[datum]]['count'] += 1
        rows = target.block(target.tags[datum & 65535]['offset'] + 0xec, 196)
        kind = target.data[next(iter(rows)) + 2] if rows else 0
        objects.append(dict(quota=qi[datum], position=[x, y, z], forward=(math.cos(yaw), math.sin(yaw), 0.0), up=(0.0, 0.0, 1.0),
                            engine_flags=0x3ff, mp_flags=12, team=8, shared_storage=0, spawn_time=0, object_type=kind,
                            shape=0, boundary=[0.0] * 4))
    for i in range(4):
        a = i * math.tau / 4; place('respawn_point', cx + 5 * math.cos(a), cy + 5 * math.sin(a), a + math.pi)
    for i in range(2):
        a = i * math.pi + math.pi / 4; place('slayer_initial_spawn_point', cx + 3 * math.cos(a), cy + 3 * math.sin(a), a + math.pi)
    place('crate_packing', cx + 3.5, cy - 3.5, 0.0, 0.0)
    spent = sum(q['count'] * q['price'] for q in quotas)
    uid = int.from_bytes(hashlib.sha256(('OpenH3M:quadcube:' + name).encode()).digest()[:8], 'big')
    layout = dict(name=name, description='Four-cube prototype: spawns in %s.' % name.lower(), unique_id=uid, date=1797552000,
                  map_id=map_id, signature_hash=signature, scenario_count=scenario_count, type_starts=starts, bounds=BOUNDS,
                  maximum_budget=maximum, spent_budget=spent, objects=objects, quotas=quotas)
    layout['quotas'], layout['objects'] = native_quotas(target, root, layout['quotas'], layout['objects'])
    data = write(layout)
    folder = out / 'saves' / ('usermap%016X0' % uid); folder.mkdir(parents=True, exist_ok=True)
    (folder / 'sandbox.map').write_bytes(data)
    manifest.append(dict(name=name, folder=folder.name, objects=len(objects), spent=spent, sha256=hashlib.sha256(data).hexdigest()))
(out / 'layouts.json').write_text(json.dumps(dict(map=str(mp), map_sha256=hashlib.sha256(mp.read_bytes()).hexdigest(), map_id=map_id,
    signature_hash=hex(signature), scenario_count=scenario_count, budget=maximum, layouts=manifest), indent=1))
print(json.dumps(manifest, indent=1))
