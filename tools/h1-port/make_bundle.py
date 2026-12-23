"""Halo 1 bundle prototype (user 2026-12-18: "bundle Boarding Action, Prisoner, and Chiron TL-34 as variants. Each
retains the original Halo 1 aesthetics and lighting ... Base map selection is a 12 poly box with the minimum necessary").
One Halo 3 scenario, levels\\test\\h1bundle\\h1bundle, with five level sections (BSPs), each imported from its own ASS
file with the official `tool structure`, in this order (section index):
  0 base            the base map: a sealed 12-triangle box centred at BASE, 8 x 8 units inside and 4 tall, stock Halo 3 white metal
                    (Lockout's metal_wall_white_flat, copied as base_wall), evenly lit; only somewhere to spawn
  1 boardingaction  Halo 1 Boarding Action      (levels\\test\\boardingaction in the Halo CE Editing Kit)
  2 prisoner        Halo 1 Prisoner             (levels\\test\\prisoner)
  3 chiron          Chiron TL-35                (Ludus's open Chiron, h1cache.py; user 2026-12-22)
  4 chiron34        Halo 1 Chiron TL-34         (levels\\test\\putput), its own space (user 2026-12-22: "separate")
Each Halo 1 level is moved by its OFFSET so no two sections overlap (h1_level.py: Halo 1's own render triangles,
collision and lighting coordinates). Halo 1 levels are closed by Halo 1's own rules (the Halo 1 tool refuses an unsealed
level), so each section is sealed: Boarding Action's space is a closed sky box around both ships.
Usage: make_bundle.py [section ...]   (named sections only re-import; default all)"""
import os, subprocess, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\map-review\speed-review')
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\h1port\tagedit')
import ass_io, h1_level, h1cache, h1tags, te
h1cache.install(h1tags)
B = chr(92); wp = lambda *p: B.join(p)
R = Path(r'C:\Programming\GitHub\OpenH3M'); K = R / '.local' / 'h3ek-source'
LVL = 'h1bundle'
U = 100.0
# section -> (Halo 1 BSP tag, offset in world units)
MAPS = {'boardingaction': ('levels\\test\\boardingaction\\boardingaction', (0.0, 250.0, 0.0)),
        'prisoner': ('levels\\test\\prisoner\\prisoner', (60.0, -80.0, 0.0)),   # clear of Boarding Action's sky shell (y -37..520)
        'chiron': ('chiron_connected', (120.0, 20.0, 0.0)),   # TL-35 (h1cache.py)
        'chiron34': ('levels\\test\\putput\\putput', (120.0, 60.0, 0.0))}   # TL-34
BASE_COLOUR = .5   # carried light of the base box, as a Halo 1 lightmap value (0..1)
BOX, BOX_H = 8.0, 4.0   # base box inside size, height
# base box centre: clear of every map's extent on every axis (2026-12-18: at the origin, inside Boarding Action's x range,
# Boarding Action's bake also lit the base box's spawn markers and the converter refused the lighting)
BASE = (-150.0, -150.0)
D = K / 'data' / 'levels' / 'test' / LVL / 'structure'
LOG = R / '.local' / 'h1port' / 'work'


def inst(obj, name, uid, parent, pos=(0, 0, 0)):
    n = ass_io.Inst(); n.obj, n.name, n.uid, n.parent, n.flag = obj, '"%s"' % name, uid, parent, 0
    n.local = ([0.0, 0.0, 0.0, 1.0], [p * U for p in pos], 1.0); n.pivot = ([0.0, 0.0, 0.0, 1.0], [0.0, 0.0, 0.0], 1.0); n.bones = []
    return n


