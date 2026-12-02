"""Inside Blender: run unchanged Foundry 1.9.19's tag import on Halo 2 Anniversary's Awash (levels\\sway\\ca_forge_skybox03)
from the H2A MP Editing Kit (extracted into .local\\h2a\\kit), save the scene and write an inventory. Thin driver only.
Run through launch.py. Optional arg: "objects" also imports the scenario's placed objects (the stock layout)."""
from collections import Counter
from pathlib import Path
import json, sys, time, traceback
import bpy

REPO = Path(r'C:\Programming\GitHub\OpenH3M')
OLD = Path(r'C:\X360\ISOs\H3M\.local\OpenH3M-source\work\halo4-to-h3')
KIT = REPO / '.local/h2a/kit'
TAGS = KIT / 'tags'
SOURCE = TAGS / 'levels/sway/ca_forge_skybox03/ca_forge_skybox03.scenario'
OUT = REPO / '.local/awash'
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def run():
    import addon_utils
    sys.path.insert(0, str(OLD / 'python-packages-313'))
    sys.path.insert(0, str(OLD / 'upstream/Foundry-1.9.19'))
    addon_utils.enable('io_scene_foundry', default_set=True, persistent=False)
    prefs = bpy.context.preferences.addons['io_scene_foundry'].preferences
    project = prefs.projects.add()
    project.name = project.project_name = 'H2AMP'
    project.project_path = str(KIT)
    project.tags_directory = str(TAGS)
    project.data_directory = str(KIT / 'data')
    project.corinth = True
    bpy.context.scene.nwo.scene_project = project.name
    bpy.context.scene.nwo_export.show_output = False
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    t = time.perf_counter()
    report = dict(source=str(SOURCE), status='running')
    try:
        r = bpy.ops.nwo.foundry_import(filepath=str(SOURCE), build_blender_materials=False,
            tag_bsp_render_only=False, tag_bsp_import_geometry=True, tag_import_design=True, tag_import_lights=False,
            tag_scenario_import_objects='objects' in ARGS, tag_scenario_import_decals=False, setup_as_asset=False)
        assert r == {'FINISHED'}, r
        obs = list(bpy.context.scene.objects)
        meshes = [o for o in obs if o.type == 'MESH']
        report.update(status='finished', objects=len(obs), meshes=len(meshes),
            polygons=sum(len(o.data.polygons) for o in meshes),
            mesh_types=dict(Counter(o.data.nwo.mesh_type for o in meshes)),
            per_object=sorted(([o.name, len(o.data.polygons), o.data.nwo.mesh_type, [m.name for m in o.data.materials if m]]
                               for o in meshes), key=lambda r: -r[1])[:80],
            collections=[dict(name=c.name, objects=len(c.all_objects)) for c in bpy.data.collections])
    except BaseException as e:
        report.update(status='failed', error=repr(e), trace=traceback.format_exc())
    report.update(seconds=time.perf_counter() - t)
    (OUT / 'import-report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    if report['status'] == 'finished':
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'awash-h2a-source.blend'))
    print('H2A_IMPORT', report['status'], flush=True)


def tick():
    try:
        run()
    except BaseException:
        traceback.print_exc()
    finally:
        sys.stdout.flush(); sys.stderr.flush()
        bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick, first_interval=1.0)
