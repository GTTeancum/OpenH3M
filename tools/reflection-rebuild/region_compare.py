"""Compare level geometry around one spot: the converted map (ho2h3 objexport OBJ, game units) against this rebuild's
Reach-source structure (reflection_030.ass, kit units = game units x 100).
Usage: region_compare.py <obj> <ass> xmin ymin zmin xmax ymax zmax
Prints, per material, triangle counts, upward-facing area and height range on each side."""
import sys, re
from collections import defaultdict
sys.path.insert(0, __file__.rsplit('\\', 1)[0])

obj, ass = sys.argv[1], sys.argv[2]; box = list(map(float, sys.argv[3:9]))
inside = lambda c: all(box[k] <= c[k] <= box[k + 3] for k in range(3))


def tri_stats(acc, key, p):
    c = [sum(v[k] for v in p) / 3 for k in range(3)]
    if not inside(c): return
    u = [p[1][k] - p[0][k] for k in range(3)]; w = [p[2][k] - p[0][k] for k in range(3)]
    n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
    area = 0.5 * sum(x * x for x in n) ** 0.5
    s = acc[key]; s[0] += 1
    if area and abs(n[2]) / (2 * area) > 0.7: s[1] += area
    s[2] = min(s[2], c[2]); s[3] = max(s[3], c[2])
    s[4] = min(s[4], c[0]); s[5] = max(s[5], c[0]); s[6] = min(s[6], c[1]); s[7] = max(s[7], c[1])


def new(): return [0, 0.0, 1e9, -1e9, 1e9, -1e9, 1e9, -1e9]


def read_obj(path):
    acc = defaultdict(new); vs = []; mat = '-'
    for line in open(path, encoding='utf-8', errors='replace'):
        if line.startswith('v '):
            x, y, z = map(float, line.split()[1:4]); vs.append([x, -z, y])   # OBJ is Y-up: (x, z, -y)
        elif line.startswith('usemtl'): mat = line.split(None, 1)[1].strip()
        elif line.startswith('f '):
            idx = [int(t.split('/')[0]) for t in line.split()[1:]]
            pts = [vs[i - 1] if i > 0 else vs[i] for i in idx]
            for k in range(1, len(pts) - 1): tri_stats(acc, mat, [pts[0], pts[k], pts[k + 1]])
    return acc


def read_ass(path):
    """Kit ASS version 7: vertex = position, normal, colour, influences (index, weight lines), uv sets; triangle =
    one line 'material a b c'; instance = object, name, unique id, parent id, flag, rotation, position, scale, pivot.
    Instances are placed through their parent chain."""
    toks = [l.strip() for l in open(path, encoding='utf-8', errors='replace') if l.strip() and not l.startswith(';')]
    pos = [0]
    def nxt():
        pos[0] += 1; return toks[pos[0] - 1]
    for _ in range(5): nxt()
    mats = []
    for _ in range(int(nxt())):
        mats.append(nxt().strip('"')); nxt()
        for _ in range(int(nxt())): nxt()
    # objects: split on the ';OBJECT n' comment lines (lights etc. have their own layouts; only meshes are read)
    raw = open(path, encoding='utf-8', errors='replace').read().split(chr(10))
    o0 = next(i for i, l in enumerate(raw) if l.startswith(';### OBJECTS'))
    i1 = next(i for i, l in enumerate(raw) if l.startswith(';### INSTANCES'))
    chunks = []; cur = None
    for l in raw[o0 + 1:i1]:
        if l.startswith(';OBJECT '): cur = []; chunks.append(cur)
        elif cur is not None and l.strip() and not l.startswith(';'): cur.append(l.strip())
    objs = []
    for ch in chunks:
        o = dict(v=[], t=[]); objs.append(o)
        if ch[0].strip('"') != 'MESH': continue
        q = [3]
        def g():
            q[0] += 1; return ch[q[0] - 1]
        for _ in range(int(g())):
            pp = list(map(float, g().split())); g(); g()
            for _ in range(2 * int(g())): g()
            for _ in range(int(g())): g()
            o['v'].append(pp)
        for _ in range(int(g())):
            t = g().split(); o['t'].append(tuple(map(int, t[:4])))
    toks = [l.strip() for l in raw[i1 + 1:] if l.strip() and not l.startswith(';')]; pos[0] = 0
    from make_sky_math import qrot
    insts = {}; order = []
    for _ in range(int(nxt())):
        oi = int(nxt()); name = nxt(); uid = int(nxt()); parent = int(nxt()); nxt()
        rot = list(map(float, nxt().split())); p = list(map(float, nxt().split())); sc = float(nxt())
        nxt(); nxt(); nxt()
        insts[uid] = (oi, parent, rot, p, sc); order.append(uid)
    def place(uid, v):
        while uid in insts and uid != -1:
            oi, parent, rot, p, sc = insts[uid]
            v = [a + b for a, b in zip(qrot(rot, [x * sc for x in v]), p)]; uid = parent
        return v
    acc = defaultdict(new)
    for uid in order:
        oi = insts[uid][0]
        if oi < 0: continue
        o = objs[oi]
        for m, a, b, c in o['t']:
            pts = [[x / 100 for x in place(uid, o['v'][k])] for k in (a, b, c)]
            tri_stats(acc, mats[m], pts)
    return acc


