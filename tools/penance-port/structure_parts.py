"""Inside Blender (launch.py): read-only survey of Penance's structure in the prepared H3 scene. Splits the structure
mesh into connected pieces (shared vertices) and reports, per piece, its faces, collision faces (faces whose material is
not render-only) and bounds, so the shell (the sealed outer surface) can be told from detail that Halo 3 authoring would
place as instanced geometry. Writes structure-parts.json. Usage: launch.py structure_parts.py -- <blend>"""
import json, sys, traceback
from pathlib import Path
import bpy

OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\penance')


def main():
    import addon_utils
    old = Path(r'C:\X360\ISOs\H3M\.local\OpenH3M-source\work')
    sys.path.insert(0, str(old / 'halo4-to-h3/python-packages-313')); sys.path.insert(0, str(old / 'halo4-to-h3/upstream/Foundry-1.9.19'))
    sys.path.insert(0, str(old / 'stock-h3-audit/upstream/Halo-Asset-Blender-Development-Toolset-81e86bf98aee4607a2159ff9a22a223a1a91c9d7'))
    addon_utils.enable('io_scene_foundry', default_set=True, persistent=False); addon_utils.enable('io_scene_halo', default_set=True, persistent=False)
    bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index('--') + 1])
    rows = []
    for st in [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.nwo.mesh_type.endswith('_structure')]:
        me = st.data
        parent = list(range(len(me.vertices)))
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]; a = parent[a]
            return a
        for p in me.polygons:
            vs = list(p.vertices)
            for v in vs[1:]:
                ra, rb = find(vs[0]), find(v)
                if ra != rb: parent[rb] = ra
        comps = {}
        for p in me.polygons:
            m = me.materials[p.material_index] if p.material_index < len(me.materials) else None
            j = getattr(m, 'ass_jms', None) if m else None
            coll = not (j and getattr(j, 'render_only', False))
            r = find(p.vertices[0]); c = comps.setdefault(r, dict(faces=0, coll=0, lo=[1e30] * 3, hi=[-1e30] * 3, mats={}))
            c['faces'] += 1; c['coll'] += coll
            name = (j.name_override if j and j.name_override else (m.name if m else '-')).split('_h3_flags')[0]
            c['mats'][name] = c['mats'].get(name, 0) + 1
            for v in p.vertices:
                co = me.vertices[v].co
                for k in range(3):
                    c['lo'][k] = min(c['lo'][k], co[k]); c['hi'][k] = max(c['hi'][k], co[k])
        tot = {}
        for c in comps.values():
            for k, v in c['mats'].items(): tot[k] = tot.get(k, 0) + v
        for c in comps.values(): c['mats'] = sorted(c['mats'].items(), key=lambda kv: -kv[1])[:4]
        cs = sorted(comps.values(), key=lambda c: -c['coll'])
        print('MATS', sorted(tot.items(), key=lambda kv: -kv[1]), flush=True)
        rows.append(dict(object=st.name, faces=len(me.polygons), collision_faces=sum(c['coll'] for c in cs), pieces=len(cs),
                         largest=cs[:15], small_pieces_collision=[sum(c['coll'] for c in cs[k:]) for k in (1, 2, 5, 10, 20, 50)]))
    (OUT / 'structure-parts.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    for r in rows:
        print('STRUCT', r['object'], r['faces'], r['collision_faces'], r['pieces'], [c['coll'] for c in r['largest']], r['small_pieces_collision'], flush=True)


try:
    main()
except BaseException:
    traceback.print_exc(); sys.exit(1)
sys.exit(0)
