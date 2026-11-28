"""Reflection's sky from Halo 2 Ivory Tower (user 2026-11-28: replace Reach's outer city with Halo 2 Ivory Tower's
non-playable area, to cut split-screen cost and the backdrop glare).

Inputs (Halo 2 Editing Kit, official tool extracts):
  ivory_sky.jms   tool extract-render-data scenarios\\skies\\multi\\cyclotron\\cyclotron   (dome, haze, clouds, moon)
  cyclotron.ass   tool extract-structure-data scenarios\\multi\\cyclotron\\cyclotron      (the level; only its distant,
                  render-only skyline pieces are taken: materials flagged '!(' plus the cloud sheet)
Output: one JMS (version 8210, as Tombstone's sky) for the Halo 3 kit, levels\\test\\reflection\\sky\\render\\sky.jms.
The skyline is moved so Halo 2's building centre is the origin (a sky draws around the camera). Material names are the
shader names (levels\\test\\reflection\\sky\\shaders\\<name>.shader).
Usage: make_h2_sky.py"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
H2 = Path(r'C:\Programming\GitHub\OpenH3M\.local\h2ek-source\data\!extracted\cyclotron')
OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\data\levels\test\reflection\sky\render\sky.jms')
CENTRE = (-40.0, 570.0, 200.0)          # Halo 2 building centre, ASS units (bounds x -1450..1370, y -840..1975)
KEEP = lambda m: '!(' in m or 'cyclotron_clouds' in m


def shader_name(m):
    m = m.split(' lm:')[0].strip()
    if ' ' in m: m = m.split(' ', 1)[1]                    # collection prefix (cy, h, long, city)
    return re.sub(r'[!%#=@*()+\-?<>]', '', m).strip()


def read_ass(path):
    toks = [l.strip() for l in open(path, encoding='utf-8', errors='replace') if l.strip() and not l.startswith(';')]
    pos = [0]
    def nxt():
        pos[0] += 1; return toks[pos[0] - 1]
    for _ in range(5): nxt()
    mats = []
    for _ in range(int(nxt())): mats.append(nxt().strip('"')); nxt()
    objs = []
    for _ in range(int(nxt())):
        kind = nxt().strip('"'); nxt(); nxt(); o = dict(v=[], t=[])
        if kind == 'MESH':
            for _ in range(int(nxt())):
                p = list(map(float, nxt().split())); n = list(map(float, nxt().split())); uv = [0.0, 0.0]
                for _ in range(int(nxt())): nxt()
                for k in range(int(nxt())):
                    u = list(map(float, nxt().split()))
                    if k == 0: uv = u[:2]
                o['v'].append((p, n, uv))
            for _ in range(int(nxt())):
                m = int(nxt()); o['t'].append((m, int(nxt()), int(nxt()), int(nxt())))
        else: nxt(); nxt()
        objs.append(o)
    insts = []
    for _ in range(int(nxt())):
        oi = int(nxt()); nxt(); nxt(); nxt(); nxt()
        rot = list(map(float, nxt().split())); p = list(map(float, nxt().split())); sc = list(map(float, nxt().split()))
        nxt(); nxt(); nxt(); insts.append((oi, rot, p, sc))
    return mats, objs, insts


def qrot(q, v):
    x, y, z, w = q; vx, vy, vz = v
    tx = 2 * (y * vz - z * vy); ty = 2 * (z * vx - x * vz); tz = 2 * (x * vy - y * vx)
    return [vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx)]


def read_jms(path):
    """The Halo 2 sky JMS split into its sections (kept verbatim) plus parsed materials, vertices and triangles."""
    lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
    data = [l for l in lines if l.strip() and not l.startswith(';')]
    i = 0
    def nxt():
        nonlocal i; i += 1; return data[i - 1].strip()
    version = nxt(); nodes = []
    for _ in range(int(nxt())): nodes.append([nxt(), nxt(), nxt(), nxt()])
    mats = []
    for _ in range(int(nxt())): mats.append([nxt(), nxt()])
    for _ in range(int(nxt())): [nxt() for _ in range(5)]          # markers
    for _ in range(int(nxt())): nxt(); nxt()                         # xref paths
    for _ in range(int(nxt())): [nxt() for _ in range(5)]          # xref markers
    verts = []
    for _ in range(int(nxt())):
        p = nxt(); n = nxt(); infl = [(nxt(), nxt()) for _ in range(int(nxt()))]; uvs = [nxt() for _ in range(int(nxt()))]
        verts.append((p, n, infl, uvs))
    tris = []
    for _ in range(int(nxt())): tris.append((int(nxt()), nxt()))
    return version, nodes, mats, verts, tris


def main():
    version, nodes, smats, sverts, stris = read_jms(H2 / 'render' / 'ivory_sky.jms')
    mats, objs, insts = read_ass(H2 / 'structure' / 'cyclotron.ass')
    names = [m[0] for m in smats]; slots = [m[1] for m in smats]
    verts = list(sverts); tris = list(stris); taken = {}
    for oi, rot, p, sc in insts:
        if oi < 0 or not objs[oi]['t']: continue
        o = objs[oi]; remap = {}
        for m, a, b, c in o['t']:
            if not KEEP(mats[m]): continue
            nm = shader_name(mats[m])
            if nm not in names: names.append(nm); slots.append('(%d) L5 sky %d' % (len(names), 10 + len(names)))
            out = []
            for k in (a, b, c):
                if k not in remap:
                    vp, vn, uv = o['v'][k]
                    w = [x + y - cc for x, y, cc in zip(qrot(rot, [vv * s for vv, s in zip(vp, sc)]), p, CENTRE)]
                    nn = qrot(rot, vn)
                    remap[k] = len(verts)
                    verts.append(('%.6f\t%.6f\t%.6f' % tuple(w), '%.6f\t%.6f\t%.6f' % tuple(nn), [('0', '1.0')], ['%.6f\t%.6f' % (uv[0], uv[1])]))
                out.append(remap[k])
            tris.append((names.index(nm), '%d\t%d\t%d' % tuple(out))); taken[nm] = taken.get(nm, 0) + 1
    L = [';### VERSION ###', version, '', ';### NODES ###', str(len(nodes))]
    for n in nodes: L += n
    L += ['', ';### MATERIALS ###', str(len(names))]
    for n, s in zip(names, slots): L += [n, s]
    L += ['', ';### MARKERS ###', '0', '', ';### INSTANCE XREF PATHS ###', '0', '', ';### INSTANCE MARKERS ###', '0', '',
          ';### VERTICES ###', str(len(verts))]
    for p, n, infl, uvs in verts:
        L += [p, n, str(len(infl))]
        for a, b in infl: L += [a, b]
        L += [str(len(uvs))] + uvs
    L += ['', ';### TRIANGLES ###', str(len(tris))]
    for m, v in tris: L += [str(m), v]
    for sec in ('SPHERES', 'BOXES', 'CAPSULES', 'CONVEX SHAPES', 'RAGDOLLS', 'HINGES', 'CAR_WHEEL', 'POINT_TO_POINT', 'PRISMATIC'):
        L += ['', ';### %s ###' % sec, '0']
    L += ['', ';### BOUNDING SPHERE ###', '0', '']
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text('\n'.join(L), encoding='utf-8')
    print('sky triangles', len(stris), '+ skyline', sum(taken.values()), taken, '->', OUT)
    print('materials', names)


main()
