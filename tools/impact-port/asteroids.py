"""Inside Blender: Impact's two large asteroids and its mining facility as fixed Halo 3 scenery for Impacted, placed in the
map where Halo 4 has them (user 2026-12-12: "Impacted will have its two stock asteroids in their stock place, no Forging" /
"The building on Impacted's asteroid will also be implemented, also not forgable. Build in whatever way works"). Until
2026-12-12 the asteroids were Forge objects (user 2026-12-11), which fell when placed. Works from the scene
asteroids_import.py saved (.local\\impact\\asteroids\\bonanza-bsp.blend: Foundry's render-only import of Impact's main BSP).
  pick     asteroids: every BSP instance whose faces are mostly Impact's rock materials (terrain01/02/03, rock02, nugget), by
           its world centre: asteroid_main around the origin (the asteroid the facility sits in), asteroid_second around
           (-40, 140, -30); four small rocks between them are left out. mining_facility: every other instance centred within
           FACILITY_RADIUS of the facility's axis (the tower in its pit, its deck, trims, girders and machines)
  render   each object's instances joined into one mesh, full detail (Halo 4's portal/invalid faces dropped); origin at the
           centre of its bounds, which is where the scenario places it (scenario.py)
  collision Halo 4's own collision shells for these instances are in the kit's packed resources, which Foundry does not
           read, so collision is the render mesh welded (0.05 units): asteroids cut to COLLISION_FACES by Blender's
           Decimate; the facility without its small fittings, sealed (SEALED), cut to FACILITY_COLLISION. It is written
           for the level (make_level.py adds it as collision-only level geometry; see LEVEL), not built into the objects
  physics  none: the objects are render only; the level geometry is what players stand on
Output: .local\\h3ek-source\\data\\levels\\test\\impact\\objects\\<name>\\{render,collision}\\<name>.jms and
.local\\impact\\objects\\<name>.json (the form make_pieces.py reads). Run through tools\\awash-port\\launch.py."""
from pathlib import Path
import json, math, os, sys, traceback
import bpy, bmesh
from mathutils import Matrix, Vector

REPO = Path(r'C:\Programming\GitHub\OpenH3M')
OLD = Path(r'C:\X360\ISOs\H3M\.local\OpenH3M-source\work')
SRC = REPO / '.local/impact/asteroids/bonanza-bsp.blend'
OBJ = REPO / '.local/impact/objects'
H3DATA = REPO / '.local/h3ek-source/data/levels/test/impact/objects'
ROCK = {'ca_bonanza_terrain01', 'ca_bonanza_terrain02', 'ca_bonanza_terrain03', 'ca_bonanza_rock02', 'ca_bonanza_nugget'}
COLLISION_FACES = 7000   # each asteroid; with the facility's 16,000 under the level's 32,767 collision surfaces (see LEVEL)
REGION_TRIS = 16000   # 2026-12-11: 28000 compiled, but the large asteroid (3 parts) did not draw on the PC port while the 2-part one (22,659 per part) did
# Foundry's scene is metres with Halo's -y forward: Blender (x, y) = 3.048 x (Halo y, -Halo x). To JMS units (100 per world
# unit), Halo axes: scale 100 / 3.048, then a quarter turn about z
TO_MAX = Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Scale(100 / 3.048, 4)


# Impact's mining facility (user 2026-12-12: "The building on Impacted's asteroid will also be implemented, also not
# forgable"): every BSP piece that is not mostly rock and whose centre lies within FACILITY_RADIUS of the pit's axis at
# (-2.2, -1.6), between FACILITY_Z (the tower in its pit, its deck and machines; measured 2026-12-12: pit about 16 units in radius, floor z -12 to -15, roof deck z -1.2). About 111,000 triangles in 239 pieces.
PIT = (-2.2, -1.6)          # world units
FACILITY_RADIUS, FACILITY_Z = 16.0, (-21.0, 8.0)
# collision of the facility: its render mesh without small fittings (lights, cables, foil) and Halo 4's portal and
# invalid faces, welded and flattened (coplanar faces merged), cut to FACILITY_COLLISION faces only if still above it
NO_COLLISION = {'ca_bonanza_lights', 'ca_bonanza_lights_blue', 'ca_bonanza_red_blinking_light', 'ca_bonanza_unsc_cables_01',
                'ca_bonanza_unsc_gold_foil', 'Portal', 'invalid'}
