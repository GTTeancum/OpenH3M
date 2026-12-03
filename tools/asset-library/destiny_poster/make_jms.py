r"""Destiny Awaits poster panel (user 2026-12-01): render, collision and physics JMS for a flat poster at the size of ODST's
poster_asklon decal (radius 0.3, aspect 0.5: 0.6 x 0.3 world units = 60 x 30 JMS units), 1 JMS unit (3 cm) thick,
facing +X, origin at the centre of the back face (sits flush on a wall). Front carries the whole poster texture; the
back and edges use the poster's teal border. Run in background Blender (blender_env.run)."""
import bpy, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import blender_env, kit
blender_env.enable('io_scene_halo')
from io_scene_halo.file_jms import export_jms
from io_scene_halo.global_functions import global_functions
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
H, W, T = 60.0, 30.0, 1.0
arm = bpy.data.objects.new('Armature', bpy.data.armatures.new('skel')); bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
b = arm.data.edit_bones.new('b_frame'); b.head = (0, 0, 0); b.tail = (0, 0, 10); bpy.ops.object.mode_set(mode='OBJECT')
def box(name, mat, uv_front, x0=0, x1=None, y0=None, y1=None, z0=None, z1=None, planar=False):
    me = bpy.data.meshes.new(name)
    x1 = T if x1 is None else x1; y0 = -W / 2 if y0 is None else y0; y1 = W / 2 if y1 is None else y1
    z0 = -H / 2 if z0 is None else z0; z1 = H / 2 if z1 is None else z1
    v = [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)]
    f = [(0, 1, 2, 3), (5, 4, 7, 6), (4, 0, 3, 7), (1, 5, 6, 2), (3, 2, 6, 7), (4, 5, 1, 0)]   # front, back, sides, top, bottom
    me.from_pydata(v, [], f); me.update()
    m = bpy.data.materials.get(mat) or bpy.data.materials.new(mat); me.materials.append(m)
    if planar:   # frame bars: box-projected texture coordinates in metres-ish (stock metal tiles)
        uv = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            nx, ny, nz = [abs(c) for c in poly.normal]
            for li in poly.loop_indices:
                vx, vy, vz = v[me.loops[li].vertex_index]
                uv.data[li].uv = ((vy, vz) if nx > max(ny, nz) else (vx, vz) if ny > nz else (vx, vy))
                uv.data[li].uv = (uv.data[li].uv[0] / 30, uv.data[li].uv[1] / 30)
    if uv_front:
        uv = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices:
                vx, vy, vz = v[me.loops[li].vertex_index]
                if poly.index == 0: uv.data[li].uv = ((vy + W / 2) / W, (vz + H / 2) / H)   # viewer facing -X: right is +Y
                else:   # back and edges: a thin strip of the teal border, spread so no triangle has zero texture area
                    a, c = {1: (vy, vz), 2: (vx, vz), 3: (vx, vz), 4: (vy, vx), 5: (vy, vx)}[poly.index]
                    span = {1: (W, H), 2: (T, H), 3: (T, H), 4: (W, T), 5: (W, T)}[poly.index]
                    uv.data[li].uv = (0.004 + 0.008 * (a / span[0] + 0.5 if poly.index in (1, 4, 5) else a / span[0]),
                                      0.1 + 0.8 * (c / span[1] + 0.5 if poly.index in (1, 2, 3) else c / span[1]))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = 'b_frame'; o.matrix_world = arm.matrix_world.copy()
    return o
render = box('poster', 'destiny_poster', True)
# frame (user 2026-12-03: "Pick a wall and frame it"): four 2-unit (6 cm) bars round the poster, 2 units deep (stands
# 1 unit / 3 cm proud of the poster face), stock Halo 3 dark metal (box_metal_corners)
F, FD = 2.0, 2.0
bars = [box('border_top', 'destiny_poster_frame', False, 0, FD, -W / 2 - F, W / 2 + F, H / 2, H / 2 + F, True),
        box('border_bottom', 'destiny_poster_frame', False, 0, FD, -W / 2 - F, W / 2 + F, -H / 2 - F, -H / 2, True),
        box('border_left', 'destiny_poster_frame', False, 0, FD, -W / 2 - F, -W / 2, -H / 2, H / 2, True),
        box('border_right', 'destiny_poster_frame', False, 0, FD, W / 2, W / 2 + F, -H / 2, H / 2, True)]
coll = box('@poster', 'flat_metal', False, 0, FD, -W / 2 - F, W / 2 + F, -H / 2 - F, H / 2 + F)
phys = box('$poster', 'flat_metal', False, 0, FD, -W / 2 - F, W / 2 + F, -H / 2 - F, H / 2 + F)
bpy.context.view_layer.update()
out = kit.DATA / 'objects' / 'scenery' / 'destiny_poster'
for kind, flags, keep in (('render', (True, False, False), render), ('collision', (False, True, False), coll), ('physics', (False, False, True), phys)):
    d = out / kind; d.mkdir(parents=True, exist_ok=True)
    st = export_jms.write_file(context=bpy.context, filepath=str(d / 'destiny_poster.jms'), game_title='halo3', jms_version=8213,
        permutation_ce='default', level_of_detail_ce='superhigh', generate_checksum=True, file_checksum=0, folder_structure=False,
        write_textures=False, hidden_geo=True, nonrender_geo=True, export_render=flags[0], export_collision=flags[1], export_physics=flags[2],
        apply_modifiers=True, triangulate_faces=True, loop_normals=True, clean_normalize_weights=False,
        edge_split=global_functions.EdgeSplit(False, False, 0.0, False), fix_rotations=False, use_maya_sorting=False,
        folder_type=False, scale_value=1.0, merge_instances=False, report=lambda l, m: print(l, m, flush=True))
    print('EXPORTED', kind, st, flush=True)
