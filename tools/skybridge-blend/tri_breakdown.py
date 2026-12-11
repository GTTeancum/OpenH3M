"""Blender: triangle breakdown of a saved level file: visible vs hidden objects, by name symbol, placed copies vs shapes."""
import bpy, sys, json
from collections import Counter
f = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.open_mainfile(filepath=f)
vl = bpy.context.view_layer
c = Counter(); shapes = {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    t = sum(len(p.vertices) - 2 for p in o.data.polygons)
    vis = o.visible_get(view_layer=vl)
    sym = o.name[:1] if o.name[:1] in '%@' else 'other'
    c[('visible' if vis else 'hidden', sym)] += t
    c[('objects', 'visible' if vis else 'hidden')] += 1
    if vis: shapes[o.data.name] = t
print(json.dumps({' '.join(k): v for k, v in c.items()}, indent=1), 'visible shapes once:', sum(shapes.values()))