def show(title, acc):
    print('==', title)
    for k, s in sorted(acc.items(), key=lambda kv: -kv[1][0]):
        print(f'  {s[0]:5d} tris  up-area {s[1]:6.1f}  z {s[2]:.2f}..{s[3]:.2f}  x {s[4]:.1f}..{s[5]:.1f}  y {s[6]:.1f}..{s[7]:.1f}  {k}')


show('converted map ' + obj, read_obj(obj))
show('Reach source (kit ASS) ' + ass, read_ass(ass))


if len(sys.argv) > 9 and sys.argv[9] == '--missing':
    # Reach-source triangles in the box with no converted triangle centred within 3 cm: where they are
    import math
    def cents_obj(path):
        vs = []; out = []
        for line in open(path, encoding='utf-8', errors='replace'):
            if line.startswith('v '):
                x, y, z = map(float, line.split()[1:4]); vs.append([x, -z, y])
            elif line.startswith('f '):
                idx = [int(t.split('/')[0]) for t in line.split()[1:]]; pts = [vs[i - 1] for i in idx]
                for k in range(1, len(pts) - 1):
                    c = [(pts[0][j] + pts[k][j] + pts[k + 1][j]) / 3 for j in range(3)]
                    if inside(c): out.append(c)
        return out
    conv = cents_obj(obj)
    grid = defaultdict(list)
    for c in conv: grid[tuple(int(math.floor(v / 0.1)) for v in c)].append(c)
    def has(c):
        g = tuple(int(math.floor(v / 0.1)) for v in c)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for d in grid.get((g[0] + dx, g[1] + dy, g[2] + dz), []):
                        if sum((a - b) ** 2 for a, b in zip(c, d)) < 0.03 ** 2: return True
        return False
    MISS = defaultdict(list)
    _tri = tri_stats
    def tri_stats(acc, key, p):
        c = [sum(v[k] for v in p) / 3 for k in range(3)]
        if inside(c) and not has(c): MISS[key].append(c)
    read_ass(ass)
    print('== Reach triangles missing from the converted map')
    for k, cs in sorted(MISS.items(), key=lambda kv: -len(kv[1])):
        print(f'  {len(cs):5d} {k}: x {min(c[0] for c in cs):.2f}..{max(c[0] for c in cs):.2f} y {min(c[1] for c in cs):.2f}..{max(c[1] for c in cs):.2f} z {min(c[2] for c in cs):.2f}..{max(c[2] for c in cs):.2f}')