def base_box():
    h = BOX / 2
    x0, x1, y0, y1, z0, z1 = BASE[0] - h, BASE[0] + h, BASE[1] - h, BASE[1] + h, 0.0, BOX_H
    faces = [([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, 1)), ([(x0, y0, z1), (x0, y1, z1), (x1, y1, z1), (x1, y0, z1)], (0, 0, -1)),
             ([(x0, y0, z0), (x0, y0, z1), (x1, y0, z1), (x1, y0, z0)], (0, 1, 0)), ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, -1, 0)),
             ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (1, 0, 0)), ([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], (-1, 0, 0))]
    o = ass_io.Mesh(); o.cls, o.xref_path, o.xref_name, o.raw = '"MESH"', '""', '""', None
    pos, nrm, uvs, tris = [], [], [], []
    for corners, n in faces:
        base = len(pos); n = np.array(n, float); c = np.array(corners, float)
        t = (c[1] - c[0]) / np.linalg.norm(c[1] - c[0]); b = np.cross(n, t)
        for p in c:
            pos.append(p * U); nrm.append(n); uvs.append(['%.6f\t%.6f\t0.0' % (np.dot(p, t) / 4.0, np.dot(p, b) / 4.0)])
        for tri in ((0, 1, 2), (0, 2, 3)):
            a, bb, cc = (c[k] for k in tri)
            if np.dot(np.cross(bb - a, cc - a), n) < 0: tri = (tri[0], tri[2], tri[1])
            tris.append((0, base + tri[0], base + tri[1], base + tri[2]))
    o.pos, o.nrm = np.array(pos), np.array(nrm); o.col = np.zeros((len(pos), 3)); o.infl = [[] for _ in pos]; o.uvs = uvs; o.tris = tris
    # Lightmap (user 2026-12-22: a super cheap one for the starting box): with no light the bake makes a 4 x 4 pixel one;
    # the box's even light is carried in like the Halo 1 maps' (base_light.npz)
    tp = np.array(pos)[np.array(tris)[:, 1:]] / U; n = len(tp)
    np.savez_compressed(D / 'base_light.npz', pos=tp, nrm=np.array(nrm)[np.array(tris)[:, 1:]], uv=np.zeros((n, 3, 2)), page=np.full(n, -1), col=np.full((n, 3, 3), BASE_COLOUR))
    mats = [['"base_wall"', '""', [h1_level.flags(), h1_level.LM]]]
    a = dict(header=['"BLENDER"', '"5.2"', '"base"', '"OPENH3M"'], mats=mats, objs=[o],
             insts=[inst(-1, 'Scene Root', -1, -1), inst(0, 'base_box', 1, 0)])
    ass_io.write(str(D / 'base.ass'), a)
    print('base', len(tris), 'triangles')


if __name__ == '__main__':
    D.mkdir(parents=True, exist_ok=True)
    te.edit([{'op': 'copy', 'from': wp('levels', 'dlc', 'lockout', 'shaders', 'metal_wall_white_flat.shader'),
              'to': wp('levels', 'test', LVL, 'shaders', 'base_wall.shader'), 'overwrite': True}])
    base_box()
    only = sys.argv[1:]
    for name, (tag, off) in MAPS.items():
        if not only or name in only: h1_level.main(tag, name, *off, str(D))
    # Every section's whole extent (its sealed sky shell included) must stay clear of every other's: the game takes the
    # camera to be in whichever section contains it, and at (60, 0, 0) Prisoner sat inside Boarding Action's sky shell
    # and only that section's sky drew (2026-12-18).
    box = {}
    for name in ['base'] + list(MAPS):
        p = np.array(ass_io.read(str(D / (name + '.ass')))['objs'][0].pos) / U; box[name] = (p.min(0), p.max(0))
    for i, a in enumerate(box):
        for b in list(box)[i + 1:]:
            if np.all(box[a][0] < box[b][1]) and np.all(box[b][0] < box[a][1]):
                raise SystemExit('sections %s and %s overlap: %s %s' % (a, b, box[a], box[b]))
    env = dict(os.environ); env['TEMP'] = env['TMP'] = str(K / 'temp')
    for name in only or ['base'] + list(MAPS):
        r = subprocess.run([str(K / 'tool.exe'), 'structure', wp('levels', 'test', LVL, 'structure', name + '.ass')],
                           cwd=K, env=env, stdin=subprocess.DEVNULL, capture_output=True, creationflags=0x08000000, timeout=3400)
        text = (r.stdout + r.stderr).decode('latin-1'); (LOG / ('structure_%s.log' % name)).write_text(text)
        print('structure', name, 'rc', r.returncode, [l for l in text.splitlines() if 'ERROR' in l or 'FATAL' in l or 'WARNING' in l][:8])
    print(sorted(p.name for p in (K / 'tags' / 'levels' / 'test' / LVL).glob('*')))
