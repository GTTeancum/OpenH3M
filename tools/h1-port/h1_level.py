"""One Halo 1 level (Halo CE Editing Kit scenario_structure_bsp tag) -> Halo 3 kit source plus its own baked lighting.

Writes, for a level moved by `offset` world units:
  <out>/<name>.ass         Halo 3 ASS v7 for `tool structure`: Halo 1's render triangles as render-only materials (named
                           after the Halo 1 shader, + permutation) and Halo 1's own collision polygons as collision-only
                           materials (coll_<shader>; ladder and two-sided flags kept). So what is drawn and what is solid
                           are both exactly Halo 1's, including the collision Halo 1 had without visible surfaces.
  <out>/<name>_light.npz   Halo 1 lighting as world triangles for h2_lightmap_port.py (same layout as
                           h2_lightmap_extract.py: pos, nrm, uv, page, col, pages_N), from the BSP's lightmap texcoords and
                           its lightmap bitmap pages.
  <out>/<name>_materials.json  material name -> Halo 1 shader tag, group, permutation, triangle count, lit or not.
Units: Halo 1 world units are Halo 3's; ASS uses 100 per unit.
Usage: h1_level.py <bsp tag (no extension)> <name> <dx> <dy> <dz> <out dir>"""
import base64, io, json, os, re, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\map-review\speed-review')
import h1tags, overlaps, h1bitmap, ass_io

U = 100.0
BAKE_LIGHTS, BAKE_LIGHT = 16, (300.0, 40.0)   # bake-only omni lights per level: count; strength and reach (world units)
# Strength per section. The bake's brightest value sets the lightmap's storage scale, and Halo 1's lighting is stored
# under that scale: at 300 Prisoner's scale was 15,851, which put Halo 1's lighting at the bottom of the storage
# precision (median 2e-5 of a 0..1 range in steps of 1.5e-5), drawn as blocky dark patches ("texture glyphs" on
# Prisoner's walls, user 2026-12-18). These aim each section's scale at about 10 (scale follows strength).
BAKE_POWER = {'prisoner': 0.19, 'boardingaction': 1.56, 'chiron': 0.79, 'chiron34': 0.79}
LM = '"BM_LMRES 1.0000000000 1 0.0000000000 0.0000000000 0.0000000000 0 0.0000000000 0.0000000000 0.0000000000 0 0"'
# Halo 3 lightmap resolution scale per section (BM_LMRES first value); none changed. Raising Prisoner's to 3 did not
# change its lightmap (728,282 texels either way, already about 20 per unit against Halo 1's 3.8).
LMRES = {}
def lm(name): return LM.replace('1.0000000000', '%.10f' % LMRES.get(name, 1.0), 1)
# BM_FLAGS positions (General-101 toolset, file_ass/process_scene.py)
TWO_SIDED, RENDER_ONLY, COLLISION_ONLY, LADDER, DECAL_OFFSET = 0, 3, 4, 7, 20


def flags(*bits):
    s = ['0']*22
    for b in bits: s[b] = '1'
    return '"BM_FLAGS %s"' % ''.join(s)


def clean(path, perm=0):
    n = re.sub(r'[^a-z0-9_]+', '_', path.rsplit('\\', 1)[-1].lower()).strip('_')
    return n + (f'_{perm}' if perm else '')


# Render surfaces left out. Chiron's car_greenlight and Boarding Action's greenlight: the light strip inside each teleporter alcove, behind the shield.
# Halo 1 shows the alcove filled by the shield's energy with no strip, and the Halo Generational Combat port the
# installed Chiron came from carries no such surface; drawn here it showed as a solid box in every alcove (user 2026-12-18).
# Out-of-bounds box per section, bundle coordinates (x0, y0, z0), (x1, y1, z1): Boarding Action's playable floors span
# x -3.8..23.8, y 227..273 below the top deck (z 5.2), whose hull tops run on to y 152..347; walls 2 past the floors'
# ends and 4 past their sides, a lid at 20 (rooms reach about 10), open below (the kill volume, scenario.py)
BOUNDS = {'boardingaction': ((-8.0, 225.0, -12.0), (28.0, 275.0, 20.0))}

