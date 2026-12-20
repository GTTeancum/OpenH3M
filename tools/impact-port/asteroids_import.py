"""Inside Blender: unchanged Foundry 1.9.19 imports Impact's main level BSP (levels\\multi\\ca_forge_bonanza\\
ca_forge_bonanza.scenario_structure_bsp, render geometry only) from the minimal H4EK copy, saves the scene and writes an
inventory of every mesh (name, faces, materials, world bounds). Thin driver; asteroids.py works from the saved scene.
Run through tools\\awash-port\\launch.py (AWASH_KIT=.local\\forge-compare\\H4EK)."""
from pathlib import Path
import json, os, sys, time, traceback
import bpy

REPO = Path(r'C:\Programming\GitHub\OpenH3M')
OLD = Path(r'C:\X360\ISOs\H3M\.local\OpenH3M-source\work\halo4-to-h3')
KIT = REPO / '.local/forge-compare/H4EK'
SOURCE = KIT / 'tags/levels/multi/ca_forge_bonanza/ca_forge_bonanza.scenario_structure_bsp'
OUT = REPO / '.local/impact/asteroids'; OUT.mkdir(parents=True, exist_ok=True)


def run():
    import addon_utils
    sys.path.insert(0, str(OLD / 'python-packages-313')); sys.path.insert(0, str(OLD / 'upstream/Foundry-1.9.19'))
    addon_utils.enable('io_scene_foundry', default_set=True, persistent=False)
    project = bpy.context.preferences.addons['io_scene_foundry'].preferences.projects.add()
    project.name = project.project_name = 'H4EK'
    project.project_path = str(KIT); project.tags_directory = str(KIT / 'tags'); project.data_directory = str(KIT / 'data')
    project.corinth = True
    bpy.context.scene.nwo.scene_project = project.name
    for o in list(bpy.context.scene.objects): bpy.data.objects.remove(o, do_unlink=True)
    t = time.perf_counter(); report = dict(source=str(SOURCE))
    try:
        r = bpy.ops.nwo.foundry_import(filepath=str(SOURCE), build_blender_materials=False, setup_as_asset=False,
                                       tag_bsp_render_only=(os.environ.get("BSP_RENDER_ONLY", "1") == "1"), tag_bsp_import_geometry=True, tag_import_design=False,
                                       tag_import_lights=False)
        assert r == {'FINISHED'}, r
        sc = bpy.context.scene
        report.update(status='finished', scale=sc.nwo.scale, forward=sc.nwo.forward_direction, meshes=[])
        for o in sc.objects:
            if o.type != 'MESH': continue
            ws = [o.matrix_world @ v.co for v in o.data.vertices]
            lo = [min(c[i] for c in ws) for i in range(3)] if ws else [0] * 3
            hi = [max(c[i] for c in ws) for i in range(3)] if ws else [0] * 3
            mats = {}
            for p in o.data.polygons:
                m = o.data.materials[p.material_index] if o.data.materials else None
                k = Path(m.nwo.shader_path).stem if m and m.nwo.shader_path else (m.name if m else '-')
                mats[k] = mats.get(k, 0) + 1
            report['meshes'].append(dict(name=o.name, data=o.data.name, type=o.data.nwo.mesh_type, faces=len(o.data.polygons),
                                         mats=mats, lo=lo, hi=hi))
    except BaseException as e:
        report.update(status='failed', error=repr(e), trace=traceback.format_exc())
    report['seconds'] = time.perf_counter() - t
    if os.environ.get('BSP_RENDER_ONLY', '1') != '1': report['render_only'] = False
    (OUT / ('import-report.json' if os.environ.get('BSP_RENDER_ONLY', '1') == '1' else 'import-report-full.json')).write_text(json.dumps(report, indent=1), encoding='utf-8')
    if report['status'] == 'finished': bpy.ops.wm.save_as_mainfile(filepath=str(OUT / ('bonanza-bsp.blend' if os.environ.get('BSP_RENDER_ONLY', '1') == '1' else 'bonanza-bsp-full.blend')))
    print('BSP_IMPORT', report['status'], flush=True)


def tick():
    try:
        run()
    except BaseException:
        traceback.print_exc()
    finally:
        sys.stdout.flush(); sys.stderr.flush(); bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick, first_interval=1.0)
