"""Smooth colour noise out of a BC3 SH lightmap array, keeping every texel's brightness (opt-in, --lightmap-chroma-smooth).

Why (Turf, user 2026-12-04 "Weird oil stain coloring under some lights"): Halo 3 stores each SH coefficient as a pair of
BC3 slices (2k, 2k+1): value = ((a.rgb + b.rgb) * 2 - 2) * a.alpha * b.alpha * scale, i.e. the coefficient's colour
direction (value / max |channel|) in RGB and its magnitude in the alpha product (decode_c0 in powerhouse_room_atlas.py).
Where a coefficient is weak its colour direction is poorly determined, and BC3's 5:6:5 endpoint palette turns it into
pink/green/blue texels; under bright lamps on plain walls they show as a rainbow speckle. Stock maps carry the same
grain (Ghost Town about 4x Turf's), but on textured surfaces it is hidden.

What: decode each coefficient (up to its constant scale, which cancels), split it into the per-texel channel mean and
the per-texel chroma (value - mean), replace the chroma by a mask-weighted Gaussian average over `sigma` texels (unused
black gutter texels excluded), keep the mean exactly, and re-encode: magnitude split over the two alphas as encode_c0
does, the colour direction written into slice a, then slice b set to cancel slice a's BC3 error (b = 2 * target - a').
Blocks whose re-encoded value strays further from the cleaned target than the source does are kept verbatim.
Engine, formats and sizes are unchanged: same BC3 arrays, same dimensions, same slice count.
Status (Turf, 2026-12-10): not usable yet. Under a bright lamp the re-encoded blocks read blue in game (mark #2), and
blue spots appear on windows; the cause is not found. Turf builds with it off."""
import io
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from encode_bitmap import encode_lightmap_pixels, mip_size


def _decode(data, w, h):
    return np.asarray(Image.frombytes('RGBA', (w, h), data, 'bcn', 3), dtype=np.float64) / 255.


def _encode(rgba8, size):
    s = io.BytesIO()
    Image.fromarray(rgba8).save(s, format='DDS', pixel_format='DXT5')
    d = s.getvalue()
    if d[84:88] != b'DXT5' or len(d) != 128 + size:
        raise ValueError('Unexpected DXT5 encoding')
    return d[128:]


def _value(a, b):
    return ((a[:, :, :3] + b[:, :, :3]) * 2 - 2) * (a[:, :, 3] * b[:, :, 3])[:, :, None]


def clean(bitmaps, tag, cache, sigma):
    info = bitmaps.info(tag)
    if len(info) != 1 or info[0]['format'] != 16 or info[0]['mips'] != 1:
        raise ValueError('Chroma smoothing requires a single-mip BC3 array')
    row = cache.block(cache.tags[tag]['offset'] + 96, 56)[0]
    depth = cache.data[row + 8]
    if depth % 2 or cache.unpack('H', row + 10)[0] != 3:
        raise ValueError('Chroma smoothing requires paired SH slices')
    w, h = info[0]['width'], info[0]['height']
    size = mip_size(w, h, 16)
    src = bitmaps.pixels(tag)
    if len(src) != size * depth:
        raise ValueError('Unexpected lightmap array size')
    parts = []; report = []
    for k in range(0, depth, 2):
        a = _decode(src[k * size:(k + 1) * size], w, h); b = _decode(src[(k + 1) * size:(k + 2) * size], w, h)
        v = _value(a, b)
        used = (np.abs(v).max(2) > 0).astype(np.float64)
        mean = v.mean(2, keepdims=True)
        chroma = v - mean
        wsum = gaussian_filter(used, sigma)
        smooth = np.stack([gaussian_filter(chroma[:, :, c] * used, sigma) for c in range(3)], 2)
        smooth = np.divide(smooth, wsum[:, :, None], out=np.zeros_like(smooth), where=wsum[:, :, None] > 1e-6)
        target = np.where(used[:, :, None] > 0, mean + smooth, 0.)
        # magnitude over the two alphas (as encode_c0, scale 1: the source scale is a constant factor of the product).
        # A decoded value spans [-2, 2] x the alpha product ((a + b) * 2 - 2 with a, b in [0, 1]), so the product holds
        # mag / 2 and the colour direction uses the full RGB range. Clipping the product at mag (v1, fix6 2026-12-06)
        # halved the brightest texels and left a blue blotch under the lamp at mark #2.
        mag = np.abs(target).max(2)
        prod = np.clip(mag / 2, 0, 1) * 255 ** 2
        lo = np.maximum(1, np.floor(np.sqrt(prod))); hi = np.maximum(1, np.ceil(np.sqrt(prod)))
        plo = np.rint(prod / lo).clip(0, 255); phi = np.rint(prod / hi).clip(0, 255)
        pick = np.abs(lo * plo - prod) <= np.abs(hi * phi - prod)
        alpha_a = np.where(pick, lo, hi); alpha_b = np.where(pick, plo, phi)
        direction = .5 + np.divide(target, mag[:, :, None], out=np.zeros_like(target), where=mag[:, :, None] > 0) * .5
        first = np.zeros((h, w, 4), np.uint8)
        first[:, :, :3] = np.rint(direction * 255).clip(0, 255); first[:, :, 3] = alpha_a
        enc_a = _encode(first, size)
        dec_a = _decode(enc_a, w, h)
        second = np.zeros((h, w, 4), np.uint8)
        second[:, :, :3] = np.rint((2 * direction - dec_a[:, :, :3]) * 255).clip(0, 255); second[:, :, 3] = alpha_b
        enc_b = _encode(second, size)
        after = _value(dec_a, _decode(enc_b, w, h))
        # keep source blocks where the new encoding is worse against the cleaned target than the source itself
        def block_err(x):
            return np.abs(x - target).max(2).reshape(h // 4, 4, w // 4, 4).max(axis=(1, 3)).reshape(-1)
        keep = block_err(after) > block_err(v)
        out_a = np.frombuffer(enc_a, np.uint8).reshape(-1, 16).copy(); out_b = np.frombuffer(enc_b, np.uint8).reshape(-1, 16).copy()
        out_a[keep] = np.frombuffer(src[k * size:(k + 1) * size], np.uint8).reshape(-1, 16)[keep]
        out_b[keep] = np.frombuffer(src[(k + 1) * size:(k + 2) * size], np.uint8).reshape(-1, 16)[keep]
        parts += [out_a.tobytes(), out_b.tobytes()]
        final = _value(_decode(parts[-2], w, h), _decode(parts[-1], w, h))
        m = used > 0
        report.append(dict(pair=k // 2, kept_source_blocks=int(keep.sum()), blocks=int(keep.size),
                           chroma_noise_before=float(np.abs(chroma).max(2)[m].mean()),
                           chroma_noise_after=float(np.abs(final - final.mean(2, keepdims=True) - smooth).max(2)[m].mean()),
                           mean_error_vs_source=float(np.abs(final.mean(2) - v.mean(2))[m].mean())))
    raw = b''.join(parts)
    return encode_lightmap_pixels(raw, w, h, depth, cache.data[row + 21]), dict(sigma=sigma, pairs=report)
