"""Find every stair flight in Reflection's exported H3 level source (reflection_030.ass) and write walk tests.

A riser is a near-vertical collidable face (or part of one split by a nosing lip) rising 0.05-0.45 with a walkable tread at its top edge (behind it) and one at
its bottom edge (in front of it), and at least 1.6 units of headroom over the upper tread. Risers facing the same way
link into a flight when they are within 1.2 units horizontally and their heights differ by at most 0.45. A flight needs
at least 3 distinct step heights. Each flight gets one test: start 1 unit in front of its lowest riser, face up the
stairs, walk long enough to cover it. Collidable = not render-only material, not a render-only ('*') instance.
Usage: find_stairs.py <ass> <out.json>"""
import json, math, sys
import numpy as np
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\map-review\speed-review')
import ass_io

a = ass_io.read(sys.argv[1]); I = a['insts']
for k, n in enumerate(I): n.uid = k   # General-101 writes parent as an instance index
W = ass_io.world_matrices(I)


def flags(m):
    return next((x.split()[1].strip('"') for x in a['mats'][m][2] if 'BM_FLAGS' in x), '0' * 22)


As, Bs, Cs, owner = [], [], [], []
for n in I:
    if n.obj < 0: continue
    o = a['objs'][n.obj]
    if o.cls != '"MESH"' or not o.tris: continue
    name = n.name.strip('"')
    if name.startswith('%') and '*' in name[:6]: continue           # render-only instance
    if name.startswith('+') or name.startswith('@'): pass
    T = np.array(o.tris)
    keep = np.array([flags(m)[3] != '1' and not a['mats'][m][0].strip('"').startswith('+') for m in T[:, 0]])
    if not keep.any(): continue
    T = T[keep]
    P = (np.c_[o.pos, np.ones(len(o.pos))] @ W[n.uid].T)[:, :3] / 100
    As.append(P[T[:, 1]]); Bs.append(P[T[:, 2]]); Cs.append(P[T[:, 3]]); owner += [name] * len(T)
A, B, C = np.concatenate(As), np.concatenate(Bs), np.concatenate(Cs)
N = np.cross(B - A, C - A); L = np.linalg.norm(N, axis=1) + 1e-12; Nn = N / L[:, None]
zmin = np.minimum(np.minimum(A[:, 2], B[:, 2]), C[:, 2]); zmax = np.maximum(np.maximum(A[:, 2], B[:, 2]), C[:, 2])
up = Nn[:, 2] > 0.9


def tops(px, py, lo, hi):
    """Heights of upward collidable surfaces over (px, py) between lo and hi."""
    sel = np.where(up & (zmax > lo) & (zmin < hi) &
                   (np.minimum(np.minimum(A[:, 0], B[:, 0]), C[:, 0]) <= px) & (np.maximum(np.maximum(A[:, 0], B[:, 0]), C[:, 0]) >= px) &
                   (np.minimum(np.minimum(A[:, 1], B[:, 1]), C[:, 1]) <= py) & (np.maximum(np.maximum(A[:, 1], B[:, 1]), C[:, 1]) >= py))[0]
    out = []
    for t in sel:
        a0, b0, c0 = A[t], B[t], C[t]
        d1 = (px - b0[0]) * (a0[1] - b0[1]) - (a0[0] - b0[0]) * (py - b0[1])
        d2 = (px - c0[0]) * (b0[1] - c0[1]) - (b0[0] - c0[0]) * (py - c0[1])
        d3 = (px - a0[0]) * (c0[1] - a0[1]) - (c0[0] - a0[0]) * (py - a0[1])
        if (d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0): continue
        z = a0[2] - ((px - a0[0]) * N[t][0] + (py - a0[1]) * N[t][1]) / N[t][2]
        if lo <= z <= hi: out.append(z)
    return out


