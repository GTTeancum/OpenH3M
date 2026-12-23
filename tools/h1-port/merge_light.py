"""Merge h1_level.py lighting files (world positions, already moved) into one npz for the converter's --h2-lightmap.
Pages are renumbered so each level keeps its own. Usage: merge_light.py <out.npz> <in.npz>...
Per-map brightness (LEVEL_GAIN, linear, applied as page^2.2 is: page x gain^(1/2.2), kept as float so nothing clips): with the
bundle's one fixed camera exposure (cfx.py, user 2026-12-19) each map keeps the brightness it settled at under Last Resort's
auto exposure: bright white Chiron had settled about 2 stops lower than dim Boarding Action and Prisoner."""
import sys
import numpy as np
out, ins = sys.argv[1], sys.argv[2:]
import os
LEVEL_GAIN = {'boardingaction': 1.6, 'prisoner': 1.4, 'chiron': 0.6, 'chiron34': 0.6}
# TL-35's hallways are near black (0.02 of full light) beside rooms at 0.4 and up; TL-34, whose teleporters lit its doorways, is
# even. Shadows lifted by this power, full light unchanged (2026-12-22; brightness fixes authorized, AGENTS.md)
LEVEL_POWER = {'chiron': 0.55}
P, N, UV, PG, C, O, pages, base = [], [], [], [], [], [], {}, 0
for f in ins:
    d = np.load(f); keys = sorted(int(k[6:]) for k in d.files if k.startswith('pages_'))
    remap = {k: base+i for i, k in enumerate(keys)}
    g = LEVEL_GAIN.get(os.path.basename(f).replace('_light.npz', ''), 1.0) ** (1 / 2.2)
    w = LEVEL_POWER.get(os.path.basename(f).replace('_light.npz', ''), 1.0)
    for k in keys: pages[f'pages_{remap[k]}'] = (d[f'pages_{k}'].astype(np.float32) / 255) ** w * 255 * g
    P.append(d['pos']); N.append(d['nrm']); UV.append(d['uv']); C.append(d['col']); O.append(d['over'] if 'over' in d.files else np.zeros(len(d['pos']), bool))
    PG.append(np.array([remap[int(k)] if k >= 0 else -1 for k in d['page']])); base += len(keys)
np.savez_compressed(out, pos=np.concatenate(P), nrm=np.concatenate(N), uv=np.concatenate(UV), page=np.concatenate(PG),
                    col=np.concatenate(C), over=np.concatenate(O), **pages)
print('triangles', sum(len(p) for p in P), 'pages', base)
