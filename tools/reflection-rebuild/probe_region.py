"""Inside Blender: list the faces of a saved scene inside a world box, grouped by object and material.
Used to compare Reach's source geometry with the converted map around one spot (e.g. the elevator's top landing).
Usage (launch.py): probe_region.py -- <scene.blend> <scale to game units> <xmin> <ymin> <zmin> <xmax> <ymax> <zmax> <out.json>"""
import json, sys
import bpy

a = sys.argv[sys.argv.index('--') + 1:]
blend, scale = a[0], float(a[1]); box = list(map(float, a[2:8])); out = a[8]
bpy.ops.wm.open_mainfile(filepath=blend)
res = dict(bounds=None, hits={})
lo = [1e9] * 3; hi = [-1e9] * 3
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    mw = o.matrix_world; me = o.data
    for poly in me.polygons:
        c = mw @ poly.center; c = [v * scale for v in c]
        for k in range(3): lo[k] = min(lo[k], c[k]); hi[k] = max(hi[k], c[k])
        if all(box[k] <= c[k] <= box[k + 3] for k in range(3)):
            mat = me.materials[poly.material_index].name if me.materials and poly.material_index < len(me.materials) and me.materials[poly.material_index] else '-'
            n = mw.to_3x3() @ poly.normal
            key = f'{o.name} | {mat}'
            h = res['hits'].setdefault(key, dict(faces=0, area=0.0, zs=[], up=0, centres=[]))
            h['faces'] += 1; h['area'] += poly.area * scale * scale; h['zs'].append(round(c[2], 2))
            if n.normalized().z > 0.7: h['up'] += 1
            if len(h['centres']) < 12: h['centres'].append([round(v, 2) for v in c])
res['bounds'] = [lo, hi]
for h in res['hits'].values(): h['zs'] = sorted(set(h['zs']))[:20]
json.dump(res, open(out, 'w'), indent=1)
print('PROBE', len(res['hits']), 'groups', flush=True)
