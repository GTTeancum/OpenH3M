r"""Bracketless teleporter geometry (user 2026-12-17: teleporters without brackets in a match; the bottom bracket shows
in Forge for orientation). Source: stock Halo 3 teleporter render models (sandbox.map), extracted with TagTool
ExtractModel to .local/bracketless-teleporter/extract/*.dae. Writes render JMS for three objects:
  portal_sender    the sender's green plasma only (the stock two-way uses the sender model)
  portal_receiver  the receiver's green plasma only
  bracket          the stock receiver's base plate and its direction indicator (Forge-only child object)
Each portal carries a marker 'bracket' at its origin, where the model's child object attaches.
Units: JMS units (1 world unit = 100). Run in background Blender (blender_env.run)."""
import bpy, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import blender_env, kit
blender_env.enable('io_scene_halo')
from io_scene_halo.file_jms import export_jms
from io_scene_halo.global_functions import global_functions
SRC = kit.ROOT / '.local/bracketless-teleporter/extract'

def parts(dae):
    """[(material, positions, uvs, triangles)] in node order (part_N <-> instance_material order)."""
    t = (SRC / dae).read_text(encoding='utf8')
    mats = re.findall(r'<instance_material[^>]*target="#objects_multi_shaders_([^"]+)"', t)
    meshes = re.findall(r'<node[^>]*name="default:default:mesh_0:part_\d+"[^>]*>.*?<instance_controller url="#(meshId\d+)-skin"', t, re.S)
    out = []
    for mid, mat in zip(meshes, mats):
        g = re.search(r'<geometry id="%s".*?</geometry>' % mid, t, re.S).group(0)
        arr = lambda suffix: list(map(float, re.search(r'<float_array id="%s-%s-array"[^>]*>([^<]*)' % (mid, suffix), g).group(1).split()))
        p, uv = arr('positions'), arr('tex0')
        idx = list(map(int, re.search(r'<p>([^<]*)</p>', g).group(1).split()))
        out.append((mat, [tuple(p[i:i + 3]) for i in range(0, len(p), 3)], [tuple(uv[i:i + 2]) for i in range(0, len(uv), 2)],
                    [tuple(idx[i:i + 3]) for i in range(0, len(idx), 3)]))
    return out

def armature():
    arm = bpy.data.objects.new('Armature', bpy.data.armatures.new('skel')); bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    b = arm.data.edit_bones.new('b_frame'); b.head = (0, 0, 0); b.tail = (0, 0, 10); bpy.ops.object.mode_set(mode='OBJECT')
    return arm

def mesh(arm, name, mat, pos, uvs, tris):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x * 100, y * 100, z * 100) for x, y, z in pos], [], tris); me.update()
    me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    layer = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices:
            u, v = uvs[me.loops[li].vertex_index]; layer.data[li].uv = (u, 1 - v)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = 'b_frame'; o.matrix_world = arm.matrix_world.copy()
    return o

def marker(arm, name):
    me = bpy.data.meshes.new(name); bpy.ops.mesh.primitive_uv_sphere_add(radius=1)
    o = bpy.context.active_object; o.name = name
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = 'b_frame'; o.matrix_world = arm.matrix_world.copy()
    return o

def export(name, build):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    arm = armature(); build(arm); bpy.context.view_layer.update()
    d = kit.DATA / 'objects' / 'multi' / 'bracketless_teleporter' / name / 'render'; d.mkdir(parents=True, exist_ok=True)
    st = export_jms.write_file(context=bpy.context, filepath=str(d / (name + '.jms')), game_title='halo3', jms_version=8213,
        permutation_ce='default', level_of_detail_ce='superhigh', generate_checksum=True, file_checksum=0, folder_structure=False,
        write_textures=False, hidden_geo=True, nonrender_geo=True, export_render=True, export_collision=False, export_physics=False,
        apply_modifiers=True, triangulate_faces=True, loop_normals=False, clean_normalize_weights=False,
        edge_split=global_functions.EdgeSplit(False, False, 0.0, False), fix_rotations=False, use_maya_sorting=False,
        folder_type=False, scale_value=1.0, merge_instances=False, report=lambda l, m: print(l, m, flush=True))
    print('EXPORTED', name, st, flush=True)

sender, receiver = parts('teleporter_sender.dae'), parts('teleporter_reciever.dae')
print('sender parts', [p[0] for p in sender], 'receiver parts', [p[0] for p in receiver], flush=True)
pick = lambda ps, mat: next(p for p in ps if p[0] == mat)
def portal(src, mat):
    def build(arm):
        m, p, uv, t = pick(src, mat); mesh(arm, 'plasma', m, p, uv, t); marker(arm, '#bracket')
    return build
def bracket(arm):
    for mat in ('2way_teleporter', 'indicator_illum'):
        m, p, uv, t = pick(receiver, mat); mesh(arm, mat, m, p, uv, t)
export('portal_sender', portal(sender, 'green_plasma_sender'))
export('portal_receiver', portal(receiver, 'green_plasma_receiver'))
export('bracket', bracket)
