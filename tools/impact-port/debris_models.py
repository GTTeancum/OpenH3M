r"""Void's floating space debris, part 1: its three particle models (Reach fx\particles\models\debris\generic_fragments_large,
_medium, _small), read from the ElDewrito package (ho2h3 objexport pmdf:, one OBJ object per fragment variant) and written as
H3EK source: one JMS per variant (JMS 8210, one node, units x100 as every H3EK JMS) in
data\levels\test\impact\debris\<model>\, then imported with the kit's own `tool import-particle-model <jmi>`.
Usage: debris_models.py [jmi style]"""
import os, subprocess, sys
from pathlib import Path
B = chr(92); wp = lambda *p: B.join(p)
R = Path(r'C:\Programming\GitHub\OpenH3M'); K = R / '.local' / 'h3ek-source'; SRC = R / '.local' / 'impact' / 'debris'
HO = R / '.local' / 'asset-tools' / 'temp' / 'ho2h3' / 'ho2h3.dll'
PAK = str(R / '.local' / 'reference' / 'eldewrito-reach-amp' / 'reach_advanced_multiplayer_v2.pak')
REL = wp('levels', 'test', 'impact', 'debris')
env = dict(os.environ); env['TEMP'] = env['TMP'] = str(K / 'temp')
MODELS = ['generic_fragments_large', 'generic_fragments_medium', 'generic_fragments_small']


def tool(*a):
    r = subprocess.run([str(K / 'tool.exe'), *a], cwd=K, env=env, stdin=subprocess.DEVNULL, capture_output=True, creationflags=0x08000000)
    out = (r.stdout + r.stderr).decode('latin-1'); (SRC / ('tool-' + a[0] + '.log')).write_text(out)
    print(a[0], a[1:], 'rc', r.returncode); return out


def jms(pos, nrm, uvs, tris, material):
    L = [';### VERSION ###', '8210', '', ';### NODES ###', '1', 'b_debris', '-1', '0.0\t0.0\t0.0\t1.0', '0.0\t0.0\t0.0',
         '', ';### MATERIALS ###', '1', material, material, '', ';### MARKERS ###', '0', '', ';### INSTANCE XREF PATHS ###', '0',
         '', ';### INSTANCE MARKERS ###', '0', '', ';### VERTICES ###', str(len(pos))]
    for p, n, u in zip(pos, nrm, uvs):
        L += ['%.6f\t%.6f\t%.6f' % p, '%.6f\t%.6f\t%.6f' % n, '1', '0', '1.0', '1', '%.6f\t%.6f' % u]
    L += ['', ';### TRIANGLES ###', str(len(tris))]
    for v in tris: L += ['0', '%d\t%d\t%d' % tuple(v)]
    for sec in ('SPHERES', 'BOXES', 'CAPSULES', 'CONVEX SHAPES', 'RAGDOLLS', 'HINGES', 'CAR_WHEEL', 'POINT_TO_POINT', 'PRISMATIC'):
        L += ['', ';### %s ###' % sec, '0']
    return '\n'.join(L + ['', ';### BOUNDING SPHERE ###', '0', ''])


for m in MODELS:
    obj = SRC / (m + '.obj')
    if not obj.exists():
        subprocess.run(['dotnet', str(HO), 'objexport', PAK, str(SRC), 'pmdf:' + wp('fx', 'particles', 'models', 'debris', m, m)], check=True, capture_output=True)
    P, N, U, variants, cur = [], [], [], [], None
    for line in obj.read_text().splitlines():
        p = line.split()
        if not p: continue
        if p[0] == 'v': x, y, z = map(float, p[1:4]); P.append((x * 100, -z * 100, y * 100))
        elif p[0] == 'vn': x, y, z = map(float, p[1:4]); N.append((x, -z, y))
        elif p[0] == 'vt': U.append((float(p[1]), float(p[2])))
        elif p[0] == 'o': cur = []; variants.append(cur)
        elif p[0] == 'f': cur.append([int(c.split('/')[0]) - 1 for c in p[1:4]])
    out = K / 'data' / 'levels' / 'test' / 'impact' / 'debris' / m
    names = []
    for i, tris in enumerate(variants):
        used = sorted({v for t in tris for v in t}); ix = {v: k for k, v in enumerate(used)}
        name = '%s_%d' % (m, i); names.append(name); (out / name / 'render').mkdir(parents=True, exist_ok=True)
        (out / name / 'render' / (name + '.jms')).write_text(jms([P[v] for v in used], [N[v] for v in used], [U[v] for v in used], [[ix[v] for v in t] for t in tris], m), encoding='utf-8')
    (out / (m + '.jmi')).write_text(chr(10).join(['8210', str(len(names))] + names) + chr(10))
    print(m, len(variants), 'variants', sum(map(len, variants)), 'triangles')

# The importer takes a JMI (version 8210, a count, then folder names beside the JMI, each holding render\*.jms) and
# writes one particle model named after the JMI, one variant per listed folder (found by trial 2026-12-04; undocumented). It requires each JMS material to name an
# existing shader; a particle model stores no material (the particle tag carries the real shader), so the names resolve to
# plain stand-in shaders (a copy of levels\shared\shaders\simple\grey.shader) in debris\shaders.
NL = chr(10)
sys.path.insert(0, str(R / '.local' / 'tombstone' / 'tagedit'))
import te
te.edit([{'op': 'copy', 'from': wp('levels', 'shared', 'shaders', 'simple', 'grey.shader'), 'to': wp(REL, 'shaders', m + '.shader'), 'overwrite': True} for m in MODELS])
for m in MODELS:
    out = tool('import-particle-model', wp(REL, m, m + '.jmi'))
    errs = sorted({l.strip() for l in out.replace(chr(13), NL).splitlines() if 'ERROR' in l or 'WARNING' in l})
    print(NL.join(errs) or 'no errors')
for m in MODELS: print(m, (K / 'tags' / REL / m / (m + '.particle_model')).exists())
