"""Blender 4.5: import Sky Bridge's untouched H3EK source (s3d_sky_bridgenew.original.ass): geometry and hierarchy only
(materials stay as named slots, no textures). Reports object/triangle counts and saves a .blend for hand editing."""
import bpy, sys, json, addon_utils
from collections import Counter
from pathlib import Path
ADDONS = r'C:\Programming\GitHub\OpenH3M\.local\asset-tools\addons'
ASS = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\data\levels\multi\s3d_sky_bridgenew\structure\s3d_sky_bridgenew.original.ass')
OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\skybridge')
if ADDONS not in sys.path: sys.path.insert(0, ADDONS)
addon_utils.enable('io_scene_halo', default_set=True, handle_error=print)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
print('import', bpy.ops.import_scene.ass(filepath=str(ASS), shader_gen_override='1'))
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
if not meshes: raise SystemExit('no geometry imported')
tri = 0; per = []
for o in meshes:
    t = sum(len(p.vertices) - 2 for p in o.data.polygons); tri += t; per.append((t, o.name))
users = Counter(o.data.name for o in meshes)
rep = dict(objects=len(bpy.data.objects), mesh_objects=len(meshes), unique_meshes=len(users),
           reused_meshes=sum(1 for n in users.values() if n > 1), triangles_in_world=tri,
           triangles_unique=sum(sum(len(p.vertices) - 2 for p in bpy.data.meshes[n].polygons) for n in users),
           materials=sum(1 for m in bpy.data.materials if m.users), collections=len(bpy.data.collections),
           largest_objects=sorted(per, reverse=True)[:15])
print(json.dumps(rep, indent=1))
(OUT / 'import-report.json').write_text(json.dumps(rep, indent=1))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'skybridge-h3-original.blend'), compress=True)
print('saved')
