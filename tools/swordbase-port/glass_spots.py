"""Blender (launch.py): where Sword Base's glass is. Opens the Foundry import of Bungie's scenario and lists, for every
material whose name contains "glass", its face count, area and its largest faces (world centre and normal), so test
cameras can be placed facing each kind of glass. Writes .local\\swordbase\\glass\\glass_spots.txt."""
import bpy, collections
from pathlib import Path

SRC = r'C:\Programming\GitHub\OpenH3M\.local\swordbase\swordbase-reach-source.blend'
OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\swordbase\glass\glass_spots.txt')
bpy.ops.wm.open_mainfile(filepath=SRC)
dg = bpy.context.evaluated_depsgraph_get()
faces = collections.defaultdict(list)
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    me = o.evaluated_get(dg).to_mesh()
    mw = o.matrix_world; nm = mw.to_3x3().inverted().transposed()
    mats = [s.material.name if s.material else '' for s in o.material_slots]
    for p in me.polygons:
        name = mats[p.material_index] if p.material_index < len(mats) else ''
        if 'glass' not in name.lower(): continue
        c = mw @ p.center; n = (nm @ p.normal).normalized()
        faces[name].append((p.area, tuple(round(v, 3) for v in c), tuple(round(v, 3) for v in n), o.name))
    o.evaluated_get(dg).to_mesh_clear()
lines = []
for name, fl in sorted(faces.items()):
    fl.sort(reverse=True)
    lines.append(f'{name}: {len(fl)} faces, area {sum(f[0] for f in fl):.1f}')
    for a, c, n, on in fl[:12]:
        lines.append(f'   area {a:.2f} centre {c} normal {n} object {on}')
OUT.write_text('\n'.join(lines) + '\n')
print('\n'.join(lines[:60]))
bpy.ops.wm.quit_blender()
