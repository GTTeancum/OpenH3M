"""Impact's level geometry for the H3EK (user 2026-12-04: "The world geometry itself can go"): no Impact structure at all,
only what a Halo 3 level needs around a Forge canvas.
  sky shell   Awash's sky box (structure_collision.001 in .local\\awash\\awash.ass: 36 triangles, material +sky0,
              about 5,600 x 5,600 units, -547 to +887), unchanged: it bounds the level, and the sky draws through it
  catch floor Awash's flat floor plane (same footprint) at FLOOR_Z, collision only and invisible (material
              impact_floor): dropped Forge objects come to rest on it; players are killed above it (kill volume,
              gameplay.py)
  fixed objects' collision (2026-12-12) Impact's two asteroids and mining facility are render-only scenery placed at their
              Halo 4 positions (asteroids.py, scenario.py); their collision meshes (asteroids.py's collision JMS, object
              space, origin at the object's centre) are added here at those positions, collision only and invisible
              (material impact_floor), so players stand on level geometry (as object collision they crashed the game;
              asteroids.py, LEVEL)
Written with tools\\map-review\\speed-review\\ass_io.py to data\\levels\\test\\impact\\structure\\impact.ass, then the
official `tool structure` builds the BSP (and the scenario, the first time).
Usage: make_level.py"""
import copy, json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\map-review\speed-review')
import ass_io
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92); wp = lambda *p: B.join(p)
R = Path(r'C:\Programming\GitHub\OpenH3M'); K = R / '.local' / 'h3ek-source'
FLOOR_Z = -100.0   # world units; the grid's top is at 0 (forge_palette.py)
a = ass_io.read(str(R / '.local' / 'awash' / 'awash.ass'))
by = {n.name.strip('"'): n for n in a['insts']}
shell, floor = by['structure_collision.001'], by['water_bottomplaneshape']
so, fo = copy.deepcopy(a['objs'][shell.obj]), copy.deepcopy(a['objs'][floor.obj])
LM = '"BM_LMRES 1.0000000000 1 0.0000000000 0.0000000000 0.0000000000 0 0.0000000000 0.0000000000 0.0000000000 0 0"'
mats = [['"+sky0"', '""', []], ['"impact_floor"', '""', ['"BM_FLAGS 0000100000000000000000"', LM]]]   # collision only
so.tris = [(0, *t[1:]) for t in so.tris]
fo.tris = [(1, *t[1:]) for t in fo.tris]
fo.pos = fo.pos.copy()
M = ass_io.matrix(floor.local)
z_now = (M[:3, :3] @ fo.pos.T).T[:, 2].mean() + M[2, 3]
root = copy.deepcopy(a['insts'][0])
si, fi = copy.deepcopy(shell), copy.deepcopy(floor)
si.obj, si.uid, si.parent, si.name = 0, 1, 0, '"impact_sky_shell"'
fi.obj, fi.uid, fi.parent, fi.name = 1, 2, 0, '"impact_catch_floor"'
q, p, s = fi.local; fi.local = (q, [p[0], p[1], p[2] + (FLOOR_Z * 100 - z_now)], s)
# Halo 3's light baker refuses a structure with no visible surface ("LIGHTMAPPER FAILED: there is no mesh in the
# structure!"): one render-only square, 1 unit across, at BAKE_Z (540 units under the grid, below the kill volume and the
# catch floor, sub-pixel from the play space)
BAKE_Z = -540.0
import numpy as np
# 2026-12-11: the level's one cluster takes its bounds from the render geometry alone, and objects placed outside those
# bounds were never created (asteroid tests: nothing beyond about 80 units from the centre drew or collided). So the
# stub is one square at BAKE_Z plus a 1-unit square in each of the sky box's eight inner corners (2,700 units out:
# far below one pixel), which stretch the cluster over the whole box.
CORNERS = [(0, 0, 0)] + [(x, y, z) for x in (-2700, 2700) for y in (-2700, 2700) for z in (0, 1400)]   # z relative to BAKE_Z
bo = copy.deepcopy(fo)
quad = np.array([[-50, -50, 0], [50, -50, 0], [50, 50, 0], [-50, 50, 0]], float)
bo.pos = np.concatenate([quad + np.array(c, float) * 100 for c in CORNERS])
n = len(bo.pos); bo.nrm = np.array([[0, 0, 1.0]] * n); bo.col = np.zeros((n, 3)); bo.infl = [[] for _ in range(n)]
bo.uvs = [['0.0	0.0	0.0'], ['1.0	0.0	0.0'], ['1.0	1.0	0.0'], ['0.0	1.0	0.0']] * len(CORNERS)
bo.tris = [t for k in range(len(CORNERS)) for t in ((2, 4 * k, 4 * k + 1, 4 * k + 2), (2, 4 * k, 4 * k + 2, 4 * k + 3))]
mats.append(['"impact_floor"', '""', ['"BM_FLAGS 0001000000000000000000"', LM]])   # render only
bi = copy.deepcopy(fi); bi.obj, bi.uid, bi.name = 2, 3, '"impact_bake_stub"'
bi.local = ([0.0, 0.0, 0.0, 1.0], [0.0, 0.0, BAKE_Z * 100], 1.0); bi.pivot = ([0.0, 0.0, 0.0, 1.0], [0.0, 0.0, 0.0], 1.0)
objs, insts = [so, fo, bo], [root, si, fi, bi]
OBJ_DATA = K / 'data' / 'levels' / 'test' / 'impact' / 'objects'