def ceiling(px, py, z0, z1):
    sel = np.where((Nn[:, 2] < -0.3) & (zmin < z1) & (zmax > z0) &
                   (np.minimum(np.minimum(A[:, 0], B[:, 0]), C[:, 0]) <= px) & (np.maximum(np.maximum(A[:, 0], B[:, 0]), C[:, 0]) >= px) &
                   (np.minimum(np.minimum(A[:, 1], B[:, 1]), C[:, 1]) <= py) & (np.maximum(np.maximum(A[:, 1], B[:, 1]), C[:, 1]) >= py))[0]
    return len(sel) > 0


h = zmax - zmin
cand = np.where((np.abs(Nn[:, 2]) < 0.2) & (h > 0.03) & (h < 0.45) & (L > 0.002))[0]
risers = []
for t in cand:
    nxy = Nn[t, :2] / (np.linalg.norm(Nn[t, :2]) + 1e-9)
    c = (A[t] + B[t] + C[t]) / 3
    # a riser may be split by a nosing lip: allow the treads up to 0.15 beyond the face's own extent
    front = tops(c[0] + nxy[0] * 0.25, c[1] + nxy[1] * 0.25, zmin[t] - 0.15, zmin[t] + 0.05)
    back = tops(c[0] - nxy[0] * 0.25, c[1] - nxy[1] * 0.25, zmax[t] - 0.05, zmax[t] + 0.15)
    if not front or not back: continue
    lo_z, hi_z = max(front), max(back)
    if not 0.05 <= hi_z - lo_z <= 0.45: continue
    if ceiling(c[0] - nxy[0] * 0.25, c[1] - nxy[1] * 0.25, hi_z + 0.05, hi_z + 1.6): continue
    risers.append((t, c, nxy, lo_z, hi_z))

# link risers into flights
lab = [-1] * len(risers); k = 0
for i in range(len(risers)):
    if lab[i] >= 0: continue
    stack = [i]; lab[i] = k
    while stack:
        j = stack.pop(); _, cj, nj, _, zj = risers[j]
        for m in range(len(risers)):
            if lab[m] >= 0: continue
            _, cm, nm, _, zm = risers[m]
            if nj @ nm > 0.95 and math.hypot(*(cj[:2] - cm[:2])) < 1.2 and abs(zj - zm) <= 0.45:
                lab[m] = k; stack.append(m)
    k += 1

flights = []
for f in range(k):
    mem = [risers[i] for i in range(len(risers)) if lab[i] == f]
    tops_z = sorted({round(float(r[4]), 2) for r in mem})
    if len(tops_z) < 3: continue
    nxy = np.mean([r[2] for r in mem], axis=0); nxy /= np.linalg.norm(nxy)
    low = min(mem, key=lambda r: r[4]); high = max(mem, key=lambda r: r[4])
    cx = np.mean([r[1][0] for r in mem]); cy = np.mean([r[1][1] for r in mem])
    # centre line through the flight's middle, starting in front of the lowest riser
    along = np.array([cx, cy]) - low[1][:2]; lateral = along - nxy * (along @ nxy)
    start = low[1][:2] + lateral + nxy * 1.0
    run = float(abs((high[1][:2] - low[1][:2]) @ nxy)) + 1.5
    floor0 = tops(start[0], start[1], low[3] - 0.3, low[3] + 0.3)
    flights.append(dict(steps=len(tops_z), bottom=round(float(low[3]), 2), top=round(float(high[4]), 2),
                        start=[round(float(start[0]), 2), round(float(start[1]), 2),
                               round(float((max(floor0) if floor0 else low[3]) + 0.6), 2)],
                        yaw=round(math.atan2(-nxy[1], -nxy[0]), 4), walk_ms=int(min(6000, 1000 + run / 2.2 * 1000)),
                        start_floor_found=bool(floor0), owners=sorted({owner[r[0]] for r in mem})[:4]))
flights.sort(key=lambda f: (-f['steps']))
json.dump(flights, open(sys.argv[2], 'w'), indent=1)
print(len(risers), 'risers;', len(flights), 'flights')
for i, f in enumerate(flights): print(i, f)
