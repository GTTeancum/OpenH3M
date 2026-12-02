"""Loading H2A textures exported by the H2A kit's `tool export-bitmap-tga`.
The TGA export writes colour maps LINEAR: H2A stores them gamma-encoded ("xRGB") and the exporter decodes them. Checked
2026-12-02 on fw_stone_terrain_hill_macrocolor: raw stored DXT1 data (`tool export-bitmap-dds`) median 99, the TGA 32 =
255 * (99/255)^2.2. Normal and blend maps are stored linear and export unchanged (DDS and TGA identical).
Halo 3's `tool bitmaps` expects gamma-encoded colour, so colour maps are re-encoded here (resized in linear light first)."""
import numpy as np
from PIL import Image
GAMMA = 2.2
def colour(path, size=None, keep_alpha=False):
    """Colour map from an H2A TGA export, re-encoded to gamma and reduced to at most `size` on its long side."""
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255
    h, w = a.shape[:2]
    if size and max(w, h) > size:
        f = size / max(w, h); nw, nh = max(4, int(w * f)), max(4, int(h * f))
        a = np.dstack([np.asarray(Image.fromarray(a[..., i], 'F').resize((nw, nh), Image.LANCZOS)) for i in range(4)])
    rgb = np.clip(a[..., :3], 0, 1) ** (1 / GAMMA)
    out = np.dstack([rgb, np.clip(a[..., 3:4], 0, 1)]) if keep_alpha else rgb
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA' if keep_alpha else 'RGB')
