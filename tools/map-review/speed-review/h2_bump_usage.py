r"""Give a Halo 2 port's relief bitmaps the right Halo 3 usage, then re-import them.

Halo 2's exported `*_bump` bitmaps are tangent-space normal maps (mean colour about 128,128,250). The H3EK `bitmaps`
command names any `*_bump` file 'Bump Map (from Height Map)', so the kit then derives relief from the normal map's
brightness: Halo 2's relief comes out flat, with grain that glitters under lights (found on Turf, 2026-12-04). They
must be 'ZBrush Bump Map (from Bump Map)', the usage the ODST port gives ODST normal maps. Run this after the first
`tool bitmaps levels\test\<map>\bitmaps` (H2-PORT-RECIPE.md step 2); the tag keeps the usage on later imports.

For each `*_bump.tif` in data\levels\test\<map>\bitmaps (not sub-folders: ODST normals there are already right) that
has a tag: check the TIFF really is a normal map, set the usage with `tool patch-tag-field`, re-run `tool
bitmap_single`, and report the kit's "imported as" line. Both through kit_run (hidden desktop).
Usage: h2_bump_usage.py <map> [--check]   (--check: report which files would change, touch nothing)"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent)); import kit_run
B = chr(92)
MAP = sys.argv[1]; CHECK = '--check' in sys.argv
KIT = Path(kit_run.KIT)
DATA = KIT / 'data/levels/test' / MAP / 'bitmaps'
TAGS = KIT / 'tags/levels/test' / MAP / 'bitmaps'
USAGE = 'ZBrush Bump Map (from Bump Map)'
if not DATA.is_dir(): raise SystemExit(f'no {DATA}')
done, skipped = [], []
for tif in sorted(DATA.glob('*_bump.tif')):
    if not (TAGS / (tif.stem + '.bitmap')).exists(): skipped.append((tif.name, 'no tag')); continue
    # a normal map's pixels decode to unit-length directions that mostly face out (a height map is grey: R = G = B)
    px = np.asarray(Image.open(tif).convert('RGB')).reshape(-1, 3).astype(float); m = px.mean(0)
    v = px / 127.5 - 1; ln = np.linalg.norm(v, axis=1)
    grey = (np.abs(px[:, 0] - px[:, 2]) < 3).mean()
    if not (abs(ln.mean() - 1) < 0.05 and ln.std() < 0.08 and v[:, 2].mean() > 0.3 and grey < 0.5):
        skipped.append((tif.name, f'not a normal map, mean colour {m.round()}, length {ln.mean():.2f}')); continue
    if CHECK: done.append(tif.stem); print('would re-import', tif.stem, m.round()); continue
    rel = B.join(['levels', 'test', MAP, 'bitmaps', tif.name])
    tag = B.join(['levels', 'test', MAP, 'bitmaps', tif.stem + '.bitmap'])
    rc1, o1 = kit_run.run('tool', ['patch-tag-field', tag, 'bitmap_block_struct[0].Usage', USAGE], log_name=f'{MAP}_bumps.log')
    rc2, o2 = kit_run.run('tool', ['bitmap_single', rel], log_name=f'{MAP}_bumps.log')
    line = [l for l in o2.split('\n') if 'imported as' in l]
    got = line[-1].strip() if line else ''
    ok = rc1 == 0 and rc2 == 0 and USAGE in got
    print(('ok  ' if ok else 'FAIL'), tif.stem, got[:100] if got else o1[-200:] + o2[-200:])
    if not ok: raise SystemExit(f'{tif.stem}: usage not applied')
    done.append(tif.stem)
for n, why in skipped: print('skipped', n, '-', why)
print(MAP, 'would re-import' if CHECK else 're-imported', len(done), 'skipped', len(skipped))
