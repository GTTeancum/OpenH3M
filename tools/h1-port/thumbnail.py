"""Bundle thumbnail (user 2026-12-18: "make three thumbnails, then combine as a single image. It will be split into thirds
with a 15 degree line between each: Boarding Action / Chiron / Prisoner").
Each picture is cropped round its own centre to its third (plus the lines' lean) and shows through that third; the two dividing lines
cross the middle of the image at one and two thirds of the width, leaning 15 degrees from vertical, drawn as thin dark
lines. Canvas 728 x 400: the shape of the game's smaller preview sizes (256 x 141, 182 x 100), so every size the
previews script cuts (the 463 x 152 strip loses some top and bottom) still shows all three thirds.
Usage: thumbnail.py <boarding action image> <chiron image> <prisoner image> <out.png>"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageOps
W, H, ANGLE, LINE = 728, 400, 15.0, 4
lean = math.tan(math.radians(ANGLE))
SW = int(W / 3 + H * lean) + 8   # one third plus the lines' lean: each picture is centred on its own third
imgs = []
for k, p in enumerate(sys.argv[1:4]):
    canvas = Image.new('RGB', (W, H))
    canvas.paste(ImageOps.fit(Image.open(p).convert('RGB'), (SW, H), Image.Resampling.LANCZOS), (int((k + .5) * W / 3 - SW / 2), 0))
    imgs.append(canvas)
y, x = np.mgrid[0:H, 0:W]
shift = (H / 2 - y) * lean            # the line's x offset at height y (top leans right)
d1, d2 = x - (W / 3 + shift), x - (2 * W / 3 + shift)
region = np.where(d1 < 0, 0, np.where(d2 < 0, 1, 2))
out = np.zeros((H, W, 3), np.uint8)
for k, im in enumerate(imgs):
    a = np.asarray(im); out[region == k] = a[region == k]
o = Image.fromarray(out); dr = ImageDraw.Draw(o)
for cx in (W / 3, 2 * W / 3):
    dr.line([(cx + H / 2 * lean, 0), (cx - H / 2 * lean, H)], fill=(10, 10, 10), width=LINE)
o.save(sys.argv[4]); print(o.size)
