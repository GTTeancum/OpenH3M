"""Four-cube prototype for the "sealed maps in one void" question (user 2026-12-18: "Four basic cube maps, individual
variants of a big overall container, each with different colored lighting and a skybox texture on the top. Place them
fairly close, and light each one a different obvious color that could potentially leak into the next map").
Each cube is its own level section (BSP), written as its own ASS file and imported with the official `tool structure`
into one scenario, levels\\test\\quadcube\\quadcube:
  cube       16 x 16 units inside, 8 tall; walls and floor a stock Halo 3 white metal (Lockout's metal_wall_white_flat,
             copied as cube_wall), the top face sky (+sky0), so the sky shows overhead
  placement  2 x 2 grid, cube centres 19 units apart: 3 units of empty space between neighbouring walls
  light      one omni light 5 units up in each cube, in its own colour (red, green, blue, yellow), strength 300, its reach set to 25
             units, past the neighbouring cube, so a leak would show
Usage: make_level.py"""
import os, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\map-review\speed-review')
import ass_io
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\quadcube\tagedit')
import te
B = chr(92); wp = lambda *p: B.join(p)
R = Path(r'C:\Programming\GitHub\OpenH3M'); K = R / '.local' / 'h3ek-source'
U = 100.0                         # ASS units per world unit
SIZE, HEIGHT, PITCH, LIGHT_Z, REACH = 16.0, 8.0, 19.0, 5.0, 25.0
CUBES = {'a': ((-PITCH / 2, -PITCH / 2), (1, 0, 0)), 'b': ((PITCH / 2, -PITCH / 2), (0, 1, 0)),
         'c': ((-PITCH / 2, PITCH / 2), (0, 0, 1)), 'd': ((PITCH / 2, PITCH / 2), (1, 1, 0))}
# 2026-12-18: at Bungie's usual 10 (Guardian, Last Resort) nothing showed with the light 5 to 8 units from every surface;
# 300 reads clearly against Last Resort's sun
INTENSITY = {k: 300.0 for k in 'abcd'}   # 2026-12-18 test: 10 invisible, 100 clear in shade, 1,000 floods the room
LM = '"BM_LMRES 1.0000000000 1 0.0000000000 0.0000000000 0.0000000000 0 0.0000000000 0.0000000000 0.0000000000 0 0"'
HEADER = ['"BLENDER"', '"5.2"', '"quadcube"', '"OPENH3M"']


def inst(obj, name, uid, parent, pos=(0, 0, 0)):
    n = ass_io.Inst(); n.obj, n.name, n.uid, n.parent, n.flag = obj, '"%s"' % name, uid, parent, 0
    n.local = ([0.0, 0.0, 0.0, 1.0], [p * U for p in pos], 1.0); n.pivot = ([0.0, 0.0, 0.0, 1.0], [0.0, 0.0, 0.0], 1.0); n.bones = []
    return n


# Draw-count test (2026-12-18): each face of cube B is cut into a 40 x 40 grid (19,200 triangles, flat, looks the same;
# every face alike so the edges still meet, and under the 32,767 collision surfaces of one section), so the game's
# per-frame drawing count shows plainly whether cube B is drawn while the camera stands in another cube
FACE_GRID = {'b': 40}