OMIT = {r'levels\test\carousel\shaders\car_greenlight',
        r'chiron_connected\shaders\chironinvis',              # TL-35: invisible in Halo 1 too
        r'levels\test\boardingaction\shaders\greenlight'}   # Boarding Action's own copy, same strip behind each shield


def render_triangles(d):
    """Halo 1 render triangles: list of dicts per material, with vertices and lightmap data."""
    surfaces = d['surfaces']; out = []
    for lm in d['lightmaps']:
        for m in lm['materials']:
            if m['shader']['path'] in OMIT: continue
            lit = m['vertex count'] == m['vertex count_1'] and lm['bitmap'] >= 0
            s = io.BytesIO(base64.b64decode(m['uncompressed vertices']['encoded'])); n = m['vertex count']
            v = np.frombuffer(s.read(56*n), '<f4').reshape(n, 14)
            l = np.frombuffer(s.read(20*n), '<f4').reshape(n, 5) if lit else None
            tri = np.array([[surfaces[m['surfaces']+k][f'vertex{j} index'] for j in (0, 1, 2)]
                            for k in range(m['surface count'])], int)
            out.append(dict(shader=m['shader']['path'], group=m['shader']['group name'], perm=m['shader permutation'],
                            pos=v[:, 0:3].astype(float), nrm=v[:, 3:6].astype(float), uv=v[:, 12:14].astype(float),
                            lnrm=None if l is None else l[:, 0:3].astype(float), luv=None if l is None else l[:, 3:5].astype(float),
                            page=lm['bitmap'] if lit else -1, tri=tri))
    return out


# Overlays (user 2026-12-19, "z-fighting" at Boarding Action marks 1 and 9, Prisoner 11, 12, 15): Halo 1 lays light
# panels, decals, ladders, gratings and trim 1 to 6 cm in front of the surface behind them; Halo 3 here cannot keep the two
# apart and draws stripes of both. Each such front triangle (and its back-facing twin) goes to a '<material>_ofs' copy
# of its material with the kit's decal offset, drawn in front of what it lies on. overlaps.py finds them.
OVERLAY_GAP = 0.07


def overlay_triangles(rt):
    P = np.concatenate([m['pos'] for m in rt]); bases = np.cumsum([0] + [len(m['pos']) for m in rt])
    T = np.concatenate([m['tri'] + bases[k] for k, m in enumerate(rt)]); owner = [(k, t) for k, m in enumerate(rt) for t in range(len(m['tri']))]
    pr, _ = overlaps.pairs(P, T, dist=OVERLAY_GAP)
    A = P[T[:, 0]]; n = np.cross(P[T[:, 1]] - A, P[T[:, 2]] - A); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-15; dd = (n * A).sum(1)
    # Halo 1 winding (reversed against the kit's): n points into the surface, so the front one lies on the negative side of
    # the other's plane. Measured centroid to plane (pairs may lean a few degrees, so n.A of two planes is not comparable);
    # an exact tie goes to the smaller triangle (the panel on the larger ceiling: "The light texture should win").
    cen = (P[T[:, 0]] + P[T[:, 1]] + P[T[:, 2]]) / 3; ar = np.linalg.norm(np.cross(P[T[:, 1]] - A, P[T[:, 2]] - A), axis=1)
    def front_of(i, j):
        s = (cen[j] - A[i]) @ n[i]
        if abs(s) < 1e-4: return i if ar[i] < ar[j] else j
        return j if s < 0 else i
    front = {front_of(i, j) for i, j in pr}
    keyof = lambda i: tuple(sorted(map(tuple, np.round(P[T[i]], 4))))
    fk = {keyof(i) for i in front}
    front |= {i for i in range(len(T)) if keyof(i) in fk}   # two-sided surfaces: the back copy too
    return {owner[i] for i in front}


