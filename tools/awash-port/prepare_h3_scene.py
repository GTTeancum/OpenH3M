"""Inside Blender: Foundry's import of Halo 2 Anniversary's Awash (ca_forge_skybox03) -> one Halo 3 ASS through the
unchanged General-101 exporter. Same translation as tools/reflection-rebuild/prepare_h3_scene.py (Foundry transform back
to Max units/axes, instance policy symbols, per-face Foundry properties as H3 material flags); no geometry is rebuilt.
Awash's two H2A BSPs (bsp01: an empty sky box around the play space; vista: ocean, islands, foam, treeline, clouds) become
one Halo 3 BSP: the vista's sky shell is the structure, every vista piece an instance. Left out: BSP seams (H3 has none),
H2A's water-surface volume and soft ceiling (design data, later), the bsp01 sky box (inside the vista's) and its 12-face
lighting stub. Output: .local\\awash\\awash.ass"""
import collections, json, sys, traceback
from pathlib import Path
import bpy

OLD = Path(r'C:\X360\ISOs\H3M\.local\OpenH3M-source\work')
OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\awash')
KIT = Path(r'C:\Programming\GitHub\OpenH3M\.local\h2a\kit')
sys.path.insert(0, str(OLD / 'halo4-to-h3/python-packages-313'))
sys.path.insert(0, str(OLD / 'halo4-to-h3/upstream/Foundry-1.9.19'))
sys.path.insert(0, str(OLD / 'stock-h3-audit/upstream/Halo-Asset-Blender-Development-Toolset-81e86bf98aee4607a2159ff9a22a223a1a91c9d7'))
STRUCTURE = {'water_plane_renderonly': 'render', 'water_bottomplaneshape': 'collision_only'}
DROP = {'need_this_so_bsp_ilightsshape', 'structure_collision', 'water_plane_fx', 'soft_ceiling'}


