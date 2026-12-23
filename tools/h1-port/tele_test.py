"""Every teleporter of the Chiron TL-34 layout, as entrance and exit (user 2026-12-22: every shield tested).
  tele_test.py points <folder>   10 benchmark point files t0..t9.txt, 3 doors each: the player is put just in front of a shield
  tele_test.py check <runs folder> <prefix>   reads <prefix>0..9/runtime.log: where the player came out against the partner door"""
import json, math, re, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import alcove_widths, h1tags
OFF = np.array([120., 60., 0.])   # make_bundle.MAPS chiron34
s = h1tags.read('levels\\test\\putput\\putput.scenario')['Data']; near = lambda pts, p: min(pts, key=lambda c: np.linalg.norm(np.array(pts[c]) - p))
tele = {6: {}, 7: {}}
for f in s['netgame flags']:
    if f['type']['value'] in tele: tele[f['type']['value']][f['usage id']] = f['position']
pal = [q['name']['path'] for q in s['scenery palette']]
sh = [(np.array(q['position'], float) + OFF, math.radians(q['rotation'][0])) for q in s['scenery'] if 0 <= q['type'] < len(pal) and pal[q['type']].endswith('teleporter')]; ends = [(near(tele[6], p - OFF), near(tele[7], p - OFF)) for p, _ in sh]
partner = [next(j for j, e in enumerate(ends) if j != i and set(e) == set(ends[i])) for i in range(len(sh))]
out = alcove_widths.outward('chiron34', [(*p, y) for p, y in sh])
at = [p for p, _ in sh]
# Run r: channel 10 + r // 2 one way from its own end, a clear spot, then channel r there (placed) and back (walked: out of the
# trigger, then backwards into it). A player must stand clear of every teleporter before the next one works.
chan = sorted({tuple(sorted((i, partner[i]))) for i in range(30)}); runs = [(chan[10 + r // 2][r % 2], chan[r][0]) for r in range(10)]
CLEAR = '-150.0 -150.0 0.1 0.0'   # the base box
WALK = '152000:LSUP+600,154500:LSDOWN+1000'
if sys.argv[1] == 'points':
    def line(i, yaw):
        q = at[i] + np.array([math.cos(out[i]), math.sin(out[i]), 0]) * .12; return '%.3f %.3f %.3f %.4f' % (*q[:2], q[2] + .05, math.remainder(yaw, math.tau))
    for r, (a, b) in enumerate(runs): (Path(sys.argv[2]) / ('t%d.txt' % r)).write_text('\n'.join([line(a, out[partner[a]]), CLEAR, line(b, out[partner[b]])]) + '\n')
    print(WALK)
else:
    good = 0
    for r, (a, b) in enumerate(runs):
        log = Path(sys.argv[2]) / (sys.argv[3] + str(r)) / 'runtime.log'
        if not log.exists(): print('run', r, 'missing'); continue
        point, path = 0, []
        for l in log.read_text(errors='replace').splitlines():
            m = re.search(r'\[map-benchmark\] placed .*point=(\d)', l); point = int(m[1]) if m else point
            m = re.search(r'\[map-track\] .*player .*camera=([-\d.e]+),([-\d.e]+),([-\d.e]+)', l)
            if m: path.append((point, *map(float, m.groups())))
        P = np.array(path).reshape(-1, 4); close = lambda Q, j: (np.linalg.norm(Q[:, 1:3] - at[j][:2], axis=1) < .9) & (np.abs(Q[:, 3] - .7 - at[j][2]) < .7)
        A, L = P[P[:, 0] == 1], P[P[:, 0] == 3]; back = np.where(close(L, partner[b]))[0]
        res = [(a, partner[a], close(A, partner[a]).any()), (b, partner[b], len(back) > 0), (partner[b], b, len(back) > 0 and close(L[back[0]:], b).any())]
        for i, j, ok in res: good += bool(ok); print('door', i, '->', j, 'ok' if ok else 'FAILED')
        if not all(x[2] for x in res): print('   path', [tuple(x) for x in np.unique(L.round(1), axis=0)[:12]])
    print('worked', good, 'of 30')
