r"""Halo 2 baked lighting of a level, as world-space triangles, for carrying it into the Halo 3 lightmap
(h2_lightmap_port.py in the 360 converter). Reads the XML exports (h2_export_xml.py) of the level's
scenario_structure_lightmap and scenario_structure_bsp tags and the lightmap pages exported as TGA
(tool export-bitmap-tga: <prefix>_NN_00.tga, NN = bitmap index).

Per triangle: world positions, normals, and either a page index + lightmap texcoords (per-pixel: structure clusters
and per-pixel instances) or a colour per corner (per-vertex instances: the geometry bucket colours that the instance
bucket refs point at). Instances are placed with the BSP's instanced geometry instance transforms
(world = position + scale * (x forward + y left + z up)).

Usage: h2_lightmap_extract.py <lightmap xml> <bsp xml> <page tga prefix> <out.npz>
Output npz: pos (T,3,3), nrm (T,3,3), uv (T,3,2), page (T,) (-1 = per-vertex), col (T,3,3), pages_* (H,W,3) uint8,
dir (T,3,3): Halo 2's per-vertex incident light direction (world space; Halo 2 lights bump maps with it, in shade too;
zero where none). Clusters carry it in their raw vertices; instances in the geometry bucket their bucket ref names."""
import sys
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image


def f(e, name):
    return e.find(f"field[@name='{name}']").text


def vec(e, name):
    return [float(x) for x in f(e, name).split(',')]


def blk(e, name):
    b = e.find(f"block[@name='{name}']")
    return [] if b is None else b.findall('element')


def section(el):
    """(positions, normals, lightmap uv, triangles) of a lightmap section (cluster or instance definition)."""
    cd = blk(el, 'cache data')
    if not cd:
        return None
    cd = cd[0]
    rv = blk(cd, 'raw vertices')
    pos = np.array([vec(v, 'position') for v in rv], np.float64).reshape(-1, 3)
    nrm = np.array([vec(v, 'normal') for v in rv], np.float64).reshape(-1, 3)
    uv = np.array([vec(v, 'primary lightmap texcoord') for v in rv], np.float64).reshape(-1, 2)
    dr = np.array([vec(v, 'primary lightmap incident direction') for v in rv], np.float64).reshape(-1, 3)
    idx = np.array([int(f(i, 'index')) for i in blk(cd, 'strip indices')], np.int64)
    tris = []
    for p in blk(cd, 'parts'):
        flags = int(p.find("field[@name='flags']").text.split()[0])
        s, n = int(f(p, 'strip start index')), int(f(p, 'strip length'))
        seq = idx[s:s + n]
        if flags & 8:   # override triangle list
            tris.append(seq[:len(seq) // 3 * 3].reshape(-1, 3))
        else:           # triangle strip: alternate winding, drop degenerates
            t = [(seq[k], seq[k + 1], seq[k + 2]) if k % 2 == 0 else (seq[k + 1], seq[k], seq[k + 2]) for k in range(len(seq) - 2)]
            tris.append(np.array([x for x in t if len(set(x)) == 3], np.int64).reshape(-1, 3))
    tris = np.concatenate(tris) if tris else np.zeros((0, 3), np.int64)
    return pos, nrm, uv, tris, dr


def main():
    lm = ET.parse(sys.argv[1]).getroot()
    bsp = ET.parse(sys.argv[2]).getroot()
    prefix, out = sys.argv[3], sys.argv[4]
    groups = blk(lm, 'lightmap groups')
    if len(groups) != 1:
        raise SystemExit('expected one lightmap group')
    g = groups[0]
    P, N, UV, PG, C, D = [], [], [], [], [], []

    def add(pos, nrm, uv, tris, dr, page, col=None):
        if not len(tris):
            return
        P.append(pos[tris]); N.append(nrm[tris]); UV.append(uv[tris]); D.append(dr[tris])
        PG.append(np.full(len(tris), page, np.int32))
        C.append(col[tris] if col is not None else np.zeros((len(tris), 3, 3)))

    clusters, cri = blk(g, 'clusters'), blk(g, 'cluster render info')
    for c, r in zip(clusters, cri):
        s = section(c)
        if s:
            add(*s, page=int(f(r, 'bitmap index')))
    defs = [section(d) for d in blk(g, 'poop definitions')]
    iri, ibr, buckets = blk(g, 'instance render info'), blk(g, 'instance bucket refs'), blk(g, 'geometry buckets')
    bcol = [np.array([vec(v, 'primary lightmap color') for v in blk(b, 'raw vertices')], np.float64).reshape(-1, 3) for b in buckets]
    bdir = [np.array([vec(v, 'primary lightmap incident direction') for v in blk(b, 'raw vertices')], np.float64).reshape(-1, 3)
            if 'incident direction' in f(b, 'flags') else None for b in buckets]
    inst = blk(bsp, 'instanced geometry instances')
    if not (len(inst) == len(iri) == len(ibr)):
        raise SystemExit(f'instance counts differ: {len(inst)} {len(iri)} {len(ibr)}')
    pv = 0
    for e, r, br in zip(inst, iri, ibr):
        d = int(e.find("block_index[@name='short block index']").get('index'))
        s = defs[d]
        if s is None:
            continue
        pos, nrm, uv, tris, dr = s
        R = np.array([vec(e, 'forward'), vec(e, 'left'), vec(e, 'up')])
        wp = float(f(e, 'scale')) * pos @ R + np.array(vec(e, 'position'))
        wn = nrm @ R
        page = int(f(r, 'bitmap index'))
        b = int(f(br, 'bucket index')) if blk(br, 'section offsets') else -1
        off = int(f(blk(br, 'section offsets')[0], 'section offset')) if b >= 0 else 0
        # the bucket's directions are already world space (Turf 2026-12-20: facing the surface like the clusters' only
        # unrotated); without a bucket the instance gets none (zero: the Halo 3 port keeps its own directions there)
        if b >= 0 and bdir[b] is not None and len(bdir[b]) >= off + len(pos):
            wd = bdir[b][off:off + len(pos)]
        else:
            wd = np.zeros_like(pos)
        if 'per-vertex' in f(e, 'lightmapping policy'):
            col = bcol[b][off:off + len(pos)]
            if len(col) != len(pos):
                raise SystemExit('per-vertex colour count mismatch')
            add(wp, wn, uv, tris, wd, -1, col); pv += 1
        else:
            add(wp, wn, uv, tris, wd, page)
    pos = np.concatenate(P); page = np.concatenate(PG)
    pages = {}
    for k in sorted(set(page.tolist()) - {-1}):
        pages[f'pages_{k}'] = np.asarray(Image.open(f'{prefix}_{k:02d}_00.tga').convert('RGB'))
    np.savez_compressed(out, pos=pos, nrm=np.concatenate(N), uv=np.concatenate(UV), page=page, col=np.concatenate(C), dir=np.concatenate(D), **pages)
    print(f'triangles {len(pos)} (per-vertex instances {pv}, per-vertex triangles {(page < 0).sum()}), pages {len(pages)}')


if __name__ == '__main__':
    main()
