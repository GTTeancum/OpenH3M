"""Halo 1 bitmap tags -> images.
colorplate(rel): the original source image stored in the tag (zlib-compressed colour plate, 32-bit ARGB), as RGBA uint8
                 (H, W, 4). This is the artist's image before Halo 1 processing, the input for the Halo 3 kit's bitmap import.
page(rel, i):    processed bitmap i, top mipmap, decoded to RGBA uint8 (lightmap pages: R5G6B5)."""
import base64, struct, zlib, sys
import numpy as np
import h1tags

FMT_BPP = {0: 1, 1: 1, 2: 1, 3: 2, 6: 2, 8: 2, 9: 2, 10: 4, 11: 4, 14: .5, 15: 1, 16: 1, 17: 1}


def _data(field):
    return base64.b64decode(field['encoded']) if field and field.get('encoded') else b''


def colorplate(rel):
    d = h1tags.read(rel)['Data']
    raw = _data(d['compressed color plate data'])
    if not raw:
        return None
    w, h = d['color plate width'], d['color plate height']
    px = zlib.decompress(raw[4:])
    a = np.frombuffer(px, '<u4')[:w*h].reshape(h, w)          # stored little-endian A8R8G8B8 words
    return np.stack([(a >> 16) & 255, (a >> 8) & 255, a & 255, a >> 24], -1).astype(np.uint8)


def page(rel, i, tag=None):
    d = tag or h1tags.read(rel)['Data']
    b = d['bitmaps'][i]; w, h = b['width'], b['height']; fmt = b['format']['value']
    raw = _data(d['processed pixel data'])[b['pixel data offset']:]
    n = int(w*h*FMT_BPP[fmt])
    if fmt == 6:
        v = np.frombuffer(raw[:n], '<u2').reshape(h, w).astype(np.uint32)
        r = (v >> 11) & 31; g = (v >> 5) & 63; bl = v & 31
        return np.stack([r*255//31, g*255//63, bl*255//31, np.full_like(v, 255)], -1).astype(np.uint8)
    if fmt in (10, 11):
        v = np.frombuffer(raw[:n], '<u4').reshape(h, w)
        al = v >> 24 if fmt == 11 else np.full_like(v, 255)
        return np.stack([(v >> 16) & 255, (v >> 8) & 255, v & 255, al], -1).astype(np.uint8)
    if fmt in (14, 15, 16):
        from PIL import Image
        img = Image.frombytes('RGBA', (w, h), raw[:n], 'bcn', {14: 1, 15: 2, 16: 3}[fmt])
        return np.asarray(img)
    raise ValueError(f'{rel}: bitmap format {fmt} not handled')


if __name__ == '__main__':
    from PIL import Image
    rel, out = sys.argv[1], sys.argv[2]
    img = colorplate(rel) if len(sys.argv) < 4 else page(rel, int(sys.argv[3]))
    Image.fromarray(img).save(out); print(img.shape)
