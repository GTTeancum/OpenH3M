"""Inside Blender: unchanged Foundry 1.9.19 imports one H2A object model (render, collision, physics, markers) from the
H2A MP Editing Kit, then the unchanged General-101 exporter writes Halo 3 source JMS files (as
tools\\reflection-rebuild\\export_elevator.py): render, collision ('@') and physics ('$'), markers ('#'). Foundry transform back
to Max units. Each material is named by its H2A material's file name. Run through launch.py:
  export_object.py -- <H2A .model tag path, relative to tags> <H3EK data folder, relative to data> <name>
Output: .local\\h3ek-source\\data\\<folder>\\{render,collision,physics}\\<name>.jms and .local\\awash\\objects\\<name>.json"""
from pathlib import Path
import json, os, sys, traceback
import bpy

OLD = Path(r'C:\X360\ISOs\H3M\.local\OpenH3M-source\work')
# source kit: the H2A MP kit by default; AWASH_KIT selects another Corinth-era kit copy (Halo 4 Forge Island pieces,
# .localorge-compare\H4EK, 2026-12-02)
KIT = Path(os.environ.get('AWASH_KIT', r'C:\Programming\GitHub\OpenH3M\.local\h2a\kit'))
# AWASH_WORK: work folder of another level built through this route (Impact, 2026-12-04: .local\\impact)
OUT = Path(os.environ.get('AWASH_WORK', r'C:\Programming\GitHub\OpenH3M\.local\awash')) / 'objects'; OUT.mkdir(parents=True, exist_ok=True)
H3DATA = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\data')
ARGS = sys.argv[sys.argv.index('--') + 1:]
# one piece (<model> <folder> <name> [max render triangles]) or a list file: --list <file>, one 'model;folder;name;max' per line
JOBS = ([l.split(';') for l in Path(ARGS[1]).read_text().splitlines() if l.strip()] if ARGS[0] == '--list' else [ARGS])
sys.path.insert(0, str(OLD / 'halo4-to-h3/python-packages-313')); sys.path.insert(0, str(OLD / 'halo4-to-h3/upstream/Foundry-1.9.19'))
sys.path.insert(0, str(OLD / 'stock-h3-audit/upstream/Halo-Asset-Blender-Development-Toolset-81e86bf98aee4607a2159ff9a22a223a1a91c9d7'))
import addon_utils
addon_utils.enable('io_scene_foundry', default_set=True, persistent=False)
addon_utils.enable('io_scene_halo', default_set=True, persistent=False)


COLLISION_MAX = int(os.environ.get('AWASH_COLLISION_MAX', 500))   # user 2026-12-01: optimise (was 1,500)
PHYSICS_SIMPLE = int(os.environ.get('AWASH_PHYSICS_SIMPLE', 400))  # physics sets above this many faces are replaced by a few convex blocks
# (Halo 4 building pieces run with both raised: cutting a building's collision reshapes walkable surfaces, and convex blocks
# fill hollow rooms for vehicles)


