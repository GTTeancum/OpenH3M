"""Void's sky, read from the ElDewrito package Void was converted from (user 2026-12-04: Impact "reuse Void's skybox").
Void's sky is ElDewrito's levels\\multi\\void\\void\\void\\sky_void render model (8,555 triangles, 22 materials: Reach
M45 sky_corvette shaders, ElDewrito's space_void, sky_wafer's large_moon_mask and a plain white). Writes, into
.local\\impact\\sky:
  sky_void.obj / sky_void.nodes.txt   geometry (ho2h3 objexport mode:, Z-up -> OBJ Y-up)
  anim.txt                            each source shader's template, constants, textures and animated parameters
                                      (ho2h3 animprobe: the values TagTool reads for conversion)
  shaders.json                        the 22 materials parsed from anim.txt (only the ones the model uses)
  dds\\<texture>.dds                  each texture the 22 materials use (ho2h3 bitmprobe, first image)
Usage: sky_source.py"""
import json, re, subprocess
from pathlib import Path
B = chr(92)
R = Path(r'C:\Programming\GitHub\OpenH3M')
HO = R / '.local' / 'asset-tools' / 'temp' / 'ho2h3' / 'ho2h3.dll'
PAK = str(R / '.local' / 'reference' / 'eldewrito-reach-amp' / 'reach_advanced_multiplayer_v2.pak')
OUT = R / '.local' / 'impact' / 'sky'; OUT.mkdir(parents=True, exist_ok=True)
MODEL = B.join(['levels', 'multi', 'void', 'void', 'void', 'sky_void'])


def ho(*a, out=None):
    r = subprocess.run(['dotnet', str(HO), *a], capture_output=True, text=True, errors='replace')
    if out: Path(out).write_text(r.stdout, encoding='utf-8')
    return r.stdout


print(ho('objexport', PAK, str(OUT), 'mode:' + MODEL).strip()[-200:])
used = sorted({l.split(None, 1)[1].strip().replace('/', B) for l in (OUT / 'sky_void.obj').read_text().splitlines() if l.startswith('usemtl ')})
text = ''
for f in sorted({u.rsplit(B, 1)[0] for u in used}):
    text += ho('animprobe', PAK, f + B)
(OUT / 'anim.txt').write_text(text, encoding='utf-8')
shaders, cur = {}, None
for line in text.splitlines():
    if line.startswith('== '):
        name = line.split()[1].rsplit('.', 1)[0]
        cur = shaders[name] = {'template': line.split()[3].split(B)[-1], 'tex': {}, 'real': {}, 'anim': []} if name in used else None
    elif cur is None: continue
    elif line.startswith('  tex '):
        k, v = line[6:].split(' = '); cur['tex'][k] = v.strip()
    elif line.startswith('  real '):
        k, v = line[7:].split(' = '); cur['real'][k] = [float(x) for x in v.split()]
    else:
        m = re.match(r'  (\S+) Real function \d+ (\S+) input .* period (\S+) data ([0-9A-F]*)', line)
        if m: cur['anim'].append({'param': m[1], 'type': m[2], 'period': float(m[3]), 'data': m[4]})
shaders = {k: v for k, v in shaders.items() if v}
missing = [u for u in used if u not in shaders]
(OUT / 'shaders.json').write_text(json.dumps(shaders, indent=1), encoding='utf-8')
textures = sorted({t for s in shaders.values() for t in s['tex'].values()})
(OUT / 'dds').mkdir(exist_ok=True)
for t in textures:
    # one folder per texture (the probe matches by substring and names files by their last path part: sky_corvette and
    # sky_orbit both have a sun_flare and a reach_planet_edge_glow)
    probe = ho('bitmprobe', PAK, t, str(OUT / 'dds' / t.replace(B, '_')))
    print(probe.strip().splitlines()[:2])
print(len(shaders), 'shaders;', len(textures), 'textures; not in package:', missing)
