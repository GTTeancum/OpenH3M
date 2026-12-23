"""Halo 4 Impact's slate gray for the UNSC Forge building pieces (user 2026-12-22: "Impacted's pieces are supposed to be the
slate gray set from Impact"). The kit's panel maps are tan; Halo 4 grays them outside the texture (Forge Island's materials
carry albedo_tint .557/.627/.643 on them, Impact's cool light and reflections do it there), and the Halo 3 material this
route uses has neither. A plain per-channel tint turned the white stripes blue and the rust yellow, so the tan is taken out
instead: colour kept at KEEP of its strength around the pixel's own brightness, that brightness given a slight slate cast.
Yellow warning stripes and red paint keep their color."""
import numpy as np
from PIL import Image
KEEP, SLATE = .08, np.array([.92, 1.0, 1.085])   # cool enough that Awash's warm sun shows them as gray (228/218/206 with .955/1/1.05)
# brightness (user 2026-12-22: "No point unless they come out that near-white gray"): Halo 4's Impact shows these panels almost
# white in the sun. On Awash a side-lit wall shows about its texture's own value (tan panel 148/127/107 -> 171/130/99 on screen),
# so the big faces go to about 195 and the dark trims, grates and pipes stay dark for the contrast Impact has. Above KNEE
# the rise is flattened towards TOP so the white stripes and highlights keep some detail.
KNEE, TOP = 175., 240.
GAIN = {'fw_unsc_c_bigpanel_diffuse': 1.52, 'fw_unsc_c_tiles_005_diff_colormask': 1.42, 'fw_unsc_c_wallpanel_03_fud_diffcolormap': 1.75,
        'fw_unsc_c_floor_002_diff': 1.35, 'fw_unsc_c_tiles_006_diff': 1.0, 'fw_unsc_c_grate_square_fud_diff': .8}
# Impacted's light is strong and blue: with Awash's mix its floors came out 217/245/255 (blown, icy) and walls 85/109/155.
# (cast, brightness factor) per level; use(level) picks it, Awash's is the default
LEVELS = {'impact': (np.array([1.04, 1.0, .90]), .78)}
FACTOR = 1.0
def use(level):
    global SLATE, FACTOR
    if level in LEVELS: SLATE, FACTOR = LEVELS[level]
def applies(stem): return stem.startswith(('fw_unsc_c_', 'fi_unsc_c_'))
def slate(im, stem=''):
    alpha = im.getchannel('A') if im.mode == 'RGBA' else None
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    lum = (a @ np.array([.30, .59, .11], np.float32))[..., None]
    out = (lum * SLATE + KEEP * (a - lum)) * GAIN.get(stem, 1.0) * FACTOR
    out = np.where(out > KNEE, KNEE + (TOP - KNEE) * (1 - np.exp(-(out - KNEE) / (TOP - KNEE))), out)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hazard = np.clip((np.minimum(r, g) - 2.2 * b - 20) / 25, 0, 1)[..., None]   # yellow: red and green far above blue
    # painted red (pipe boxes; user 2026-12-22: "The red is now washed out"): stored 102/63/41 in the pipes map, 1.6 times
    # green; the panel maps' rust reaches 1.6 too, so only the pipes map uses the lower limit
    lo = 1.3 if 'smallpipes' in stem else 1.8
    red = np.clip((r / np.maximum(g, 1) - lo) / .15, 0, 1) * np.clip((r - 30) / 20, 0, 1)
    hazard = np.maximum(hazard, red[..., None])
    out = np.clip(out * (1 - hazard) + a * hazard, 0, 255).astype(np.uint8)
    res = Image.fromarray(out, 'RGB')
    if alpha is not None: res = res.convert('RGBA'); res.putalpha(alpha)
    return res