def behind_ladders(P, N, ladder):
    """Light triangles for the surfaces right behind ladders: (index of the ladder triangle, its corners moved onto the surface).
    Halo 1 baked those surfaces nearly black (the ladder's whole sheet shadowed them; Chiron's are 0,0,0), so the gaps between
    the rungs looked solid (user 2026-12-22, "the ever present ladder alpha issue"). They take the ladder's own light instead."""
    Q = P[~ladder]; QN = N[~ladder].mean(1); A = Q[:, 0]; e1, e2 = Q[:, 1] - A, Q[:, 2] - A; at, pos = [], []
    for i in np.flatnonzero(ladder):
        n = N[i].mean(0); n = n / np.linalg.norm(n); near = QN @ n > .95; planes = {}
        for w in [(a / 8, b / 8) for a in range(1, 8) for b in range(1, 8 - a)]:
            o = P[i, 0] * (1 - sum(w)) + P[i, 1] * w[0] + P[i, 2] * w[1]
            pv = np.cross(-n, e2); det = (e1 * pv).sum(1); ok = near & (np.abs(det) > 1e-12); inv = 1 / np.where(ok, det, 1)
            tv = o - A; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv @ -n) * inv; t = (qv * e2).sum(1) * inv
            for k in np.flatnonzero(ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > .003) & (t < .12)):
                m = np.cross(e1[k], e2[k]); m /= np.linalg.norm(m); planes[tuple((m * np.sign(m @ n)).round(2)) + (round(float(t[k]), 2),)] = (m, A[k])
        for m, a in planes.values(): at.append(i); pos.append(P[i] - n * (((P[i] - a) @ m) / (n @ m))[:, None])
    return np.array(at, int), np.array(pos).reshape(-1, 3, 3)


def collision_polygons(d):
    cb = d['collision bsp'][0]; E, V, P = cb['edges'], cb['vertices'], cb['planes']
    mats = [m['shader']['path'] for m in d['collision materials']]
    out = []
    for si, s in enumerate(cb['surfaces']):
        e0 = e = s['first edge']; loop = []
        for _ in range(64):
            ed = E[e]
            if ed['left surface'] == si: loop.append(ed['start vertex']); e = ed['forward edge']
            else: loop.append(ed['end vertex']); e = ed['reverse edge']
            if e == e0: break
        pi = s['plane']; flip = pi < 0; pi &= 0x7fffffff
        nrm = np.array(P[pi]['plane'][:3]) * (-1 if flip else 1)
        out.append(dict(pts=np.array([V[k]['point'] for k in loop], float), nrm=nrm,
                        shader=mats[s['material']] if s['material'] >= 0 else None, flags=s['flags']))
    return out


