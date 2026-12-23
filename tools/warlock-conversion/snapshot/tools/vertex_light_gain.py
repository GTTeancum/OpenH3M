"""Per-level brightness of single per-vertex-lit instances, applied to the converted 20-byte lighting records.

GAINS: {scenario: {vertex count of the instance's mesh: (r, g, b) factor}}. Every other buffer is left alone.
Awash's sunken island (tools/awash-port/sandbar.py, 4,771 vertices): Awash's bake is dim (ambient 0.11/0.15/0.25), which the
haze hides on its far islands, while Forge pieces take the sky's default lightprobe (about 1.2). Beside them the island
came out near black (about 28/255) with any material, so its light is raised to theirs and its blue cast evened out."""
import numpy as np
from reach_lighting import pack_lighting_coefficients
GAINS = {r'levels\test\awash\awash': {4771: (16., 12.5, 7.5)}}


def for_cache(cache):
    names = [cache.name(k) for k, t in cache.tags.items() if t['group'] == 'scnr']
    return GAINS.get(names[0], {}) if len(names) == 1 else {}


def scale(records, gain):
    rec = np.frombuffer(records, np.int8).reshape(-1, 5, 4)   # exponent (quarter stops), b, g, r
    colour = rec[:, :, [3, 2, 1]].astype(float) / 127 * np.exp2(rec[:, :, 0].astype(float) / 4)[:, :, None]
    colour = (colour * np.array(gain)).astype(np.float32)
    colour[np.abs(colour) < 1e-7] = 0
    return pack_lighting_coefficients(colour)
