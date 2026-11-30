"""Pre-lit textures for Reflection's Halo 2 skyline (user 2026-11-29: the buildings had "no textures"; parity with Halo 2
Ivory Tower). Halo 2 draws these buildings with tex_bump shaders: a plain base map, and the visible panel seams come from
the bump map lit by the sun (specular) through the level's lightmap. A Halo 3 sky object has no lightmap, so the same
look is baked into self-lit textures: base x (ambient + sun) with the bump map's highlights, in two versions per
material, sun-facing ("_lit") and shaded ("_shade"); make_h2_sky.py picks one per face from Halo 2's sun direction.
Halo 2 values (h2_shader_inventory on the Halo 2 kit's XML export): base/bump maps and their scales below; sun colour
0.988,0.980,0.922 (cyclotron.sky radiosity); ambient taken as the sky's atmospheric fog colour 0.50,0.50,0.75.
Inputs: the sky's TIFFs already converted (h2_bitmaps_to_h3.py) and the bump TIFFs in .local\\reflection-swap\\h2sky\\bump.
Usage: bake_h2_prelit.py"""
from pathlib import Path
import numpy as np
from PIL import Image
SKY = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\data\levels\test\reflection\sky\bitmaps')
BUMP = Path(r'C:\Programming\GitHub\OpenH3M\.local\reflection-swap\h2sky\bump')
SUN = np.array([0.988, 0.980, 0.922]); AMB = np.array([0.50, 0.50, 0.75])
# material: (base, bump, base tiling x,y, bump tiling x,y, specular colour)
MATS = {
    'exterior_light_metal': ('dark_metal', 'flat_generic_bump', (1, 1), (2, 2), (0.24, 0.31, 0.34)),
    'dark_metal': ('dark_metal', 'flat_generic_bump', (1, 1), (1, 1), (0.42, 0.46, 0.57)),
    'nm_building_slopedface': ('nm_building_slopedface', 'nm_building_slopedface_bump', (1, 1), (1, 1), (0.93, 0.95, 0.99)),
    'panel_long': ('panel_long_flat', 'panel_long_flat_bump', (1, 4), (1, 4), (1.0, 1.0, 1.0)),
    'long_metal_grey_panels': ('nm_metal_grey_panels', 'nm_metal_grey_panels_bump', (1, 1), (1, 1), (1.0, 1.0, 1.0)),
    'park_glass_opaque': ('park_glass_opaque_dif', 'park_glass_bump', (1, 2), (1, 2), (0.62, 0.77, 0.93)),
}
N = 512


def tiled(path, tx, ty, mode):
    im = Image.open(path).convert(mode)
    w, h = N // tx, N // ty
    one = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255.0
    return np.tile(one, (ty, tx, 1))


def unit(v): return v / np.linalg.norm(v)


def bake(name, lit):
    base, bump, bt, nt, spec = MATS[name]
    b = tiled(SKY / (base + '.tif'), bt[0], bt[1], 'RGB')
    n = tiled(BUMP / (bump + '.tif'), nt[0], nt[1], 'RGB') * 2 - 1
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    if lit:   # sun grazing across the face: seams catch it
        L = unit(np.array([-0.55, 0.45, 0.70])); sun, amb, sk = 1.15, 0.45, 0.9
    else:     # shade: sky light from above only
        L = unit(np.array([0.0, 0.5, 0.86])); sun, amb, sk = 0.22, 0.42, 0.35
    H = unit(L + np.array([0, 0, 1.0]))
    diff = np.clip((n * L).sum(2, keepdims=True), 0, 1)
    sp = np.clip((n * H).sum(2, keepdims=True), 0, 1) ** 24
    flat = float(np.clip(H[2], 0, 1) ** 24)                      # what a flat surface gets: only seams should stand out
    out = b * (AMB * amb + SUN * sun * diff) + np.clip(sp - flat, 0, 1) * np.array(spec) * sk
    # seams facing away from the light go darker than the face
    out *= 1.0 - 0.6 * np.clip(L[2] - diff, 0, 1)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(SKY / f'{name}_{"lit" if lit else "shade"}.tif')
    return out.reshape(-1, 3).mean(0)


for m in MATS:
    for lit in (True, False):
        print(m, 'lit' if lit else 'shade', 'mean', (bake(m, lit) * 255).round())
