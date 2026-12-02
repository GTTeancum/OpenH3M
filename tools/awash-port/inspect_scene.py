"""Inside Blender: list the Awash import's objects (name, type, mesh type, collection, polygons, materials, location)."""
import json, sys, traceback
from pathlib import Path
import bpy
OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\awash')
OLD = Path(r'C:\X360\ISOs\H3M\.local\OpenH3M-source\work\halo4-to-h3')
sys.path.insert(0, str(OLD / 'python-packages-313')); sys.path.insert(0, str(OLD / 'upstream/Foundry-1.9.19'))
try:
    import addon_utils; addon_utils.enable('io_scene_foundry', default_set=True, persistent=False)
    bpy.ops.wm.open_mainfile(filepath=str(OUT / 'awash-h2a-source.blend'))
    sc = bpy.context.scene
    rows = []
    for o in sc.objects:
        d = dict(name=o.name, type=o.type, coll=[c.name for c in o.users_collection], parent=o.parent.name if o.parent else None,
                 loc=[round(v, 2) for v in o.matrix_world.translation], scale=[round(v, 3) for v in o.matrix_world.to_scale()])
        if o.type == 'MESH':
            d.update(mesh_type=o.data.nwo.mesh_type, polys=len(o.data.polygons), mats=[m.name for m in o.data.materials if m],
                     dims=[round(v, 1) for v in o.dimensions], render_only=getattr(o.nwo, 'poop_render_only', None),
                     face_props=[(p.type, getattr(p, 'face_mode', '')) for p in o.data.nwo.face_props])
        rows.append(d)
    info = dict(scale=sc.nwo.scale, forward=sc.nwo.forward_direction, objects=rows)
    (OUT / 'scene-inventory.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    print('INSPECTED', len(rows), flush=True)
except BaseException:
    traceback.print_exc(); sys.stdout.flush(); sys.exit(1)
sys.exit(0)
