"""Forge World-sized copies of the four Halo 4 building pieces whose size differs from Reach's (2026-12-22, Cyanic on Awash:
Halo 4's tunnels are 2 units wider, its teleporter frame 0.6 wider and 0.5 taller, its arena window has square corners where
Reach's has two cut ones; in Cyanic they stuck out through roofs and walls). Same model, materials and collision, with the walls moved
to Reach's collision dimensions (piecewise along x / z) and placed in the Reach piece's own frame, so a layout substitutes
them with no turn or shift. Input: the fi_* JMS files (export_object.py); output: data\\...\\objects\\<new>, objects\\<new>.json.
Usage: fit_pieces.py [new names], then make_pieces.py <new names> with AWASH_KIT as for the other fi_* pieces."""
import json, re, shutil
from pathlib import Path
import numpy as np
R = Path(r'C:\Programming\GitHub\OpenH3M'); D = R / '.local/h3ek-source/data/levels/test/awash/objects'; O = R / '.local/awash/objects'
I = ((-99, -99), (99, 99))
sym = lambda *k: tuple((-a, -b) for a, b in reversed(k)) + tuple(k)
# new piece: source, x map, y shift, z map, cutting planes (n, d): n.p <= d
FIT = {
 'fi_tunnel_2x1_fw': ('fi_tunnel_2x1', ((-1.9, -1.), (-1.8, -.9), (-.9, -.6), (-.4, -.1), (.6, .1), (1.1, .6), (2., .9), (2.1, 1.)), .1, I, ()),
 'fi_tunnel_3x3_fw': ('fi_tunnel_3x3', sym((1., .3), (1.5, .8), (2.4, 1.4), (2.5, 1.5)), .1, I, ()),
 'fi_teleporter_frame_fw': ('fi_teleporter_frame', sym((.4, .27), (.6, .4), (1., .7)), 0., ((0., -.1), (.2, .05), (.3, .1), (1.5, 1.), (1.8, 1.23)), ()),
 'fi_arena_window_fw': ('fi_arena_window', ((-99, -99.333), (99, 98.667)), 0., ((-99, -98.92), (99, 99.08)),
                        ((np.array([-1, 0, 1]) / 2 ** .5, 7.4 / 2 ** .5), (np.array([1, 0, -1]) / 2 ** .5, 8.5 / 2 ** .5))),
 # later on 2026-12-22 (user: Cyanic's pieces "still wonky"): Halo 4's arena wall is 0.2 short of Reach's 12 (two of them left
 # a slit open to the sea), its Y platform's pointed end 0.5 longer and blunt. Both stay in the Halo 4 piece's own frame
 'fi_arena_wall_fw': ('fi_arena_wall', I, 0., sym((5.5, 5.5), (5.9, 6.)), ()),
 'fi_plat_y_cross_fw': ('fi_plat_y_cross', I, 0., I,
                        ((np.array([-1, -1, 0]) / 2 ** .5, 1.79 / 2 ** .5), (np.array([-1, 1, 0]) / 2 ** .5, 1.79 / 2 ** .5)))}
def ext(v, k):   # piecewise linear, straight on beyond the ends
    a = np.array([p[0] for p in k], float); b = np.array([p[1] for p in k], float); r = np.interp(v, a, b)
    return np.where(v < a[0], b[0] + v - a[0], np.where(v > a[-1], b[-1] + v - a[-1], r))
def slope(v, k): return (ext(v + .004, k) - ext(v - .004, k)) / .008
def fit(spec, p, n=None):
    _, kx, dy, kz, _c = spec; p = np.asarray(p, float) / 100
    q = np.c_[ext(p[:, 0], kx), p[:, 1] + dy, ext(p[:, 2], kz)]
    if n is None: return q
    n = np.asarray(n, float) / np.c_[np.maximum(slope(p[:, 0], kx), .05), np.ones(len(p)), np.maximum(slope(p[:, 2], kz), .05)]
    return q, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
def section(t, name, nxt):
    a = t.index(';### ' + name + ' ###'); b = t.index(';### ' + nxt + ' ###'); return a, b