def main(tag, name, dx, dy, dz, out):
    os.makedirs(out, exist_ok=True); off = np.array([dx, dy, dz], float)
    d = h1tags.read(tag + '.scenario_structure_bsp')['Data']
    rt = render_triangles(d); cp = collision_polygons(d)
    mats, mindex, info = [], {}, {}
    def mat(key, entry, meta):
        if key not in mindex:
            mindex[key] = len(mats); mats.append(entry); info[key.strip('"')] = meta
        info[key.strip('"')]['triangles'] += 1 if meta is None else 0
        return mindex[key]
    pos, nrm, uvs, tris = [], [], [], []
    def vert(p, n, uv):
        pos.append((np.asarray(p)+off)*U); nrm.append(n); uvs.append(['%.6f\t%.6f\t0.0' % (uv[0], 1-uv[1])]); return len(pos)-1
    counts = {}
    ofs = overlay_triangles(rt)
    for mk, m in enumerate(rt):
        base = len(pos)
        for k in range(len(m['pos'])): vert(m['pos'][k], m['nrm'][k], m['uv'][k])
        for ti, (a, b, c) in enumerate(m['tri']):
            over = (mk, ti) in ofs
            key = '"%s%s"' % (clean(m['shader'], m['perm']), '_ofs' if over else '')
            if key not in mindex:
                mindex[key] = len(mats); mats.append([key, '""', [flags(RENDER_ONLY, *([DECAL_OFFSET] if over else [])), lm(name)]])
                info[key.strip('"')] = dict(shader=m['shader'], group=m['group'], perm=m['perm'], kind='render', lit=m['page'] >= 0, triangles=0)
            tris.append((mindex[key], base+c, base+b, base+a))    # Halo 1 winding is reversed against the kit's
            info[key.strip('"')]['triangles'] += 1
    for c in cp:
        if c['shader'] is None:
            key, fl = '"+sky0"', None
        else:
            key = '"coll_%s%s%s"' % (clean(c['shader']), '_2s' if c['flags'] & 1 else '', '_ladder' if c['flags'] & 4 else '')
            fl = [COLLISION_ONLY] + ([TWO_SIDED] if c['flags'] & 1 else []) + ([LADDER] if c['flags'] & 4 else [])
        if key not in mindex:
            mindex[key] = len(mats); mats.append([key, '""', [] if fl is None else [flags(*fl), lm(name)]])
            info[key.strip('"')] = dict(shader=c['shader'], kind='sky' if fl is None else 'collision', flags=c['flags'], triangles=0)
        mi = mindex[key]; p = c['pts']
        t = p[1]-p[0]; t /= max(np.linalg.norm(t), 1e-9); b = np.cross(c['nrm'], t)
        ids = [vert(q, c['nrm'], (np.dot(q, t)/4, 1-np.dot(q, b)/4)) for q in p]
        for k in range(1, len(ids)-1):
            A, B, C = p[0], p[k], p[k+1]
            tri = (mi, ids[0], ids[k], ids[k+1])
            if np.dot(np.cross(B-A, C-A), c['nrm']) < 0: tri = (mi, ids[0], ids[k+1], ids[k])
            tris.append(tri)
        info[key.strip('"')]['triangles'] += len(ids)-2
    # Out-of-bounds walls (user 2026-12-19, Boarding Action marks 2-4: players reach the ships' outer hulls far past the
    # play space): an open-bottomed box of two-sided collision-only faces, nothing drawn, in bundle coordinates.
    if name in BOUNDS:
        (x0, y0, z0), (x1, y1, z1) = BOUNDS[name]
        key = '"coll_bounds"'
        if key not in mindex:
            mindex[key] = len(mats); mats.append([key, '""', [flags(COLLISION_ONLY, TWO_SIDED), lm(name)]])
            info['coll_bounds'] = dict(shader=None, kind='collision', flags=1, triangles=0)
        mi = mindex[key]; o_ = np.asarray(off, float)
        C = lambda x, y, z: np.array([x, y, z], float) - o_
        faces = [((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), ((x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)),
                 ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)), ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)),
                 ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for q in faces:
            Q = [C(*v) for v in q]; nn = np.cross(Q[1] - Q[0], Q[2] - Q[0]); nn /= np.linalg.norm(nn)
            ids = [vert(v, nn, (0.0, 0.0)) for v in Q]
            tris += [(mi, ids[0], ids[1], ids[2]), (mi, ids[0], ids[2], ids[3])]; info['coll_bounds']['triangles'] += 2
    o = ass_io.Mesh(); o.cls, o.xref_path, o.xref_name, o.raw = '"MESH"', '""', '""', None
    o.pos, o.nrm = np.array(pos), np.array(nrm); o.col = np.zeros((len(pos), 3)); o.infl = [[] for _ in pos]; o.uvs = uvs; o.tris = tris
    def inst(obj, nm, uid, parent, at=(0.0, 0.0, 0.0)):
        n = ass_io.Inst(); n.obj, n.name, n.uid, n.parent, n.flag = obj, '"%s"' % nm, uid, parent, 0
        n.local = ([0.0, 0.0, 0.0, 1.0], [float(x) * U for x in at], 1.0); n.pivot = ([0.0, 0.0, 0.0, 1.0], [0.0, 0.0, 0.0], 1.0); n.bones = []
        return n
    # Bake-only lights (2026-12-18): Halo 1 levels hold no light Halo 3's bake can use, and with none the bake found
    # total darkness and shrank each section's lightmap to 4 x 4 pixels, leaving the converter nowhere to put Halo 1's
    # own lighting. Omni lights at spread-out player starts keep a full-size lightmap; the colour and brightness the
    # game shows are still Halo 1's (h2_lightmap_port.py replaces the bake's).
    starts = np.array([p['position'] for p in h1tags.read(tag + '.scenario')['Data']['player starting locations']], float)
    chosen = [0]
    while len(chosen) < min(BAKE_LIGHTS, len(starts)):
        dist = np.min(np.linalg.norm(starts[:, None] - starts[chosen][None], axis=2), axis=1); chosen.append(int(dist.argmax()))
    lgt = ass_io.Mesh(); lgt.cls, lgt.xref_path, lgt.xref_name = '"GENERIC_LIGHT"', '""', '""'; f = ass_io.f
    lgt.raw = ['"OMNI_LGT"', '\t'.join(f(c) for c in (1, 1, 1)), f(BAKE_POWER.get(name, BAKE_LIGHT[0])), f(-1), f(-1), '1', f(0), f(0), '1', f(0), f(BAKE_LIGHT[1] * U), '1', f(-1)]
    a = dict(header=['"BLENDER"', '"5.2"', '"%s"' % name, '"OPENH3M"'], mats=mats, objs=[o, lgt],
             insts=[inst(-1, 'Scene Root', -1, -1), inst(0, name, 1, 0)] +
                   [inst(1, 'bake_light_%d' % k, 2 + k, 0, starts[c] + off + (0.0, 0.0, 1.0)) for k, c in enumerate(chosen)])
    ass_io.write(os.path.join(out, name + '.ass'), a)
    # lighting triangles
    lt = [m for m in rt if m['page'] >= 0]
    P = np.concatenate([m['pos'][m['tri']] for m in lt]) + off
    N = np.concatenate([m['nrm'][m['tri']] for m in lt])   # surface normals (Halo 1's second normal is the incident light direction)
    UV = np.concatenate([m['luv'][m['tri']] for m in lt])
    PG = np.concatenate([np.full(len(m['tri']), m['page']) for m in lt])
    ladder = np.concatenate([np.full(len(m['tri']), 'ladder' in m['shader']) for m in lt])
    at, low = behind_ladders(P, N, ladder); over = np.r_[ladder, np.ones(len(at), bool)]   # the ladders too: their points could miss their own triangle and take the dark wall's
    P, N, UV, PG = np.concatenate([P, low]), np.concatenate([N, N[at]]), np.concatenate([UV, UV[at]]), np.concatenate([PG, PG[at]])
    lmtag = d['lightmaps bitmap']['path'] + '.bitmap'; bt = h1tags.read(lmtag)['Data']
    pages = {f'pages_{k}': h1bitmap.page(lmtag, k, bt)[..., :3] for k in sorted(set(PG.tolist()))}
    np.savez_compressed(os.path.join(out, name + '_light.npz'), pos=P, nrm=N, uv=UV, page=PG, col=np.zeros_like(P), over=over, **pages)
    json.dump(dict(tag=tag, offset=off.tolist(), bounds=[d['world bounds x'], d['world bounds y'], d['world bounds z']],
                   render_triangles=int(sum(len(m['tri']) for m in rt)), collision_surfaces=len(cp), materials=info),
              open(os.path.join(out, name + '_materials.json'), 'w'), indent=1)
    print(name, 'render tris', sum(len(m['tri']) for m in rt), 'collision polys', len(cp), 'materials', len(mats),
          'lit tris', len(P), 'behind ladders', len(at), 'pages', len(pages))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], float(a[2]), float(a[3]), float(a[4]), a[5])
