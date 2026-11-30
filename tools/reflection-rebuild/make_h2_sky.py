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
# Size: working Halo 3 skies here (Tombstone, Headlong: Halo 2 export x150, the sky tag's 'render model scale') end up
# about 8,000 units out. Ivory Tower's own export is already ~100x larger (dome up to 3,470 units), so x150 put it past
# Halo 3's far plane and the sky drew black (v14). x2.45 brings the dome to ~8,500 units like the others; its inner haze
# and cloud layers then lie ~145 units out. Unscaled (v5-v13), the haze (~59 units) hid the skyline and the view down.
SKY_SCALE = 2.45
# The skyline is level geometry in Halo 2 (fixed world places, 25-70 units from the building centre; its cloud sheet
# 22.6 units below, with holes where the buildings stand). A Halo 3 sky is drawn around the camera, so any uniform scale
# looks the same from the centre, but the order of the layers must stay Halo 2's: skyline and cloud sheet in front of
# the sky's own bowl (ivory_sky: a shallow cone from the horizon down to 462 units under the camera after SKY_SCALE,
# opaque - Halo 2's "fade to clouds" below the horizon). History: x1.8 (45-126 units, v15) none of it was drawn in
# game; x72 (2026-11-29 v1) it was drawn, but far below the bowl's surface, so the bowl cut the buildings off just
# under the horizon and the cloud sheet was never seen (user: "fade at the bottom to just clouds is nonexistent").
# x12: buildings 300-840 units, cloud sheet 271 under the camera, all above the bowl (370 down at the sheet's edge).
SKYLINE_SCALE = 1.3
# 2026-11-29 correction of the paragraph above: a Halo 3 sky is NOT drawn around the camera. It is scenery fixed in the
# world, and this model had been built around the world origin while Reflection's rooms are at about (-27,-178,246).
# So every earlier scale was seen from 246 units above the skyline's centre and 180 to one side: at x1.8 the towers
# were far below the windows (v15, "not drawn"); at x12/x72 the player looked down on their tops (user: "why are the
# buildings down so low?", Halo 2 shows them a little taller than the playable area). The whole model is now moved to
# Reflection's centre (REFLECTION_CENTRE; Halo 2's building centre maps onto it) and the skyline is near Halo 2's true
# size: x1.3 (Reflection's building is about 1.2x Ivory Tower's footprint), towers 32-91 units out, tops 36 above
# the centre, the cloud sheet 29 below it. With the model fixed in the world the view also shifts as the player moves,
# as in Halo 2.
REFLECTION_CENTRE = (-27.2, -178.0, 246.0)
# Fade of the buildings into the cloud floor (user 2026-11-29: "still needs the correct fade"; in Halo 2 the towers
# sink gradually into bright cloud, here they met the bowl at a hard edge). A stack of horizontal cloud-coloured sheets
# under the camera, each 9% opaque (fog_layer bitmap, soft-edged): the deeper a point on a tower, the more sheets lie
# between it and the eye. Depths in units (this file's coordinates are units x 100), radius beyond the farthest tower.
FOG_DEPTHS = [-10 - 3 * i for i in range(32)]; FOG_RADIUS = 400.0   # below the centre: 10 to 103 units down, past the towers' bases   # 12 sheets at 20% showed as steps on the towers
# Halo 2's sun (cyclotron.sky lights: direction yaw 150, pitch 40 degrees). Each skyline face takes the sun-facing or
# the shaded version of its material (bake_h2_prelit.py): Halo 2 lights these faces through its lightmap.
import math
SUN = (math.cos(math.radians(40)) * math.cos(math.radians(150)), math.cos(math.radians(40)) * math.sin(math.radians(150)), math.sin(math.radians(40)))
# Only Halo 2's own render-only skyline ('!(' materials) and its cloud sheet are taken. The dark-metal exterior slabs
# added on 2026-11-28 (not flagged render-only, 0-7 units below the building) hung in the air above the cloud floor
# with a hard bottom edge once the sky was drawn properly, so they are out again.
FAR_KEEP = (); FAR = 2500.0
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
    verts = [('\t'.join('%.6f' % (SKY_SCALE * float(c)) for c in p.split()), n, infl, uvs) for p, n, infl, uvs in sverts]
    tris = list(stris); taken = {}
    for oi, rot, p, sc in insts:
        if oi < 0 or not objs[oi]['t']: continue
        o = objs[oi]; remap = {}
        for m, a, b, c in o['t']:
            if not KEEP(mats[m]):
                # also the level's outer ground plane and dark-metal exterior building, outside the playable building only
                if not any(s in mats[m] for s in FAR_KEEP): continue
                vp0 = o['v'][a][0]
                w0 = [x + y - cc for x, y, cc in zip(qrot(rot, [vv * s for vv, s in zip(vp0, sc)]), p, CENTRE)]
                if (w0[0] ** 2 + w0[1] ** 2) ** 0.5 < FAR: continue
            nm = shader_name(mats[m])
            if 'cyclotron_clouds' not in nm:
                fn = [sum(qrot(rot, o['v'][k][1])[j] for k in (a, b, c)) for j in range(3)]
                ln = (fn[0] ** 2 + fn[1] ** 2 + fn[2] ** 2) ** 0.5 or 1.0
                nm += '_lit' if sum(x * y for x, y in zip(fn, SUN)) / ln > 0.15 else '_shade'
            if nm not in names: names.append(nm); slots.append('(%d) L5 sky %d' % (len(names), 10 + len(names)))
            out = []
            for k in (a, b, c):
                if k not in remap:
                    vp, vn, uv = o['v'][k]
                    w = [SKYLINE_SCALE * (x + y - cc) for x, y, cc in zip(qrot(rot, [vv * s for vv, s in zip(vp, sc)]), p, CENTRE)]
                    nn = qrot(rot, vn)
                    remap[k] = len(verts)
                    verts.append(('%.6f\t%.6f\t%.6f' % tuple(w), '%.6f\t%.6f\t%.6f' % tuple(nn), [('0', '1.0')], ['%.6f\t%.6f' % (uv[0], uv[1])]))
                out.append(remap[k])
            tris.append((names.index(nm), '%d\t%d\t%d' % tuple(out))); taken[nm] = taken.get(nm, 0) + 1
    fog = len(names); names.append('fog_layer'); slots.append('(%d) L5 sky %d' % (len(names), 10 + len(names)))
    for z in FOG_DEPTHS:
        base = len(verts); R = FOG_RADIUS * 100.0
        for (x, y, u, v) in ((-R, -R, 0, 0), (R, -R, 1, 0), (R, R, 1, 1), (-R, R, 0, 1)):
            verts.append(('%.6f	%.6f	%.6f' % (x, y, z * 100.0), '0.000000	0.000000	1.000000', [('0', '1.0')], ['%.6f	%.6f' % (u, v)]))
        tris.append((fog, '%d	%d	%d' % (base, base + 1, base + 2))); tris.append((fog, '%d	%d	%d' % (base, base + 2, base + 3)))
    taken['fog_layer'] = 2 * len(FOG_DEPTHS)
    # everything (Halo 2 sky layers, skyline, fade sheets) moves to Reflection's centre
    off = [c * 100.0 for c in REFLECTION_CENTRE]
    verts = [('	'.join('%.6f' % (float(c) + o) for c, o in zip(p.split(), off)), n, infl, uvs) for p, n, infl, uvs in verts]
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
