"""Vectorised DXT5 (BC3) decode/encode helpers for lightmap inspection and edits (numpy). Read-only use by default."""
import numpy as np


def decode(data, w, h):
    """bytes of one DXT5 surface -> (h, w, 4) uint8 RGBA"""
    b = np.frombuffer(data, np.uint8).reshape(h // 4, w // 4, 16)
    a0 = b[..., 0].astype(np.int32); a1 = b[..., 1].astype(np.int32)
    abits = np.zeros(b.shape[:2], np.uint64)
    for k in range(6): abits |= b[..., 2 + k].astype(np.uint64) << np.uint64(8 * k)
    pal = np.zeros(b.shape[:2] + (8,), np.int32); pal[..., 0] = a0; pal[..., 1] = a1
    big = a0 > a1
    for i in range(1, 7):
        pal[..., i + 1] = np.where(big, ((7 - i) * a0 + i * a1) // 7, 0)
    for i in range(1, 5):
        pal[..., i + 1] = np.where(big, pal[..., i + 1], ((5 - i) * a0 + i * a1) // 5)
    pal[..., 6] = np.where(big, pal[..., 6], 0); pal[..., 7] = np.where(big, pal[..., 7], 255)
    c0 = b[..., 8].astype(np.int32) | b[..., 9].astype(np.int32) << 8
    c1 = b[..., 10].astype(np.int32) | b[..., 11].astype(np.int32) << 8
    def rgb(c): return np.stack([(c >> 11 & 31) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31], -1)
    p0, p1 = rgb(c0), rgb(c1)
    cp = np.stack([p0, p1, (2 * p0 + p1) // 3, (p0 + 2 * p1) // 3], -2)
    cbits = b[..., 12].astype(np.uint32) | b[..., 13].astype(np.uint32) << 8 | b[..., 14].astype(np.uint32) << 16 | b[..., 15].astype(np.uint32) << 24
    out = np.zeros((h // 4, w // 4, 4, 4, 4), np.uint8)
    for py in range(4):
        for px in range(4):
            i = py * 4 + px
            ci = (cbits >> np.uint32(2 * i)) & 3
            ai = ((abits >> np.uint64(3 * i)) & np.uint64(7)).astype(np.int64)
            out[:, :, py, px, :3] = np.take_along_axis(cp, ci[..., None, None].astype(np.int64).repeat(3, -1), -2)[..., 0, :]
            out[:, :, py, px, 3] = np.take_along_axis(pal, ai[..., None], -1)[..., 0]
    return out.transpose(0, 2, 1, 3, 4).reshape(h, w, 4)
