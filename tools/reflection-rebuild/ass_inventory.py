"""Read-only inventory of a version-1 ASS (Halo 2 tool extract-structure-data): per instance its object's vertex and
triangle counts and world bounds; per material the triangle count and world bounds. Units are the file's (Max units,
world units x 100). Usage: ass_inventory.py <file.ass> [out.json]"""
import json, sys


def read(path):
    toks = [l.strip() for l in open(path, encoding='utf-8', errors='replace') if l.strip() and not l.startswith(';')]
    pos = [0]
    def nxt():
        pos[0] += 1; return toks[pos[0] - 1]
    for _ in range(5): nxt()                          # version, "MAX", version, user, machine
    mats = []
    for _ in range(int(nxt())):
        mats.append(nxt().strip('"')); nxt()
    objs = []
    for _ in range(int(nxt())):
        kind = nxt().strip('"'); nxt(); nxt()
        o = dict(kind=kind, verts=[], tris=[])
        if kind == 'MESH':
            for _ in range(int(nxt())):
                p = list(map(float, nxt().split())); nxt()
                for _ in range(int(nxt())): nxt()      # node influences
                for _ in range(int(nxt())): nxt()      # uv sets
                o['verts'].append(p)
            for _ in range(int(nxt())):
                m = int(nxt()); o['tris'].append((m, [int(nxt()), int(nxt()), int(nxt())]))
        else:
            nxt(); nxt()                               # primitive: material, dimensions
        objs.append(o)
    insts = []
    for _ in range(int(nxt())):
        oi = int(nxt()); name = nxt().strip('"'); nxt(); parent = int(nxt()); nxt()
        rot = list(map(float, nxt().split())); p = list(map(float, nxt().split())); sc = list(map(float, nxt().split()))
        nxt(); nxt(); nxt()
        insts.append(dict(object=oi, name=name, parent=parent, rot=rot, pos=p, scale=sc))
    return mats, objs, insts


def qrot(q, v):
    x, y, z, w = q; vx, vy, vz = v
    tx = 2 * (y * vz - z * vy); ty = 2 * (z * vx - x * vz); tz = 2 * (x * vy - y * vx)
    return [vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx)]


def main():
    mats, objs, insts = read(sys.argv[1])
    per = {}; rows = []
    for ii, ins in enumerate(insts):
        if ins['object'] < 0: continue
        o = objs[ins['object']]
        if not o['verts']: continue
        W = [[a + b for a, b in zip(qrot(ins['rot'], [c * s for c, s in zip(v, ins['scale'])]), ins['pos'])] for v in o['verts']]
        lo = [min(w[a] for w in W) for a in range(3)]; hi = [max(w[a] for w in W) for a in range(3)]
        rows.append(dict(instance=ii, name=ins['name'], parent=ins['parent'], verts=len(W), tris=len(o['tris']), lo=[round(x) for x in lo], hi=[round(x) for x in hi],
                         mats=sorted({mats[m] for m, _ in o['tris']})))
        for m, v in o['tris']:
            d = per.setdefault(m, dict(tris=0, lo=[1e18] * 3, hi=[-1e18] * 3))
            d['tris'] += 1
            for k in v:
                for a in range(3): d['lo'][a] = min(d['lo'][a], W[k][a]); d['hi'][a] = max(d['hi'][a], W[k][a])
    out = dict(materials=mats, instances=rows,
               by_material=[dict(material=mats[m], tris=d['tris'], lo=[round(x) for x in d['lo']], hi=[round(x) for x in d['hi']]) for m, d in sorted(per.items(), key=lambda kv: -kv[1]['tris'])])
    if len(sys.argv) > 2: json.dump(out, open(sys.argv[2], 'w'), indent=1)
    print(len(mats), 'materials,', len(objs), 'objects,', len(insts), 'instances,', sum(r['tris'] for r in rows), 'triangles')
    for r in sorted(rows, key=lambda r: -r['tris'])[:25]: print('inst %3d %-34s tris %6d  %s .. %s' % (r['instance'], r['name'][:34], r['tris'], r['lo'], r['hi']))
    print('--- by material')
    for r in out['by_material']: print('%6d %-44s %s .. %s' % (r['tris'], r['material'][:44], r['lo'], r['hi']))


main()