def read_jms(path):   # vertices and triangles of a version 8213 JMS with no markers or instances
    L = [l.split(';')[0].strip() for l in open(path, encoding='utf-8', errors='replace')]
    L = [l for l in L if l]; i = 1
    n = int(L[i]); i += 1 + n * 4          # nodes
    n = int(L[i]); i += 1 + n * 2          # materials
    for _ in range(3):                     # markers, instance xrefs, instance markers
        assert int(L[i]) == 0, path; i += 1
    nv = int(L[i]); i += 1; V = []
    for _ in range(nv):
        V.append([float(x) for x in L[i].split()]); i += 2
        i += 1 + int(L[i]) * 2             # node weights
        i += 1 + int(L[i])                 # texture coordinates
        i += 1                             # colour
    nt = int(L[i]); i += 1; T = []
    for _ in range(nt):
        T.append([int(x) for x in L[i + 1].split()]); i += 2
    return np.array(V), T


for name in ('asteroid_second',):   # the main asteroid and its facility: out, user 2026-12-22
    info = json.loads((R / '.local' / 'impact' / 'objects' / (name + '.json')).read_text())
    V, T = read_jms(next((OBJ_DATA / name / 'collision').glob('*.[Jj][Mm][Ss]')))
    co = copy.deepcopy(fo)
    co.pos = V + np.array(info['centre_world_units']) * 100
    n = len(co.pos); co.nrm = np.array([[0, 0, 1.0]] * n); co.col = np.zeros((n, 3)); co.infl = [[] for _ in range(n)]
    co.uvs = [['0.0	0.0	0.0']] * n
    co.tris = [(1, *t) for t in T]
    ci = copy.deepcopy(fi); ci.obj, ci.uid, ci.name = len(objs), len(insts) + 1, '"impact_%s_collision"' % name
    ci.local = ([0.0, 0.0, 0.0, 1.0], [0.0, 0.0, 0.0], 1.0); ci.pivot = ([0.0, 0.0, 0.0, 1.0], [0.0, 0.0, 0.0], 1.0)
    objs.append(co); insts.append(ci)
    print('collision', name, len(T), 'triangles at', info['centre_world_units'])
out = dict(header=a['header'], mats=mats, objs=objs, insts=insts)
D = K / 'data' / 'levels' / 'test' / 'impact' / 'structure'; D.mkdir(parents=True, exist_ok=True)
ass_io.write(str(D / 'impact.ass'), out)
# the collision-only floor's material still names a shader: a copy of Awash's (never drawn)
te.edit([{'op': 'copy', 'from': wp('levels', 'test', 'awash', 'shaders', 'awash_seafloor.shader'),
          'to': wp('levels', 'test', 'impact', 'shaders', 'impact_floor.shader'), 'overwrite': True}])
env = dict(os.environ); env['TEMP'] = env['TMP'] = str(K / 'temp')
r = subprocess.run([str(K / 'tool.exe'), 'structure', wp('levels', 'test', 'impact', 'structure', 'impact.ass')], cwd=K, env=env,
                   stdin=subprocess.DEVNULL, capture_output=True, creationflags=0x08000000, timeout=3400)
text = (r.stdout + r.stderr).decode('latin-1'); (R / '.local' / 'impact' / 'structure.log').write_text(text)
print('structure rc', r.returncode, [l for l in text.splitlines() if 'ERROR' in l or 'FATAL' in l][:8])
print(sorted(p.name for p in (K / 'tags' / 'levels' / 'test' / 'impact').glob('*')))
