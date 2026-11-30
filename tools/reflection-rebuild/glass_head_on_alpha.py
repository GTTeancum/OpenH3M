r"""Window glass seen straight through (user 2026-11-29: the view outside was "muddy"): Reach's glass_zen_cheap fades out
head-on (opacity fresnel 1/3/0) and only shows at a glancing angle. Halo 3 has no view-angle opacity, so the base map's
constant alpha (83/255) drew as a patterned film over the whole window at every angle. This scales that alpha to the
head-on case, once, keeping the original beside it (glass_zen_cheap.reach_alpha.tif).
Usage: glass_head_on_alpha.py [factor, default 0.35]   then: tool bitmaps levels\test\reflection\glass\bitmaps"""
import shutil, sys
from pathlib import Path
from PIL import Image
D = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\data\levels\test\reflection\glass\bitmaps')
src = D / 'glass_zen_cheap.tif'; keep = D / 'glass_zen_cheap.reach_alpha.keep'
if not keep.exists(): shutil.copy2(src, keep)
f = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35
im = Image.open(keep).convert('RGBA'); r, g, b, a = im.split()
a = a.point(lambda v: int(round(v * f)))
Image.merge('RGBA', (r, g, b, a)).save(src)
print('alpha', Image.open(keep).convert('RGBA').getpixel((0, 0))[3], '->', Image.open(src).getpixel((0, 0))[3])