def cube(cx, cy, grid=1):
    """Six inward-facing quads (12 triangles; each face as grid x grid quads); material 0 walls and floor, material 1 (sky)
    the top."""
    h = SIZE / 2
    x0, x1, y0, y1, z0, z1 = cx - h, cx + h, cy - h, cy + h, 0.0, HEIGHT
    faces = [  # corners in order, inward normal, material
        ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, 1), 0),    # floor
        ([(x0, y0, z1), (x0, y1, z1), (x1, y1, z1), (x1, y0, z1)], (0, 0, -1), 1),   # top: sky
        ([(x0, y0, z0), (x0, y0, z1), (x1, y0, z1), (x1, y0, z0)], (0, 1, 0), 0),    # south wall
        ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, -1, 0), 0),   # north wall
        ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (1, 0, 0), 0),    # west wall
        ([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], (-1, 0, 0), 0)]   # east wall
    o = ass_io.Mesh(); o.cls, o.xref_path, o.xref_name, o.raw = '"MESH"', '""', '""', None
    pos, nrm, uvs, tris = [], [], [], []
    if grid > 1:   # every face as grid x grid quads, same corner order and facing
        split = []
        for fc, fn, fm in faces:
            c0 = np.array(fc, float); ex, ey = (c0[1] - c0[0]) / grid, (c0[3] - c0[0]) / grid
            split += [([tuple(c0[0] + i * ex + j * ey), tuple(c0[0] + (i + 1) * ex + j * ey), tuple(c0[0] + (i + 1) * ex + (j + 1) * ey),
                        tuple(c0[0] + i * ex + (j + 1) * ey)], fn, fm) for i in range(grid) for j in range(grid)]
        faces = split
    for corners, n, m in faces:
        base = len(pos); n = np.array(n, float)
        c = np.array(corners, float)
        t = (c[1] - c[0]) / np.linalg.norm(c[1] - c[0]); b = np.cross(n, t)
        for p in c:
            pos.append(p * U); nrm.append(n)
            uvs.append(['%.6f\t%.6f\t0.0' % (np.dot(p, t) / 4.0, np.dot(p, b) / 4.0)])
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, bb, cc = (c[k] for k in tri)
            if np.dot(np.cross(bb - a, cc - a), n) < 0: tri = (tri[0], tri[2], tri[1])
            tris.append((m, base + tri[0], base + tri[1], base + tri[2]))
    o.pos, o.nrm = np.array(pos), np.array(nrm); o.col = np.zeros((len(pos), 3)); o.infl = [[] for _ in pos]; o.uvs = uvs; o.tris = tris
    return o


def light(colour, intensity):
    # as Bungie's omni lights (Guardian, Chill Out): round, near and far attenuation on, near bounds 0, hotspots -1 degree
    o = ass_io.Mesh(); o.cls, o.xref_path, o.xref_name = '"GENERIC_LIGHT"', '""', '""'
    f = ass_io.f
    o.raw = ['"OMNI_LGT"', '\t'.join(f(c) for c in colour), f(intensity), f(-1), f(-1), '1', f(0), f(0),
             '1', f(0), f(REACH * U), '1', f(-1)]
    return o


te.edit([{'op': 'copy', 'from': wp('levels', 'dlc', 'lockout', 'shaders', 'metal_wall_white_flat.shader'),
          'to': wp('levels', 'test', 'quadcube', 'shaders', 'cube_wall.shader'), 'overwrite': True}])
D = K / 'data' / 'levels' / 'test' / 'quadcube' / 'structure'; D.mkdir(parents=True, exist_ok=True)
env = dict(os.environ); env['TEMP'] = env['TMP'] = str(K / 'temp')
LOG = R / '.local' / 'quadcube'
for key, ((cx, cy), colour) in CUBES.items():
    mats = [['"cube_wall"', '""', ['"BM_FLAGS 0000000000000000000000"', LM]], ['"+sky0"', '""', []]]
    root = inst(-1, 'Scene Root', -1, -1)
    a = dict(header=HEADER, mats=mats, objs=[cube(cx, cy, FACE_GRID.get(key, 1)), light(colour, INTENSITY[key])],
             insts=[root, inst(0, 'cube_%s' % key, 1, 0), inst(1, 'light_%s' % key, 2, 0, (cx, cy, LIGHT_Z))])
    ass_io.write(str(D / ('quadcube_%s.ass' % key)), a)
    r = subprocess.run([str(K / 'tool.exe'), 'structure', wp('levels', 'test', 'quadcube', 'structure', 'quadcube_%s.ass' % key)],
                       cwd=K, env=env, stdin=subprocess.DEVNULL, capture_output=True, creationflags=0x08000000, timeout=3400)
    text = (r.stdout + r.stderr).decode('latin-1'); (LOG / ('structure_%s.log' % key)).write_text(text)
    print('structure', key, 'rc', r.returncode, [l for l in text.splitlines() if 'ERROR' in l or 'FATAL' in l or 'WARNING' in l][:8])
print(sorted(p.name for p in (K / 'tags' / 'levels' / 'test' / 'quadcube').glob('*')))
