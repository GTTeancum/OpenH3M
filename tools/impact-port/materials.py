"""Materials and textures of Impact's converted pieces: each material the exported pieces name (.local\\impact\\objects\\*.json)
is found in the packed H4EK's file list and extracted (read only) into the minimal kit copy, inventoried with the Awash
route's material_inventory.py (AWASH_WORK=.local\\impact), and the bitmaps those materials use are extracted too
(make_pieces.py exports them to TGA with the kit's own tool).
Usage: materials.py"""
import json, os, subprocess, sys
from pathlib import Path
B = chr(92)
R = Path(r'C:\Programming\GitHub\OpenH3M'); W = R / '.local' / 'impact'; KIT = R / '.local' / 'forge-compare' / 'H4EK'
ARCH = r'Z:\SteamLibrary\steamapps\common\H4EK\H4EK.7z'; SEVEN = r'C:\Program Files\7-Zip\7z.exe'
listing = [l.split()[-1] for l in (W / 'h4ek-list.txt').read_text(errors='replace').splitlines() if l.strip()]
by_stem = {}
for p in listing:
    if p.lower().endswith('.material'): by_stem.setdefault(p.rsplit(B, 1)[-1][:-9].lower(), []).append(p)
mats = sorted({m for f in (W / 'objects').glob('*.json') for m in json.loads(f.read_text())['materials'] if not m.endswith('_unshaded')})
want, missing = [], []
for m in mats:
    c = by_stem.get(m.lower())
    if not c: missing.append(m); continue
    want.append(sorted(c, key=lambda p: ('ca_forge_bonanza' not in p, 'fw_' not in p, len(p)))[0])
def extract(paths):
    if not paths: return
    lst = W / 'extract-list.txt'; lst.write_text('\n'.join(paths) + '\n')
    r = subprocess.run([SEVEN, 'x', '-y', ARCH, f'-o{KIT}', f'@{lst}'], capture_output=True, text=True); lst.unlink()
    print('extract', len(paths), 'rc', r.returncode)
extract([p for p in want if not (KIT / p).exists()])
env = dict(os.environ); env['AWASH_KIT'] = str(KIT); env['AWASH_WORK'] = str(W)
subprocess.run([sys.executable, str(R / 'tools' / 'awash-port' / 'material_inventory.py'), *mats], env=env, check=True)
inv = json.loads((W / 'materials.json').read_text())
bitmaps = sorted({e['bitmap'] for v in inv.values() if not v.get('missing') for e in v['maps'].values()})
extract([p for p in ('tags' + B + b + '.bitmap' for b in bitmaps) if not (KIT / p).exists() and p in set(listing)])
print(len(mats), 'materials,', len(bitmaps), 'bitmaps; not in the kit:', missing)
# Each bitmap's stored curve, for make_pieces.py: the kit's TGA export decodes gamma-stored ("xRGB") colour maps to linear
# (container_diff: stored median 26, TGA 3 = 255 x (26/255)^2.2), so those are taken from the raw stored data instead.
# Read with the kit's own ManagedBlam (dump_h4.py) -> .local\impact\bitmap-curves.json
D = W / 'temp' / 'bitmaps'; D.mkdir(parents=True, exist_ok=True)
have = [b for b in bitmaps if (KIT / ('tags' + B + b + '.bitmap')).exists()]
subprocess.run([sys.executable, str(R / 'tools' / 'impact-port' / 'dump_h4.py'), str(D)] + [b + '.bitmap' for b in have
               if not (D / (b.rsplit(B, 1)[-1] + '.bitmap.txt')).exists()], check=True)
curves = {}
for b in have:
    t = (D / (b.rsplit(B, 1)[-1] + '.bitmap.txt')).read_text(errors='replace')
    m = [l.split('\t')[-1] for l in t.splitlines() if l.startswith('Block:bitmaps[0]/curve\t')]
    curves[b] = m[0].split(':', 1)[1].strip() if m else 'unknown'
(W / 'bitmap-curves.json').write_text(json.dumps(curves, indent=1))
print('curves:', {c: sum(1 for v in curves.values() if v == c) for c in set(curves.values())})
