"""Forge World's window glass for Awash's see-through panes (user 2026-12-22: "In Forge World it has a blueish tint ... use that for
all the windows"). Source: HREK levels\\multi\\forge_halo\\shaders\\forge_halo_forerunner_glass.shader: opacity bitmap (30 % pane,
Forerunner lines about 70 %), reflections tinted (131,185,255). Halo 3's glass has no separate opacity map and takes no Reach cubemap,
so the pane's blue is painted into one bitmap: colour = that tint (darker pane, bright lines), alpha = Reach's opacity.
make_pieces.py puts it on Sandtrap's Elephant glass (alpha blended; its template is on every disc map checked).
Usage: window_glass.py <forge_halo_forerunner_glass_opacity .tga exported from HREK>; then make_pieces.py for the window pieces."""
import sys, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
K = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source'); S = r'levels\test\awash\objects\window_glass\bitmaps'
o = np.array(Image.open(sys.argv[1]).convert('RGB'), float)[..., 0] / 255
line = np.clip((o - .30) / .42, 0, 1)[..., None]; tint = np.array([131, 185, 255.])
rgb = tint * (.55 + .45 * line); a = 255 * np.clip(o * 1.0, 0, 1)
out = K / 'data' / S.replace('\\', '/'); out.mkdir(parents=True, exist_ok=True)
Image.fromarray(np.dstack([rgb, a]).round().astype(np.uint8), 'RGBA').save(out / 'reach_forge_window_glass.tif')
r = subprocess.run([str(K / 'tool.exe'), 'bitmaps', S], cwd=K, capture_output=True, text=True); print(r.returncode, r.stdout[-300:])