def main(SRC, FOLDER, NAME, MAX=0):
    MAX = int(MAX or 0)
    from io_scene_foundry import utils
    from io_scene_halo.file_jms import export_jms
    from io_scene_halo.global_functions import global_functions
    scene = bpy.context.scene
    project = bpy.context.preferences.addons['io_scene_foundry'].preferences.projects.add()
    project.name = project.project_name = 'H2AMP' if KIT.name == 'kit' else KIT.name
    project.project_path = str(KIT); project.tags_directory = str(KIT / 'tags'); project.data_directory = str(KIT / 'data'); project.corinth = True
    scene.nwo.scene_project = project.name
    for o in list(scene.objects): bpy.data.objects.remove(o, do_unlink=True)
    r = bpy.ops.nwo.foundry_import(filepath=str(KIT / 'tags' / SRC), build_blender_materials=False, setup_as_asset=False, tag_collision=True, tag_physics=True, tag_markers=True)
    assert r == {'FINISHED'}, r
    arm = next((o for o in scene.objects if o.type == 'ARMATURE'), None)
    if arm: bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    assert scene.nwo.scale == 'blender' and scene.nwo.forward_direction == 'y-', (scene.nwo.scale, scene.nwo.forward_direction)
    utils.transform_scene(bpy.context, 1 / .03048, utils.rotation_diff_from_forward('y-', 'x'), 'y-', 'x', actions=[])
    scene.nwo.scale = 'max'; scene.nwo.forward_direction = 'x'
    names, counts = {}, {}
    for o in scene.objects:
        if o.type == 'EMPTY': o.name = '#' + o.name.lstrip('#'); continue
        if o.type != 'MESH': continue
        kind = o.data.nwo.mesh_type
        if kind.endswith('_collision'): o.name = '@' + o.name.lstrip('@')
        elif kind.endswith('_physics'): o.name = '$' + o.name.lstrip('$')
        counts.setdefault(kind, 0); counts[kind] += len(o.data.polygons)
        for m in o.data.materials:
            if m is None: continue
            stem = Path(m.nwo.shader_path).stem if m.nwo.shader_path else NAME + '_unshaded'
            m.ass_jms.name_override = stem; names[m.name] = stem
    # physics simplification (user 2026-12-01: optimise): an H2A physics set above PHYSICS_SIMPLE faces (hundreds of small
    # shapes) is replaced by a grid of convex blocks, each the convex hull of the collision points in one cell of the piece's
    # plan (3 x 3 cells for pieces wider than 8 units, else 2 x 2)
    import bmesh
    phys = [o for o in scene.objects if o.type == 'MESH' and o.data.nwo.mesh_type.endswith('_physics')]
    collm = [o for o in scene.objects if o.type == 'MESH' and o.data.nwo.mesh_type.endswith('_collision')]
    if phys and collm and sum(len(o.data.polygons) for o in phys) > PHYSICS_SIMPLE:
        tpl = phys[0]
        pts = [o.matrix_world @ v.co for o in collm for v in o.data.vertices]
        lo = [min(c[i] for c in pts) for i in range(3)]; hi = [max(c[i] for c in pts) for i in range(3)]
        N = 3 if max(hi[0] - lo[0], hi[1] - lo[1]) > 800 else 2
        inv = tpl.matrix_world.inverted(); blocks = 0
        for ix in range(N):
            for iy in range(N):
                x0 = lo[0] + (hi[0] - lo[0]) * ix / N; x1 = lo[0] + (hi[0] - lo[0]) * (ix + 1) / N
                y0 = lo[1] + (hi[1] - lo[1]) * iy / N; y1 = lo[1] + (hi[1] - lo[1]) * (iy + 1) / N
                cell = [c for c in pts if x0 - 1 <= c[0] <= x1 + 1 and y0 - 1 <= c[1] <= y1 + 1]
                if len(cell) < 4: continue
                bm = bmesh.new()
                for c in cell: bm.verts.new(inv @ c)
                bmesh.ops.convex_hull(bm, input=list(bm.verts), use_existing_faces=False)
                loose = [v for v in bm.verts if not v.link_faces]
                if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
                if len(bm.faces) < 4: bm.free(); continue
                ob = tpl.copy(); ob.data = tpl.data.copy(); bm.to_mesh(ob.data); bm.free()
                for c in tpl.users_collection: c.objects.link(ob)
                ob.name = f'$block_{ix}_{iy}'; blocks += 1
        for o in phys: bpy.data.objects.remove(o, do_unlink=True)
        counts['physics_blocks'] = blocks
    # physics: each convex piece rebuilt as the convex hull of its own points (Halo 3's tool refuses H2A pieces that are
    # not exactly convex after conversion: "couldn't add N planes for polyhedron"); a convex piece is unchanged
    for o in scene.objects:
        if o.type == 'MESH' and o.data.nwo.mesh_type.endswith('_physics'):
            src = bmesh.new(); src.from_mesh(o.data); src.verts.ensure_lookup_table()
            seen, islands = set(), []
            for v in src.verts:              # one hull per connected piece (an object may hold several)
                if v.index in seen: continue
                stack, isl = [v], []
                while stack:
                    x = stack.pop()
                    if x.index in seen: continue
                    seen.add(x.index); isl.append(x.co.copy())
                    stack.extend(e.other_vert(x) for e in x.link_edges)
                islands.append(isl)
            src.free()
            out = bmesh.new()
            for isl in islands:
                tmp = bmesh.new()
                for c in isl: tmp.verts.new(c)
                if len(isl) >= 4: bmesh.ops.convex_hull(tmp, input=list(tmp.verts), use_existing_faces=False)
                loose = [v for v in tmp.verts if not v.link_faces]
                if loose: bmesh.ops.delete(tmp, geom=loose, context='VERTS')
                bmesh.ops.dissolve_limit(tmp, angle_limit=0.0175, verts=list(tmp.verts), edges=list(tmp.edges))
                me = bpy.data.meshes.new('hull'); tmp.to_mesh(me); tmp.free(); out.from_mesh(me); bpy.data.meshes.remove(me)
            out.to_mesh(o.data); out.free()
    # near-flat physics plates (Halo 3's tool cannot build a polyhedron thinner than this) are thickened to 0.08 units along
    # their thin axis (points copied downward, convex hull rebuilt); nothing is dropped
    thick = []
    for o in list(scene.objects):
        if o.type == 'MESH' and o.data.nwo.mesh_type.endswith('_physics') and o.data.vertices:
            co = [v.co.copy() for v in o.data.vertices]
            ext = [max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)]
            ax = ext.index(min(ext))
            if ext[ax] >= 8: continue
            add = 8 - ext[ax]; lo = min(c[ax] for c in co)
            bm = bmesh.new()
            for c in co:
                bm.verts.new(c); d = c.copy(); d[ax] = lo - add; bm.verts.new(d)
            bmesh.ops.convex_hull(bm, input=list(bm.verts), use_existing_faces=False)
            loose = [v for v in bm.verts if not v.link_faces]
            if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
            bm.to_mesh(o.data); bm.free(); thick.append(o.name)
    counts['physics_thickened'] = len(thick)
    # fewer planes: Halo 3's physics model holds a limited number of polyhedron planes in total (the cliffs and flats ran
    # out); faces within 8 degrees of each other are merged on every physics piece, and the total is reported
    planes = 0
    for o in scene.objects:
        if o.type == 'MESH' and o.data.nwo.mesh_type.endswith('_physics'):
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.dissolve_limit(bm, angle_limit=0.14, verts=list(bm.verts), edges=list(bm.edges))
            bm.to_mesh(o.data); bm.free(); planes += len(o.data.polygons)
    counts['physics_planes'] = planes
    # render triangles above MAX: Blender's Decimate (collapse) on the render meshes, applied by the exporter
    render = [o for o in scene.objects if o.type == 'MESH' and o.data.nwo.mesh_type.endswith('_default')]
    tris = sum(len(o.data.polygons) for o in render)
    if MAX and tris > MAX:
        # keep an untouched copy of each render mesh: after decimating, H2A's own shading normals are copied back from it
        # (Data Transfer, custom normals, nearest-face interpolated); without this the thinned pieces shade flat (v8)
        originals = {}
        for o in render:
            c = o.copy(); c.data = o.data.copy(); scene.collection.objects.link(c); c.hide_render = True
            c.data.nwo.mesh_type = '_connected_geometry_mesh_type_default'; originals[o.name] = c
        # weld the vertices H2A splits along texture seams first (Blender keeps UVs per face corner, so seams stay), or
        # the decimation shrinks each seam-bounded patch away from its neighbours and opens cracks (seen in v7)
        for o in render:
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.05); bm.to_mesh(o.data); bm.free()
        tris = sum(len(o.data.polygons) for o in render)
        for o in render:
            m = o.modifiers.new('decimate', 'DECIMATE'); m.ratio = MAX / tris; m.use_collapse_triangulate = True
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
                bpy.ops.object.modifier_apply(modifier=m.name)
            dt = o.modifiers.new('normals', 'DATA_TRANSFER'); dt.object = originals[o.name]
            dt.use_loop_data = True; dt.data_types_loops = {'CUSTOM_NORMAL'}; dt.loop_mapping = 'POLYINTERP_NEAREST'
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
                bpy.ops.object.modifier_apply(modifier=dt.name)
        for c in originals.values(): bpy.data.objects.remove(c, do_unlink=True)
    counts['render_after_decimate'] = min(tris, MAX) if MAX else tris
    # collision above COLLISION_MAX faces: same Decimate on the collision meshes (360 maps keep collision in tag data, which
    # the 37 pieces at H2A's detail overran: cliffs 18,000 faces = 3 MB each)
    coll = [o for o in scene.objects if o.type == 'MESH' and o.data.nwo.mesh_type.endswith('_collision')]
    cf = sum(len(o.data.polygons) for o in coll)
    if cf > COLLISION_MAX:
        for o in coll:
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.05); bm.to_mesh(o.data); bm.free()
        for o in coll:
            m = o.modifiers.new('decimate', 'DECIMATE'); m.ratio = COLLISION_MAX / cf; m.use_collapse_triangulate = True
    counts['collision_after_decimate'] = min(cf, COLLISION_MAX)
    if arm: bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.context.view_layer.update()
    common = dict(game_title='halo3', jms_version=8213, permutation_ce='default', level_of_detail_ce='superhigh',
                  generate_checksum=True, file_checksum=0, folder_structure=False, write_textures=False, hidden_geo=True,
                  nonrender_geo=True, apply_modifiers=True, triangulate_faces=True, loop_normals=True,
                  clean_normalize_weights=False, edge_split=global_functions.EdgeSplit(False, False, 0.0, False),
                  fix_rotations=False, use_maya_sorting=False, folder_type=False, scale_value=1.0, merge_instances=False,
                  report=lambda level, msg: print(level, msg, flush=True))
    written = []
    for sub, flags in (('render', (True, False, False)), ('collision', (False, True, False)), ('physics', (False, False, True))):
        if sub != 'render' and not any(k.endswith('_' + sub) for k in counts): continue
        path = H3DATA / FOLDER / sub / (NAME + '.jms'); path.parent.mkdir(parents=True, exist_ok=True)
        st = export_jms.write_file(context=bpy.context, filepath=str(path), export_render=flags[0], export_collision=flags[1],
                                   export_physics=flags[2], **common)
        assert st == {'FINISHED'}, (sub, st); written.append(sub)
    info = dict(source=SRC, materials=sorted(set(names.values())), polygons=counts, written=written,
                bounds=[list(map(lambda v: round(v / 100, 2), o.dimensions)) for o in scene.objects if o.type == 'MESH'][:6])
    (OUT / (NAME + '.json')).write_text(json.dumps(info, indent=1))
    print('OBJECT_EXPORTED', json.dumps(info), flush=True)


def tick():
    code = 0
    try:
        for n, job in enumerate(JOBS):
            try:
                if n: bpy.ops.wm.read_homefile(use_empty=True)   # fresh scene between pieces
                win = bpy.context.window_manager.windows[0]
                area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), win.screen.areas[0])
                region = next((r for r in area.regions if r.type == 'WINDOW'), area.regions[0])
                with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
                    main(*job)
            except BaseException:
                traceback.print_exc(); code = 1; print('OBJECT_FAILED', job, flush=True)
    except BaseException:
        traceback.print_exc(); code = 1
    sys.stdout.flush(); sys.stderr.flush()
    print('EXPORT_EXIT', code, flush=True)
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick, first_interval=1.0)