def main():
    import addon_utils
    addon_utils.enable('io_scene_foundry', default_set=True, persistent=False)
    addon_utils.enable('io_scene_halo', default_set=True, persistent=False)
    bpy.ops.wm.open_mainfile(filepath=str(OUT / 'awash-h2a-source.blend'))
    from io_scene_foundry import utils
    scene = bpy.context.scene
    prefs = bpy.context.preferences.addons['io_scene_foundry'].preferences
    project = prefs.projects.add()
    project.name = project.project_name = scene.nwo.scene_project
    project.project_path = str(KIT); project.tags_directory = str(KIT / 'tags'); project.data_directory = str(KIT / 'data')
    project.corinth = True

    dropped = []
    for o in list(scene.objects):
        mt = getattr(getattr(o.data, 'nwo', None), 'mesh_type', '') if o.type == 'MESH' else ''
        # vista_clouds*: H2A's 12 horizon cloud cards fade their edges by vertex colour (srf_ca_color_warp_vertmask), which
        # no Halo 3 standard shader reads, so they showed as hard rectangles; left out (user 2026-12-03: "Remove the cloud cards")
        if o.type != 'MESH' or o.name in DROP or o.name.startswith('vista_clouds') or mt.endswith(('_seam', '_water_surface', '_boundary_surface')):
            dropped.append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    # the placed crate's own objects (a collection instance; its armature stops Foundry's transform) are not level geometry
    keep = set(scene.objects)
    for o in list(bpy.data.objects):
        if o not in keep: dropped.append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    originals = list(scene.objects)
    # all level pieces straight in the scene collection, visible in the view layer (Foundry's import collections can be excluded)
    for o in originals:
        for c in list(o.users_collection): c.objects.unlink(o)
        scene.collection.objects.link(o); o.hide_set(False); o.hide_viewport = False
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = originals[0]

    assert scene.nwo.scale == 'blender' and scene.nwo.forward_direction == 'y-', (scene.nwo.scale, scene.nwo.forward_direction)
    rotation = utils.rotation_diff_from_forward(scene.nwo.forward_direction, 'x')
    utils.transform_scene(bpy.context, 1 / 0.03048, rotation, scene.nwo.forward_direction, 'x', actions=[])
    scene.nwo.scale = 'max'; scene.nwo.forward_direction = 'x'

    lighting = {'single_probe': '>', 'per_vertex': '?', 'per_pixel': '!'}
    pathfinding = {'none': '-', 'static': '+', 'cutout': ''}
    kinds = collections.Counter()
    for obj in originals:
        kind = obj.data.nwo.mesh_type; kinds[kind] += 1
        if obj.name in STRUCTURE:
            # Halo 3 builds water only in the structure, and the lightmapper needs structure faces: the ocean surface and
            # (the ocean's material name also needs a leading apostrophe to become water: sandbar.py level(), 2026-12-22)
            # the floor under it are structure (the floor collision-only, as in H2A it is hidden under the water)
            obj.ass_jms.name_override = obj.name
            if STRUCTURE[obj.name] == 'render':   # the water surface casts no shadow on the floor just under it
                for i, m in enumerate(obj.data.materials):
                    c = m.copy(); c.name = m.name + '_no_shadow'; c.ass_jms.name_override = m.ass_jms.name_override or m.name
                    # render-only as in H2A (water_plane_renderonly): it had collision, unnoticed while the floor sat
                    # 0.1 under it; with the floor at the sea floor players walked on the water (2026-12-02)
                    c.ass_jms.is_bm = True; c.ass_jms.no_shadow = True; c.ass_jms.render_only = True; obj.data.materials[i] = c
            if STRUCTURE[obj.name] == 'collision_only':
                # Moved down to the sea floor (20 units, as awash_seafloor): H2A keeps it just under the water surface
                # inside a kill volume, so standing on the water kills there. User 2026-12-02: kill only when neck deep,
                # so forging in the water can be part of the fun; this floor now only stops dropped objects
                # (kill volumes: gameplay.py)
                obj.location.z -= 2000
                # (2026-12-02: a rendered, lightmapped floor here was tried for the dark Forge objects and made no
                # difference; their light comes from the sky's default lightprobe, sky_lights.py)
                for i, m in enumerate(obj.data.materials):
                    c = m.copy(); c.name = m.name + '_collision_only'; c.ass_jms.name_override = m.ass_jms.name_override or m.name
                    c.ass_jms.is_bm = True; c.ass_jms.collision_only = True; obj.data.materials[i] = c
        elif kind.endswith('_default'):
            prefix = '%' + pathfinding.get(obj.nwo.poop_pathfinding, '') + lighting.get(obj.nwo.poop_lighting, '')
            for field, symbol in (('poop_render_only', '*'), ('poop_does_not_block_aoe', '^'),
                                  ('poop_excluded_from_lightprobe', '<'), ('poop_decal_spacing', '|')):
                if getattr(obj.nwo, field, False):
                    prefix += symbol
            obj.ass_jms.name_override = prefix + obj.name.replace('|', '_')
        elif not kind.endswith('_structure'):
            raise RuntimeError(f'Unhandled mesh type: {obj.name}: {kind}')

    # Sea floor: Halo 3 water draws what lies under it (refraction); with only the invisible floor there, it showed a stale
    # frame (prototype v1). A render-only copy of the floor 20 units down gives the water its depth (material awash_seafloor).
    floor = bpy.data.objects['water_bottomplaneshape']
    sea = floor.copy(); sea.data = floor.data.copy(); scene.collection.objects.link(sea)
    sea.name = sea.ass_jms.name_override = 'awash_seafloor'
    sea.location.z -= 2000
    mat = bpy.data.materials.new('awash_seafloor'); mat.ass_jms.name_override = 'awash_seafloor'; mat.ass_jms.is_bm = True
    mat.ass_jms.render_only = True
    sea.data.materials.clear(); sea.data.materials.append(mat)
    for p in sea.data.polygons: p.material_index = 0
    sea.data.nwo.face_props.clear() if hasattr(sea.data.nwo.face_props, 'clear') else None

    face_variants = {}; handled = collections.Counter(); pending_faces = []
    for mesh in {o.data for o in scene.objects if o.type == 'MESH'}:
        configs = [dict() for _ in mesh.polygons]
        for prop in mesh.nwo.face_props:
            attr = mesh.attributes.get(prop.attribute_name)
            sel = [i for i, it in enumerate(attr.data) if it.value] if attr is not None and attr.domain == 'FACE' else range(len(mesh.polygons))
            s = {}
            if prop.type == 'face_mode':
                s[prop.face_mode] = True
            elif prop.type == 'face_sides' and prop.face_sides_type == 'two_sided':
                s['two_sided'] = prop.two_sided
            elif prop.type in ('no_shadow', 'slip_surface'):
                s[prop.type] = getattr(prop, prop.type)
            elif prop.type == 'transparent':
                s['transparent_1_sided'] = prop.transparent
            else:
                pending_faces.append(dict(mesh=mesh.name, property=prop.type)); continue
            for i in sel:
                configs[i].update(s)
            handled[prop.type] += len(sel)
        slots = list(mesh.materials)
        for poly, s in zip(mesh.polygons, configs):
            if not s: continue
            mat = slots[poly.material_index]
            if s.get('transparent_1_sided') and s.get('two_sided'):
                s['transparent_1_sided'] = False; s['transparent_2_sided'] = True
            key = (mat.name, tuple(sorted(s.items())))
            var = face_variants.get(key)
            if var is None:
                var = mat.copy(); var.name = mat.name + '_h3_flags'
                var.ass_jms.name_override = mat.ass_jms.name_override or mat.name; var.ass_jms.is_bm = True
                for k, v in s.items(): setattr(var.ass_jms, k, v)
                face_variants[key] = var
            slot = mesh.materials.find(var.name)
            if slot == -1: slot = len(mesh.materials); mesh.materials.append(var)
            poly.material_index = slot

    scene.ass.game_title = 'halo3'; scene.ass.ass_version = '7'; scene.ass.clean_normalize_weights = False
    scene.ass.edge_split = False; scene.ass.scale_enum = '0'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'awash-h3.blend'))
    from io_scene_halo.file_ass import export_ass
    from io_scene_halo.global_functions import global_functions
    ass = OUT / 'awash.ass'
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = None   # already in object mode; the exporter's mode switch needs a window context
    r = export_ass.write_file(bpy.context, str(ass), 7, 'halo3', False, True, True, True, True, True,
                              global_functions.EdgeSplit(False, False, 0.0, False), False, 1.0,
                              lambda level, msg: print(level, msg, flush=True))
    assert r == {'FINISHED'}, r
    report = dict(dropped=dropped, mesh_kinds=dict(kinds), face_assignments=dict(handled), material_variants=len(face_variants),
                  pending_faces=pending_faces, materials=sorted({m.ass_jms.name_override or m.name for o in scene.objects if o.type == 'MESH' for m in o.data.materials if m}),
                  ass=str(ass), ass_bytes=ass.stat().st_size)
    (OUT / 'prepare-report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print('PREPARED', ass.stat().st_size, flush=True)


try:
    main()
except BaseException:
    traceback.print_exc()
    sys.stdout.flush()
    sys.exit(1)
sys.stdout.flush()
sys.exit(0)