FACILITY_COLLISION = 16000
# LEVEL (2026-12-12): the three collision meshes go into Impacted's level (make_level.py, collision only), not into the
# objects. As object collision models with their own Havok shape, standing on any of the three and then being moved
# (the benchmark's next point) crashed the game in its memory pool (write into code, guest function 821143A0; asteroid_second
# with a plain build too). Stock Halo 3 never gives an object's collision model a shape above 287 surfaces (survey of
# every stock MP map: Armory/Cyberdyne's largest, MOPP 2.9 KB; these were 10,000-20,000, MOPP 136 KB); big static
# shapes are level geometry. So the objects carry only their render models, and the collision JMS is read by the level.
# Sealed collision (2026-12-12). The official tool builds a collision model's Havok shape (its "bsp physics" and MOPP, what a
# player stands on; projectiles use the BSP) only when the mesh has no open or ambiguous edges: asteroid_second (clean) got
# one, asteroid_main (400 open edges after decimation) and the facility (10,177 open, 5,980 ambiguous: thin panels, shared
# edges) did not, and a player dropped onto either fell through. Fixed scenery without a physics model has nothing else.
# Filling the holes left asteroid_main with 25 open edges and still no Havok shape, so it and the facility are rebuilt as one
# closed shell each: every face given thickness (solidify), voxel-remeshed, flattened, decimated to the face limit, holes
# filled (the facility then has the shape: 105 ambiguous edges from the tool's weld do not stop it, open edges do).
# SEALED[name] = (thickness, voxel size), JMS units (100 per world unit).
SEALED = {'mining_facility': (12.0, 8.0), 'asteroid_main': (40.0, 25.0)}
ONLY = set(filter(None, os.environ.get('ASTEROID_ONLY', '').split(',')))   # rebuild only these objects


def in_facility(c):   # c: a piece's centre in world units
    return math.hypot(c[0] - PIT[0], c[1] - PIT[1]) < FACILITY_RADIUS and FACILITY_Z[0] < c[2] < FACILITY_Z[1]


def region(c):   # c: centre in world units
    if -110 < c[0] < 110 and -110 < c[1] < 60 and -100 < c[2] < 60: return 'asteroid_main'
    if -120 < c[0] < 40 and 90 < c[1] < 210 and -100 < c[2] < 30: return 'asteroid_second'
    return None


def stem(m):
    return Path(m.nwo.shader_path).stem if m and m.nwo.shader_path else (m.name if m else 'invalid')


