"""Inside Blender: export the Foundry-imported Reach elevator (elevator-reach-source.blend) as Halo 3 sources with the
unchanged General-101 exporter, as Battle Canyon's export_h3_props.py / export_h3_wheel_animation.py did:
render, collision ('@' objects) and physics ('$' objects) JMS, markers ('#'), and the 'position' overlay as
`device position.JMO` (the device-machine animation name, as Elongation's belt_tread). Foundry transform back to Max
units. Each material is named by its Reach shader's file name (the level's materials use the same names).
Output: .local\\h3ek-source\\data\\levels\\test\\reflection\\objects\\reflection_elevator. Run through launch.py."""
from pathlib import Path
import json, sys, traceback
import bpy

OLD = Path(r'C:\X360\ISOs\H3M\.local\OpenH3M-source\work')
KIT = Path(r'C:\Programming\GitHub\OpenH3M\.local\asset-kit-hrek')
OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\reflection-rebuild')
DATA = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\data\levels\test\reflection\objects\reflection_elevator')
sys.path.insert(0, str(OLD / 'halo4-to-h3/python-packages-313')); sys.path.insert(0, str(OLD / 'halo4-to-h3/upstream/Foundry-1.9.19'))
sys.path.insert(0, str(OLD / 'stock-h3-audit/upstream/Halo-Asset-Blender-Development-Toolset-81e86bf98aee4607a2159ff9a22a223a1a91c9d7'))


import addon_utils
addon_utils.enable('io_scene_foundry', default_set=True, persistent=False)
addon_utils.enable('io_scene_halo', default_set=True, persistent=False)


def main():
    from io_scene_foundry import utils
    from io_scene_halo.file_jms import export_jms
    from io_scene_halo.file_jma import export_jma
    from io_scene_halo.global_functions import global_functions
    scene = bpy.context.scene
    project = bpy.context.preferences.addons['io_scene_foundry'].preferences.projects.add()
    project.name = project.project_name = scene.nwo.scene_project
    project.project_path = str(KIT); project.tags_directory = str(KIT / 'tags'); project.data_directory = str(KIT / 'data'); project.corinth = False
    action = bpy.data.actions[0]
    arm = next(o for o in scene.objects if o.type == 'ARMATURE')
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    assert scene.nwo.scale == 'blender' and scene.nwo.forward_direction == 'y-'
    utils.transform_scene(bpy.context, 1 / .03048, utils.rotation_diff_from_forward('y-', 'x'), 'y-', 'x', actions=[action])
    scene.nwo.scale = 'max'; scene.nwo.forward_direction = 'x'
    names = {}
    for o in scene.objects:
        if o.type == 'EMPTY': o.name = '#' + o.name.lstrip('#'); continue
        if o.type != 'MESH': continue
        kind = o.data.nwo.mesh_type
        if kind.endswith('_collision'): o.name = '@' + o.name.lstrip('@')
        elif kind.endswith('_physics'): o.name = '$' + o.name.lstrip('$')
        for m in o.data.materials:
            if m is None: continue
            stem = Path(m.nwo.shader_path).stem if m.nwo.shader_path else 'elevator_unshaded'
            m.ass_jms.name_override = stem; names[m.name] = stem
    arm = next(o for o in scene.objects if o.type == 'ARMATURE')
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.context.view_layer.update()
    common = dict(game_title='halo3', jms_version=8213, permutation_ce='default', level_of_detail_ce='superhigh',
                  generate_checksum=True, file_checksum=0, folder_structure=False, write_textures=False, hidden_geo=True,
                  nonrender_geo=True, apply_modifiers=True, triangulate_faces=True, loop_normals=True,
                  clean_normalize_weights=False, edge_split=global_functions.EdgeSplit(False, False, 0.0, False),
                  fix_rotations=False, use_maya_sorting=False, folder_type=False, scale_value=1.0, merge_instances=False,
                  report=lambda level, msg: print(level, msg, flush=True))
    for sub, flags in (('render', (True, False, False)), ('collision', (False, True, False)), ('physics', (False, False, True))):
        path = DATA / sub / 'reflection_elevator.jms'; path.parent.mkdir(parents=True, exist_ok=True)
        st = export_jms.write_file(context=bpy.context, filepath=str(path), export_render=flags[0], export_collision=flags[1],
                                   export_physics=flags[2], **common)
        assert st == {'FINISHED'}, (sub, st)
    arm.animation_data.action = action
    anim = scene.nwo.animations[0]
    action.use_frame_range = True; action.frame_start = scene.frame_start = anim.frame_start; action.frame_end = scene.frame_end = anim.frame_end
    scene.render.fps = 30; scene.render.fps_base = 1
    jmo = DATA / 'animations' / 'device position.JMO'; jmo.parent.mkdir(parents=True, exist_ok=True)
    st = export_jma.write_file(context=bpy.context, filepath=str(jmo), report=lambda level, msg: print(level, msg, flush=True),
                               extension='.JMO', jma_version=16395, game_title='halo3', generate_checksum=True, file_checksum=0,
                               folder_structure=False, fix_rotations=False, use_maya_sorting=False, frame_rate_value=30, scale_value=1.0)
    assert st == {'FINISHED'}, st
    (OUT / 'elevator-export.json').write_text(json.dumps(dict(materials=names, frames=[anim.frame_start, anim.frame_end]), indent=1))
    print('ELEVATOR_EXPORTED', sorted(set(names.values())), flush=True)


def tick():
    code = 0
    try:
        win = bpy.context.window_manager.windows[0]
        area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), win.screen.areas[0])
        with bpy.context.temp_override(window=win, screen=win.screen, area=area):
            main()
    except BaseException:
        traceback.print_exc(); code = 1
    sys.stdout.flush(); sys.stderr.flush()
    print('EXPORT_EXIT', code, flush=True)
    bpy.ops.wm.quit_blender()


def load():
    bpy.ops.wm.open_mainfile(filepath=str(OUT / 'elevator-reach-source.blend'))


# open the scene first; export once Blender has rebuilt its window for the loaded file
@bpy.app.handlers.persistent
def after_load(*_):
    bpy.app.timers.register(tick, first_interval=1.0)


bpy.app.handlers.load_post.append(after_load)
bpy.app.timers.register(load, first_interval=1.0)
