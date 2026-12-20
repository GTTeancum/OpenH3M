"""Coplanar overlapping render triangles of a bundle section (Halo 1 lays detail strips, light panels and trim flat on
walls and ceilings; Halo 1 draws them in a fixed order, Halo 3 compresses each mesh's positions so the two depths differ
by rounding and flicker: user 2026-12-19, "z-fighting" at marks 1, 9, 11, 12, 14, 15).
Library: overlay(P, tri) -> per triangle True where it lies on top of another (the smaller of an overlapping pair).
Run alone: counts per material pair for the three maps."""
import sys, numpy as np, collections

def _plane(P, tri):
    A, B, C = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
    n = np.cross(B - A, C - A); area = np.linalg.norm(n, axis=1) / 2; n = n / (2 * area[:, None] + 1e-15)
    return A, B, C, n, area

def _tri2d(T, u, v): return np.stack([(T @ u), (T @ v)], -1)

def _overlap(a, b, eps=1e-4):
    """2D triangles a, b (3x2): interiors overlap (separating axis test, touching edges do not count)."""
    for t in (a, b):
        for k in range(3):
            e = t[(k + 1) % 3] - t[k]; ax = np.array([-e[1], e[0]]); ax /= np.linalg.norm(ax) + 1e-15
            pa, pb = a @ ax, b @ ax
            if pa.max() <= pb.min() + eps or pb.max() <= pa.min() + eps: return False
    return True

def pairs(P, tri, dist=0.01, min_dot=0.998):
    """Index pairs (i, j) of overlapping near-coplanar triangles: same facing within min_dot (Prisoner's blue and pin
    lights lean 2-3 degrees off the ceiling behind them, user 2026-12-19 "Several ceiling light surfaces still have
    z-fighting"; 0.9999 missed them), every corner of each within dist of the other's plane."""
    A, B, C, n, area = _plane(P, tri); ok = area > 1e-8
    lo = np.minimum(np.minimum(A, B), C); hi = np.maximum(np.maximum(A, B), C)
    # candidates by bounding box (grown by dist) on a coarse grid
    cell = 2.0; grid = collections.defaultdict(list)
    for i in np.where(ok)[0]:
        for gx in range(int(np.floor((lo[i][0]-dist)/cell)), int(np.floor((hi[i][0]+dist)/cell))+1):
            for gy in range(int(np.floor((lo[i][1]-dist)/cell)), int(np.floor((hi[i][1]+dist)/cell))+1):
                for gz in range(int(np.floor((lo[i][2]-dist)/cell)), int(np.floor((hi[i][2]+dist)/cell))+1):
                    grid[(gx, gy, gz)].append(i)
    seen = set(); out = []
    for cellist in grid.values():
        for a in range(len(cellist)):
            i = cellist[a]
            for j in cellist[a+1:]:
                if (i, j) in seen: continue
                seen.add((i, j))
                if n[i] @ n[j] < min_dot: continue
                if np.any(lo[i] > hi[j] + dist) or np.any(lo[j] > hi[i] + dist): continue
                Ti = np.stack([A[i], B[i], C[i]]); Tj = np.stack([A[j], B[j], C[j]])
                if np.abs((Tj - A[i]) @ n[i]).max() > dist or np.abs((Ti - A[j]) @ n[j]).max() > dist: continue
                u = np.cross(n[i], [0, 0, 1.0] if abs(n[i][2]) < 0.9 else [1.0, 0, 0]); u /= np.linalg.norm(u); v = np.cross(n[i], u)
                if _overlap(_tri2d(Ti, u, v), _tri2d(Tj, u, v)): out.append((i, j))
    return out, area

def overlay(P, tri):
    pr, area = pairs(P, tri); top = np.zeros(len(tri), bool)
    for i, j in pr: top[i if area[i] < area[j] else j] = True
    return top, pr

if __name__ == '__main__':
    sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\map-review\speed-review'); import ass_io
    D = r'C:/Programming/GitHub/OpenH3M/.local/h3ek-source/data/levels/test/h1bundle/structure/'
    for sec in ('boardingaction', 'prisoner', 'chiron'):
        a = ass_io.read(D + sec + '.ass'); o = a['objs'][0]; P = np.array(o.pos) / 100.0
        R = [t for t in o.tris if not a['mats'][t[0]][0].startswith('"coll_') and a['mats'][t[0]][0] != '"+sky0"']
        M = np.array([a['mats'][t[0]][0].strip('"') for t in R]); tri = np.array([list(t[1:4]) for t in R])
        top, pr = overlay(P, tri)
        c = collections.Counter(tuple(sorted((M[i], M[j]))) for i, j in pr)
        print(sec, 'overlapping pairs', len(pr), 'triangles on top', int(top.sum()), 'of', len(tri))
        for k, v in c.most_common(12): print('   ', v, k)
        print('   on top by material', collections.Counter(M[top]).most_common(10))
