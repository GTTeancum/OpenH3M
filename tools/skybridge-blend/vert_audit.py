"""Blender: vertex audit of the Sky Bridge hand-edit file. Per unique mesh: vertices, triangles, distinct positions
(rounded to 0.0001), and vertices left after welding equal position+normal+UV (what a game vertex buffer would need)."""
import bpy, json
from pathlib import Path
OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\skybridge')
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'skybridge-h3-original.blend'))
users = {}
for o in bpy.data.objects:
    if o.type == 'MESH': users[o.data.name] = users.get(o.data.name, 0) + 1
tot = dict(verts=0, tris=0, positions=0, welded_full=0, loose_verts=0)
tot_world = dict(verts=0, tris=0, positions=0, welded_full=0)
rows = []
for name, n in users.items():
    m = bpy.data.meshes[name]
    v = len(m.vertices); t = sum(len(p.vertices) - 2 for p in m.polygons)
    pos = {tuple(round(c, 4) for c in vx.co) for vx in m.vertices}
    uvl = m.uv_layers.active.data if m.uv_layers.active else None
    try: m.calc_normals_split()
    except Exception: pass
    corners = set()
    for li, lp in enumerate(m.loops):
        co = tuple(round(c, 4) for c in m.vertices[lp.vertex_index].co)
        nm = tuple(round(c, 3) for c in m.corner_normals[li].vector) if hasattr(m, 'corner_normals') else ()
        uv = tuple(round(c, 4) for c in uvl[li].uv) if uvl else ()
        corners.add((co, nm, uv))
    used = {i for p in m.polygons for i in p.vertices}
    r = dict(verts=v, tris=t, positions=len(pos), welded_full=len(corners), loose_verts=v - len(used))
    for k in tot: tot[k] += r[k]
    for k in tot_world: tot_world[k] += r[k] * n
    rows.append((v, name, r))
rep = dict(unique_meshes=tot, in_world=tot_world, ratio_verts_per_tri=round(tot['verts'] / max(tot['tris'], 1), 2),
           worst=[(nm, r) for _, nm, r in sorted(rows, key=lambda x: -x[0])[:12]])
print(json.dumps(rep, indent=1))
(OUT / 'vert-audit.json').write_text(json.dumps(rep, indent=1))