def body(s): return [l for l in s.split('\n') if l.strip() and not l.startswith(';')]
f10 = lambda v: '\t'.join('%.10f' % x for x in v)
def jms(path, out, spec):
    t = path.read_text(encoding='latin-1').replace('\r\n', '\n')
    # markers (Forge magnets)
    a, b = section(t, 'MARKERS', 'INSTANCE XREF PATHS'); blk = t[a:b].split('\n;MARKER ')
    for i in range(1, len(blk)):
        l = blk[i].split('\n'); l[4] = f10(fit(spec, [[float(x) for x in l[4].split()]])[0] * 100); blk[i] = '\n'.join(l)
    t = t[:a] + '\n;MARKER '.join(blk) + t[b:]
    # vertices and triangles
    a, b = section(t, 'VERTICES', 'TRIANGLES'); L = body(t[a:b]); nv = int(L[0]); V = []; i = 1
    for _ in range(nv):
        pos, nrm = ([float(x) for x in L[i + k].split()] for k in (0, 1)); i += 2; w = int(L[i]); infl = L[i:i + 1 + 2 * w]; i += 1 + 2 * w
        u = int(L[i]); uv = np.array([[float(x) for x in L[i + 1 + k].split()] for k in range(u)]).reshape(u, 2); i += 1 + u
        V.append([pos, nrm, infl, uv, [float(x) for x in L[i].split()]]); i += 1
    ta, tb = section(t, 'TRIANGLES', 'SPHERES'); T = body(t[ta:tb]); tris = [(int(T[1 + 2 * k]), [int(x) for x in T[2 + 2 * k].split()]) for k in range(int(T[0]))]
    if nv:
        P, N = fit(spec, [v[0] for v in V], [v[1] for v in V])
        P, N = list(P), list(N)
        for n, d in spec[4]:   # split along the plane, fold the part beyond it onto the plane (closes the cut)
            new = []; 
            for m, tr in tris:
                s = [float(n @ P[k]) - d for k in tr]
                if max(s) <= 1e-5 or min(s) >= -1e-5: new.append((m, tr)); continue
                side = {1: [], -1: []}
                for k in range(3):
                    i0, i1, s0, s1 = tr[k], tr[(k + 1) % 3], s[k], s[(k + 1) % 3]
                    if s0 <= 1e-5: side[-1].append(i0)
                    if s0 >= -1e-5: side[1].append(i0)
                    if (s0 > 1e-5 and s1 < -1e-5) or (s0 < -1e-5 and s1 > 1e-5):
                        r = s0 / (s0 - s1); V.append([None, None, V[i0][2], V[i0][3] * (1 - r) + V[i1][3] * r, V[i0][4]])
                        P.append(P[i0] * (1 - r) + P[i1] * r); N.append(N[i0] * (1 - r) + N[i1] * r); side[-1].append(len(P) - 1); side[1].append(len(P) - 1)
                for c in side.values(): new += [(m, [c[0], c[k], c[k + 1]]) for k in range(1, len(c) - 1)]
            out_t = []
            for m, tr in new:
                if max(float(n @ P[k]) - d for k in tr) > 1e-4:
                    ids = []
                    for k in tr: V.append(V[k]); P.append(P[k] - n * max(0., float(n @ P[k]) - d)); N.append(n); ids.append(len(P) - 1)
                    tr = ids
                if np.linalg.norm(np.cross(P[tr[1]] - P[tr[0]], P[tr[2]] - P[tr[0]])) > 1e-6: out_t.append((m, tr))
            tris = out_t
        used = sorted({k for _, tr in tris for k in tr}); idx = {k: j for j, k in enumerate(used)}
        s = [t[a:b].split('\n;VERTEX 0')[0].replace('\n%d\n' % nv, '\n%d\n' % len(used), 1)]
        for j, k in enumerate(used):
            v = V[k]; s.append('\n;VERTEX %d\n%s\n%s\n%s\n%d\n%s\n%s\n' % (j, f10(P[k] * 100), f10(N[k]), '\n'.join(v[2]), len(v[3]), '\n'.join(f10(u) for u in v[3]), f10(v[4])))
        q = [t[ta:tb].split('\n;TRIANGLE 0')[0].replace('\n%d\n' % int(T[0]), '\n%d\n' % len(tris), 1)]
        q += ['\n;TRIANGLE %d\n%d\n%d\t%d\t%d\n' % (j, m, *(idx[k] for k in tr)) for j, (m, tr) in enumerate(tris)]
        t = t[:a] + ''.join(s) + '\n' + ''.join(q) + '\n' + t[tb:]
    # convex shapes (all at identity rotation, zero translation)
    a, b = section(t, 'CONVEX SHAPES', 'RAGDOLLS'); blk = t[a:b].split('\n;CONVEX ')
    for i in range(1, len(blk)):
        l = blk[i].split('\n'); q0 = [float(x) for x in l[4].split()]; t0 = [float(x) for x in l[5].split()]
        assert max(map(abs, q0[:3])) < 1e-4 and max(map(abs, t0)) < 1e-4, path
        p = fit(spec, [[float(x) for x in s.split()] for s in l[7:7 + int(l[6])]])
        for n, d in spec[4]:
            if not len(p): break
            s = p @ n - d
            if s.max() <= 0: continue
            keep = list(p[s <= 0]); keep += [p[j] + (p[k] - p[j]) * s[j] / (s[j] - s[k]) for j in range(len(p)) for k in range(len(p)) if s[j] < 0 < s[k]]
            p = np.unique(np.array(keep).reshape(-1, 3).round(5), axis=0)
            if len(p) > 8:
                from scipy.spatial import ConvexHull
                p = p[ConvexHull(p, qhull_options='QJ').vertices]
        blk[i] = None if len(p) < 4 or np.ptp(p, axis=0).min() < 1e-3 else '\n'.join(l[:6] + [str(len(p))] + [f10(x * 100) for x in p]) + '\n'
    kept = [x for x in blk[1:] if x]; head = blk[0].replace('\n%d\n' % (len(blk) - 1), '\n%d\n' % len(kept), 1)
    t = t[:a] + head + ''.join('\n;CONVEX ' + re.sub(r'^\d+', str(j), x) for j, x in enumerate(kept)) + '\n' + t[b:]
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(t, encoding='latin-1')
    return len(tris), len(kept)
if __name__ == '__main__':
    import sys
    for new, spec in FIT.items():
        if sys.argv[1:] and new not in sys.argv[1:]: continue
        src = spec[0]; shutil.rmtree(D / new, ignore_errors=True); j = json.loads((O / (src + '.json')).read_text()); r = {}
        for f in (D / src).glob('*/*.JMS'): r[f.parent.name] = jms(f, D / new / f.parent.name / f.name.replace(src, new), spec)
        j['fitted_from'] = src; j['materials'] = [m.replace(src, new) if m.endswith('_unshaded') else m for m in j['materials']]
        j['polygons']['render_after_decimate'] = r['render'][0]; (O / (new + '.json')).write_text(json.dumps(j, indent=1)); print(new, r)
