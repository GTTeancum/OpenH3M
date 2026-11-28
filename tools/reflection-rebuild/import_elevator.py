"""Inside Blender: unchanged Foundry 1.9.19 imports Reach's Reflection elevator (HREK
objects\\levels\\shared\\device_machines\\ivory_tower_elevator\\ivory_tower_elevator.model): render, collision, physics,
markers and its one animation ('position', 28-frame overlay over 5 nodes). Saves the scene and an inventory.
Run through launch.py."""
from pathlib import Path
import hashlib, json, sys, traceback
import bpy

OLD = Path(r'C:\X360\ISOs\H3M\.local\OpenH3M-source\work\halo4-to-h3')
KIT = Path(r'C:\Programming\GitHub\OpenH3M\.local\asset-kit-hrek')
SOURCE = KIT / 'tags/objects/levels/shared/device_machines/ivory_tower_elevator/ivory_tower_elevator.model'
OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\reflection-rebuild')


def run():
    import addon_utils
    sys.path.insert(0, str(OLD / 'python-packages-313')); sys.path.insert(0, str(OLD / 'upstream/Foundry-1.9.19'))
    addon_utils.enable('io_scene_foundry', default_set=True, persistent=False)
    prefs = bpy.context.preferences.addons['io_scene_foundry'].preferences
    project = prefs.projects.add(); project.name = project.project_name = 'Reach HREK'
    project.project_path = str(KIT); project.tags_directory = str(KIT / 'tags'); project.data_directory = str(KIT / 'data')
    project.corinth = False
    scene = bpy.context.scene; scene.nwo.scene_project = project.name; scene.nwo_export.show_output = False
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    before = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    r = bpy.ops.nwo.foundry_import(filepath=str(SOURCE), build_blender_materials=False, tag_import_lights=False,
                                   tag_collision=True, tag_physics=True, tag_markers=True, tag_animation=True,
                                   graph_import_animations=True, setup_as_asset=False)
    assert r == {'FINISHED'}, r
    obs = list(scene.objects)
    report = dict(status='finished', source_unchanged=hashlib.sha256(SOURCE.read_bytes()).hexdigest() == before,
                  objects=[dict(name=o.name, type=o.type, mesh_type=o.data.nwo.mesh_type if o.type == 'MESH' else None,
                                faces=len(o.data.polygons) if o.type == 'MESH' else None, parent=o.parent.name if o.parent else None,
                                parent_bone=o.parent_bone) for o in obs],
                  materials=sorted({m.nwo.shader_path for o in obs if o.type == 'MESH' for m in o.data.materials if m}),
                  actions=[dict(name=a.name, frames=list(a.frame_range)) for a in bpy.data.actions],
                  animations=[dict(name=a.name, type=a.animation_type, start=a.frame_start, end=a.frame_end) for a in scene.nwo.animations])
    (OUT / 'elevator-import.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'elevator-reach-source.blend'))
    print('ELEVATOR_IMPORT', len(obs), flush=True)


def tick():
    try: run()
    except BaseException: traceback.print_exc()
    finally:
        sys.stdout.flush(); sys.stderr.flush(); bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick, first_interval=1.0)
