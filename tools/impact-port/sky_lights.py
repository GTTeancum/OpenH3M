r"""Sky lights for Impact's sky render model = Void's (user 2026-12-04: Impact looks as Void). Halo 3 bakes a level's sun and
sky light from its sky render model's 'sky lights' block, and lights objects from the render model's default lightprobe
(16 spherical-harmonic coefficients per colour); `tool render` writes a generic placeholder probe, so both are written after
every `tool render`. Source: Void's sky render model in its converted map (levels\multi\void\void\void\sky_void, ho2h3
fielddump: LightgenLights direction / radiant intensity / magnitude = the kit's direction / intensity / solid angle, checked
one to one on Last Resort's own sky; SHRed/SHGreen/SHBlue = default lightprobe r/g/b).
Usage: sky_lights.py"""
import os, re, subprocess, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92)
R = r'C:\Programming\GitHub\OpenH3M'
TAG = B.join(['levels', 'test', 'impact', 'sky', 'sky.render_model'])
DUMP = R + r'\.local\impact\void-lighting\sky_rm.txt'
if not os.path.exists(DUMP):
    r = subprocess.run(['dotnet', R + r'\.local\asset-tools\temp\ho2h3\ho2h3.dll', 'fielddump', R + r'\.local\ho2h3out\void.map',
                        'mode', B.join(['levels', 'multi', 'void', 'void', 'void', 'sky_void']), '300'], capture_output=True, text=True)
    open(DUMP, 'w', encoding='utf-8').write(r.stdout)
txt = open(DUMP, encoding='utf-8').read()
n = int(re.search(r'^/LightgenLights count (\d+)', txt, re.M).group(1))
nums = lambda s: ','.join(re.findall(r':\s*(-?[\d.E+-]+)', s))
lights = {}
for m in re.finditer(r'^/LightgenLights\[(\d+)\]/(Direction|RadiantIntensity|Magnitude) = (.*)$', txt, re.M):
    k = {'Direction': 'direction', 'RadiantIntensity': 'intensity', 'Magnitude': 'solid angle'}[m.group(2)]
    lights.setdefault(int(m.group(1)), {})[k] = m.group(3) if k == 'solid angle' else nums(m.group(3))
assert len(lights) == n and all(len(v) == 3 for v in lights.values()), 'sky light list incomplete (raise fielddump max items)'
probe = {}
for m in re.finditer(r'^/SH(Red|Green|Blue)\[(\d+)\] = (.*)$', txt, re.M):
    probe['Array:default lightprobe %s[%s]/coefficient' % (m.group(1)[0].lower(), m.group(2))] = m.group(3)
assert len(probe) == 48, 'lightprobe incomplete'
ops = [{'op': 'clear', 'tag': TAG, 'block': 'Block:sky lights'}, {'op': 'add', 'tag': TAG, 'block': 'Block:sky lights', 'count': n}]
for i in sorted(lights):
    ops += [{'op': 'set', 'tag': TAG, 'field': 'Block:sky lights[%d]/%s' % (i, k), 'value': v} for k, v in lights[i].items()]
# Object fill light (default lightprobe): not Void's. User 2026-12-11: "Impacted needs a brighter lighting sweep. Compare
# against Relay in Halo 4 screenshots ... matching brightness/color tone is important. Find a good mix of light and shadow
# color. I don't think we should have that harsh of contrast". Void's probe (flat, green-leaning, about a tenth of a stock
# map's) left Relay dark and olive. Built instead from a fill colour and one light (set_default_lightprobe.probe), chosen
# by in-game trials against Halo 4's Relay (near-white light, cool blue-grey shadows; Halo 4's own authored probe for the
# map is near-white with shadowed sides kept at 30% of direct): tools\impact-port\README.md, lighting sweep.
sys.path.insert(0, R + r'\tools\warlock-conversion\snapshot\tools')
from set_default_lightprobe import probe as make_probe
FILL, LIGHT, DIRECTION = (0.15, 0.22, 0.35), (0.28, 0.30, 0.32), (-0.5, 0.25, 0.83)
for c, channel in zip('rgb', make_probe(FILL, LIGHT, DIRECTION)):
    for i, v in enumerate(channel):
        probe['Array:default lightprobe %s[%d]/coefficient' % (c, i)] = repr(v)
ops += [{'op': 'set', 'tag': TAG, 'field': f, 'value': v} for f, v in probe.items()]
te.edit(ops)
print('sky lights copied from Void:', n, '; default lightprobe built from fill/light:', len(probe), 'coefficients')