def run():
    sys.path.insert(0, str(OLD / 'halo4-to-h3/python-packages-313')); sys.path.insert(0, str(OLD / 'halo4-to-h3/upstream/Foundry-1.9.19'))
    sys.path.insert(0, str(OLD / 'stock-h3-audit/upstream/Halo-Asset-Blender-Development-Toolset-81e86bf98aee4607a2159ff9a22a223a1a91c9d7'))
    import addon_utils
    addon_utils.enable('io_scene_foundry', default_set=True, persistent=False)
    addon_utils.enable('io_scene_halo', default_set=True, persistent=False)
    from io_scene_halo.file_jms import export_jms
    from io_scene_halo.global_functions import global_functions
    scene = bpy.context.scene
    for o in list(scene.objects): bpy.data.objects.remove(o, do_unlink=True)
    with bpy.data.libraries.load(str(SRC)) as (src, dst):
        dst.objects = list(src.objects)
    # linked into the scene so each object's world placement (its parent chain: Foundry's instance transforms) is evaluated
    for o in dst.objects:
        if o is not None: scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    picked = {'asteroid_main': [], 'asteroid_second': [], 'mining_facility': []}
    for o in dst.objects:
        if o is None or o.type != 'MESH' or not o.data.polygons: continue
        faces = {}
        for p in o.data.polygons:
            s = stem(o.data.materials[p.material_index]) if o.data.materials else 'invalid'
            faces[s] = faces.get(s, 0) + 1
        rock = sum(v for k, v in faces.items() if k in ROCK) > 0.5 * len(o.data.polygons)
        w = TO_MAX @ o.matrix_world
        pts = [w @ v.co for v in o.data.vertices]
        c = [(min(p[i] for p in pts) + max(p[i] for p in pts)) / 200 for i in range(3)]
        r = region(c) if rock else 'mining_facility' if in_facility(c) else None
        if r: print('PIECE', r, o.name, [round(x, 1) for x in c], flush=True); picked[r].append((o, w))
    report = {}
    for name, items in picked.items():
        if ONLY and name not in ONLY: continue
        if not items: print('NO PIECES', name, flush=True); continue
        for o in list(scene.objects):
            for c in list(o.users_collection): c.objects.unlink(o)
        parts = []
        for o, w in items:
            n = o.copy(); n.parent = None; n.data = o.data.copy(); n.data.transform(w); n.matrix_world = Matrix.Identity(4)
            # a mirrored instance (negative-determinant placement, 2026-12-11) keeps its face order through transform(), so
            # its faces would point inward and Halo would cull them from outside: reverse them
            if w.to_3x3().determinant() < 0:
                bm = bmesh.new(); bm.from_mesh(n.data); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(n.data); bm.free()
            print('PIECEDET', name, o.name, round(w.to_3x3().determinant(), 1), flush=True)
            scene.collection.objects.link(n); parts.append(n)
        with bpy.context.temp_override(active_object=parts[0], object=parts[0], selected_objects=parts, selected_editable_objects=parts):
            bpy.ops.object.join()
        ren = parts[0]; ren.name = name
        # Halo 4's portal and invalid faces are not drawn
        bm = bmesh.new(); bm.from_mesh(ren.data)
        drop = [f for f in bm.faces if stem(ren.data.materials[f.material_index]) in ('Portal', 'invalid')]
        if drop: bmesh.ops.delete(bm, geom=drop, context='FACES')
        bm.to_mesh(ren.data); bm.free()
        pts = [v.co for v in ren.data.vertices]
        ctr = [(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)]
        ren.data.transform(Matrix.Translation([-x for x in ctr]))
        for m in ren.data.materials:
            if m: m.ass_jms.name_override = stem(m)
        mats = sorted({stem(m) for m in ren.data.materials if m})
        # test only (ASTEROID_RENDER_TEST=<triangles>, 2026-12-11): render decimated to that count, to see whether the
        # full-detail asteroids fail to draw because of their geometry size
        cap = int(os.environ.get('ASTEROID_RENDER_TEST', '0'))
        t0 = sum(len(p.vertices) - 2 for p in ren.data.polygons)
        if cap and t0 > cap:
            m = ren.modifiers.new('decimate', 'DECIMATE'); m.ratio = cap / t0; m.use_collapse_triangulate = True
            with bpy.context.temp_override(object=ren, active_object=ren, selected_objects=[ren], selected_editable_objects=[ren]):
                bpy.ops.object.modifier_apply(modifier=m.name)
        tris = sum(len(p.vertices) - 2 for p in ren.data.polygons)
        # Halo 3 holds at most 65,535 strip indices and 32,767 vertices in one render section (region): above REGION_TRIS the
        # mesh is split into regions of equal triangle count along its longest axis (each region one more draw)
        k = max(1, math.ceil(tris / REGION_TRIS))
        if k > 1:
            ax = max(range(3), key=lambda i: max(p[i] for p in pts) - min(p[i] for p in pts))
            order = sorted(ren.data.polygons, key=lambda p: p.center[ax])
            att = ren.data.attributes.new(name='Region Assignment', type='INT', domain='FACE')
            per, run_ = tris / k, 0
            for p in order:
                att.data[p.index].value = min(k, int(run_ // per) + 1); run_ += len(p.vertices) - 2
            for i in range(k): ren.data.region_list.add().name = f'part{i + 1}'
            ren.data.active_region = 0
        # collision: welded copy, decimated
        col = ren.copy(); col.data = ren.data.copy(); scene.collection.objects.link(col); col.name = '@' + name
        if col.data.attributes.get('Region Assignment'): col.data.attributes.remove(col.data.attributes['Region Assignment'])
        col.data.region_list.clear(); col.data.active_region = -1   # collision stays one region
        bm = bmesh.new(); bm.from_mesh(col.data)
        if name == 'mining_facility':
            drop = [f for f in bm.faces if stem(col.data.materials[f.material_index]) in NO_COLLISION]
            if drop: bmesh.ops.delete(bm, geom=drop, context='FACES')
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5.0)
        bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(col.data); bm.free()
        def apply(mod):
            with bpy.context.temp_override(object=col, active_object=col, selected_objects=[col], selected_editable_objects=[col]):
                bpy.ops.object.modifier_apply(modifier=mod.name)
        if name in SEALED:
            m = col.modifiers.new('solid', 'SOLIDIFY'); m.thickness = SEALED[name][0]; m.offset = 0.0; m.use_rim = True; apply(m)
            m = col.modifiers.new('remesh', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = SEALED[name][1]; m.adaptivity = 0.0; apply(m)
            print('VOXEL', name, len(col.data.polygons), flush=True)
            bm = bmesh.new(); bm.from_mesh(col.data)
            bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1.0), verts=list(bm.verts), edges=list(bm.edges))
            bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(col.data); bm.free()
        cf = len(col.data.polygons)
        limit = FACILITY_COLLISION if name == 'mining_facility' else COLLISION_FACES
        if cf > limit:
            m = col.modifiers.new('decimate', 'DECIMATE'); m.ratio = limit / cf; m.use_collapse_triangulate = True
            with bpy.context.temp_override(object=col, active_object=col, selected_objects=[col], selected_editable_objects=[col]):
                bpy.ops.object.modifier_apply(modifier=m.name)
        # seal: degenerate faces removed, every hole filled; open and ambiguous edges counted (the tool's two errors)
        bm = bmesh.new(); bm.from_mesh(col.data)
        bmesh.ops.dissolve_degenerate(bm, dist=0.5, edges=bm.edges)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        open_ = sum(1 for e in bm.edges if len(e.link_faces) < 2); amb = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        bm.to_mesh(col.data); bm.free()
        print('SEAL', name, 'faces', len(col.data.polygons), 'open', open_, 'ambiguous', amb, flush=True)
        cf_after = len(col.data.polygons)
        # collision and physics belong to a region the render model has (2026-12-11: in 'default' the tool kept them out of
        # the model, "collision model region 'default' has no corresponding model region (will not be collideable)")
        def first_region(me):
            if k == 1: return
            me.region_list.clear(); me.region_list.add().name = 'part1'; me.active_region = 0
            a = me.attributes.new(name='Region Assignment', type='INT', domain='FACE')
            for i in range(len(me.polygons)): a.data[i].value = 1
        first_region(col.data)
        # no physics model: fixed scenery placed in the map (user 2026-12-12: "Impacted will have its two stock asteroids in their
        # stock place, no Forging"); collision alone makes it solid, and nothing can move it
        # one node ('b_asteroid'; the tool refuses a node named 'frame': "no whitespace character after prefix frame"),
        # every mesh rigidly bound to it. The bone points along +Y so its rest orientation is identity: until 2026-12-12 it
        # pointed along +Z, which gave the node a 90-degree turn about X; the render model drew upright but the collision
        # stood turned on its side in the game (a player dropped onto the facility fell through to the kill volume).
        arm = bpy.data.objects.new('Armature', bpy.data.armatures.new('Armature')); scene.collection.objects.link(arm)
        bpy.context.view_layer.objects.active = arm
        with bpy.context.temp_override(active_object=arm, object=arm):
            bpy.ops.object.mode_set(mode='EDIT')
            b = arm.data.edit_bones.new('b_asteroid'); b.head = (0, 0, 0); b.tail = (0, 10, 0)
            bpy.ops.object.mode_set(mode='OBJECT')
        for o in list(scene.objects):
            if o.type != 'MESH': continue
            o.parent = arm; o.parent_type = 'OBJECT'
            vg = o.vertex_groups.new(name='b_asteroid'); vg.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
            mod = o.modifiers.new('arm', 'ARMATURE'); mod.object = arm
        bpy.context.view_layer.update()
        common = dict(game_title='halo3', jms_version=8213, permutation_ce='default', level_of_detail_ce='superhigh',
                      generate_checksum=True, file_checksum=0, folder_structure=False, write_textures=False, hidden_geo=True,
                      nonrender_geo=True, apply_modifiers=False, triangulate_faces=True, loop_normals=True,
                      clean_normalize_weights=False, edge_split=global_functions.EdgeSplit(False, False, 0.0, False),
                      fix_rotations=False, use_maya_sorting=False, folder_type=False, scale_value=1.0, merge_instances=False,
                      report=lambda level, msg: print(level, msg, flush=True))
        for sub, flags in (('render', (True, False, False)), ('collision', (False, True, False))):
            path = H3DATA / name / sub / (name + '.jms'); path.parent.mkdir(parents=True, exist_ok=True)
            st = export_jms.write_file(context=bpy.context, filepath=str(path), export_render=flags[0], export_collision=flags[1],
                                       export_physics=flags[2], **common)
            assert st == {'FINISHED'}, (sub, st)
        vs = [v.co for v in ren.data.vertices]
        lo = [min(v[i] for v in vs) for i in range(3)]; hi = [max(v[i] for v in vs) for i in range(3)]
        info = dict(source='levels\\multi\\ca_forge_bonanza\\ca_forge_bonanza.scenario_structure_bsp', instances=len(items),
                    materials=mats, centre_world_units=[round(x / 100, 3) for x in ctr],
                    size_world_units=[round((hi[i] - lo[i]) / 100, 1) for i in range(3)],
                    regions=k, polygons={'render_after_decimate': tris, '_connected_geometry_mesh_type_collision': cf_after,
                              'collision_before_decimate': cf},
                    written=['render'], collision_for_level=True)
        (OBJ / (name + '.json')).write_text(json.dumps(info, indent=1))
        report[name] = info
        print('ASTEROID', name, json.dumps(info), flush=True)
    return report


def tick():
    code = 0
    try:
        win = bpy.context.window_manager.windows[0]
        area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), win.screen.areas[0])
        region_ = next((r for r in area.regions if r.type == 'WINDOW'), area.regions[0])
        with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region_):
            run()
    except BaseException:
        traceback.print_exc(); code = 1
    print('ASTEROIDS_EXIT', code, flush=True)
    sys.stdout.flush(); sys.stderr.flush(); bpy.ops.wm.quit_blender()


bpy.app.timers.register(tick, first_interval=1.0)
