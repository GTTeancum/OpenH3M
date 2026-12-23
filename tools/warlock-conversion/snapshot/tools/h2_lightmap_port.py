"""Carry a Halo 2 level's own baked lighting into the Halo 3 lightmap (Turf literal port, user 2026-12-10: "The lights
should have been ported over").

The Halo 3 kit bake supplies only the layout: every structure triangle's place in the Halo 3 lightmap atlas (its
lightmap texcoords) and which meshes are lit per vertex. Each atlas texel covered by a triangle is given a world
position and normal; the Halo 2 triangle at that place (h2_lightmap_extract.py: world triangles with Halo 2 lightmap
page + texcoords, or per-vertex colours) supplies its colour, sampled bilinearly from the Halo 2 page. The colour is
turned into the Halo 3 lighting level the kit bake would need to show it, and the kit bake's own coefficients at that
texel (ambient, the three directional ones, and the dominant-light intensity used for highlights) are all scaled per
colour channel so that the irradiance at the surface normal equals it:
    target = gain * page^2.2   (Halo 2 lit the screen-space colour, lightmap x texture without a linear stage; Halo 3
                                lights in linear light, so the page is linearised. Of gammas 1, 2 and 2.2 it correlates
                                best with the kit bake: log correlation 0.56 / 0.62 / 0.62, Turf 2026-12-11)
    E(n) = 0.886227 c0 + 1.023328 (-c1 n_y + c2 n_z - c3 n_x)   (linear SH irradiance; the coefficient order was read
                                off the kit bake: c2 correlates with n_z, c1 with -n_y, c3 with -n_x)
    every coefficient *= target / E(n)
So the bumps and highlights keep the kit bake's light directions, while brightness and colour are Halo 2's. Where the
kit bake is near black (E < 2% of target), no direction is trusted: ambient plus a mild term along the normal
(c_dir = 0.5 c0) carries the target and the highlight intensity is zero. Per-vertex-lit Halo 3 meshes (all instanced
pieces on Turf) get the same treatment in their per-vertex records (5 RGBE colours: intensity, c0..c3).
Atlas texels around each island are filled from the nearest covered texel (3 texels) so filtering does not bleed the
old bake in. Units: the atlas is decoded without its per-map scale (it cancels: each texel is only multiplied), and
the gain is given in the absolute (per-vertex) units, divided by the SH scale for the atlas.

Halo 2's light directions (Turf, user 2026-12-20: walls "low rez in shadow"): Halo 2 lights its bump maps with a
per-vertex incident direction stored with the lightmap, in shade as well as sun. The kit bake's directions in shade are
near ambient, so bumps went flat there and walls looked soft. When the npz carries `dir` (h2_lightmap_extract.py), each
texel/vertex with a Halo 2 direction takes it instead: c0 plus a linear term K*|d| along d (K = H2_DIR_K; |d| is Halo
2's directionality, 0.4..1), d leaned toward the face normal until n.d >= H2_DIR_MIN_DOT (no dark faces / BC3 specks),
then scaled to the target at the face normal. The highlight intensity keeps the kit bake's (scaled as before).

Geometry gathering follows powerhouse_room_lighting.py (same Lbsp/sbsp offsets)."""
import struct
import numpy as np
from resource_reader import Resource


def _positions(cache, source, meshes, compressions, buffers, mesh_index, compression=-1, instance=None):
    mesh = meshes[mesh_index]
    vi = cache.unpack('h', mesh+24)[0]
    if vi == -1:
        return None
    vb = buffers[vi]
    n, fmt, stride = source.unpack('IHH', vb)
    p = source.fix[vb+20]
    raw = memoryview(source.raw[{0x40000000: 0, 0x60000000: 1}[p & 0xe0000000]])[p & 0x1fffffff:]
    if fmt == 1:
        xyz = np.ndarray((n, 3), '<f4', raw, strides=(stride, 4)).astype(float)
    elif fmt == 2 and compression >= 0:
        bounds = np.array(cache.unpack('6f', compressions[compression]+4)).reshape(3, 2)
        xyz = np.ndarray((n, 3), '<u2', raw, strides=(stride, 2))/65535
        xyz = xyz*(bounds[:, 1]-bounds[:, 0])+bounds[:, 0]
    else:
        raise ValueError(f'Unexpected structure vertex format {fmt}')
    if instance is not None:
        xyz = xyz@np.array(cache.unpack('9f', instance+4)).reshape(3, 3)*cache.unpack('f', instance)[0]
        xyz += cache.unpack('3f', instance+40)
    return xyz


def _triangles(cache, source, mesh):
    ib = source.buffers('index')[cache.unpack('h', mesh+40)[0]]
    p = source.fix[ib+16]
    data = memoryview(source.raw[{0x40000000: 0, 0x60000000: 1}[p & 0xe0000000]])[p & 0x1fffffff:]
    indices = np.frombuffer(data[:source.unpack('I', ib+4)[0]], '<u2')
    out = []
    primitive = cache.data[mesh+48]
    for part in cache.block(mesh, 16):
        start, count = cache.unpack('2H', part+4)
        seq = indices[start:start+count]
        if not count:
            continue
        if primitive == 3:
            out.append(seq[:count//3*3].reshape(-1, 3))
        elif primitive == 5 and count >= 3:
            t = np.lib.stride_tricks.sliding_window_view(seq, 3).copy()
            t[1::2] = t[1::2][:, [1, 0, 2]]
            out.append(t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])])
        else:
            raise ValueError('Unsupported primitive')
    return np.concatenate(out) if out else np.zeros((0, 3), np.int64)


def gather(cache, bsp, lighting, source):
    """Atlas triangles [(xyz, uv, triangles, owner)] and per-vertex meshes {vertex buffer: (xyz, triangles, owners)}."""
    collision = Resource(cache, cache.u(bsp+0x38c))
    # a level with no instanced geometry (Halo 1 levels, h1bundle 2026-12-18) has no instance-definition pointer
    definitions = collision.fix[collision.root+28] & 0x1fffffff if collision.root+28 in collision.fix else None
    meshes = cache.block(bsp+0x2f4, 76)
    compressions = cache.block(bsp+0x300, 44)
    pervertex = cache.block(lighting+0x100, 16)
    bindings = cache.block(lighting+0x118, 8)
    instances = cache.block(bsp+0x1c0, 120)
    if len(bindings) != len(instances):
        raise ValueError('Instance lighting count mismatch')
    buffers = source.buffers('vertex')
    texcoords = cache.block(lighting+0x1a0, 16)
    atlas, vertex = [], {}

    def bind(row, xyz, owner, mesh_index, texcoord_vi=None):
        if xyz is None or not len(xyz):
            return
        mesh = meshes[mesh_index]
        block = cache.unpack('h', row+2)[0]
        if block < 0:
            if cache.unpack('h', row)[0] < 0:
                return
            if cache.unpack('h', row)[0] != 0:
                raise ValueError('Additional lightmap atlas')
            if texcoord_vi is None:
                candidates = [v for v in cache.unpack('8h', mesh+24) if v >= 0 and source.unpack('H', buffers[v]+4)[0] == 4]
                if len(candidates) != 1:
                    raise ValueError('Ambiguous cluster lightmap texcoords')
                texcoord_vi = candidates[0]
            vb = buffers[texcoord_vi]
            if source.unpack('IHH', vb) != (len(xyz), 4, 4):
                raise ValueError('Lightmap texcoord count/layout mismatch')
            p = source.fix[vb+20]
            data = memoryview(source.raw[{0x40000000: 0, 0x60000000: 1}[p & 0xe0000000]])[p & 0x1fffffff:]
            uv = np.frombuffer(data[:len(xyz)*4], '<u2').reshape(-1, 2)/65535.
            atlas.append((xyz, uv, _triangles(cache, source, mesh), owner))
            return
        vi = cache.u(pervertex[block]+12)
        n, fmt, stride = source.unpack('IHH', buffers[vi])
        if n != len(xyz) or fmt != 6:
            raise ValueError('Geometry/light vertices do not correspond')
        entry = vertex.setdefault(vi, (xyz, _triangles(cache, source, mesh), []))
        if not np.allclose(entry[0], xyz):
            # a shared lighting buffer must be lit the same: keep the first placement, note the rest
            pass
        entry[2].append(owner)

    for index, (at, row) in enumerate(zip(instances, bindings)):
        definition = cache.unpack('h', at+52)[0]
        mesh, compression = collision.unpack('hh', definitions+definition*196+188)
        if mesh >= 0:
            ti = cache.unpack('h', at+56)[0]
            vi = cache.unpack('h', texcoords[ti]+12)[0] if ti >= 0 else None
            bind(row, _positions(cache, source, meshes, compressions, buffers, mesh, compression, at), f'instance:{index}', mesh, vi)
    clusters = cache.block(bsp+0xc4, 280)
    cluster_lighting = cache.block(lighting+0x10c, 4)
    if len(clusters) != len(cluster_lighting):
        raise ValueError('Cluster lighting count mismatch')
    for index, (at, row) in enumerate(zip(clusters, cluster_lighting)):
        mesh = cache.unpack('h', at+0xd8)[0]
        if mesh >= 0:
            bind(row, _positions(cache, source, meshes, compressions, buffers, mesh), f'cluster:{index}', mesh)
    return atlas, vertex


LUM = np.array([.2126, .7152, .0722])
GAMMA = 2.2
H2_DIR_K = 0.8          # linear SH strength for a fully directional Halo 2 texel (0.866 = irradiance zero opposite it)
H2_DIR_MIN_DOT = 0.3    # Halo 2 direction leaned toward the face normal to at least this
CHROMA_SIGMA = 3.0   # flat (Halo 1) lighting: colour smoothing radius in atlas texels (port_atlas)


class H2Lighting:
    """Halo 2 lighting triangles (h2_lightmap_extract.py npz) with a sample-point search."""

    def __init__(self, path):
        from scipy.spatial import cKDTree
        d = np.load(path)
        self.P, self.UV, self.PG, self.COL = d['pos'], d['uv'], d['page'], d['col']
        self.DIR = d['dir'] if 'dir' in d.files else None
        self.OVER = d['over'] if 'over' in d.files else None   # triangles that win on their own plane (h1_level.py behind_ladders)
        self.last_dir = None   # Halo 2 light direction at the points of the last sample() (None without `dir`)
        self.pages = {int(k[6:]): d[k] for k in d.files if k.startswith('pages_')}
        fn = np.cross(self.P[:, 1]-self.P[:, 0], self.P[:, 2]-self.P[:, 0])
        area = np.linalg.norm(fn, axis=1)/2
        fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
        fn[(fn*d['nrm'].mean(1)).sum(1) < 0] *= -1
        self.FN = fn
        # Page triangles whose lightmap coordinates are all one point carry no lighting of their own (Turf's flag-base
        # ring decal: every corner at page texel 0,0, a bright corner, so the ring rendered white, 2026-12-11). Halo 2
        # draws such transparent decals with the surface's light underneath: leave them out, so the search finds it.
        self.skipped = (self.PG >= 0) & (np.ptp(self.UV, axis=1).max(1) < 1e-6)
        rng = np.random.default_rng(1)
        pts, ids = [], []
        for i in np.flatnonzero(~self.skipped):
            k = max(3, int(area[i]/0.01))
            r = rng.random((k, 2)); m = r.sum(1) > 1; r[m] = 1-r[m]
            pts.append(self.P[i, 0]+r[:, :1]*(self.P[i, 1]-self.P[i, 0])+r[:, 1:]*(self.P[i, 2]-self.P[i, 0]))
            ids.append(np.full(k, i))
        self.ids = np.concatenate(ids)
        self.tree = cKDTree(np.concatenate(pts))

    def _override(self, p, n, min_dot, tri, found):
        """Points lying on an OVER triangle take it, tested exactly (the random sample points missed some, 2026-12-22)."""
        if self.OVER is None or not self.OVER.any() or not len(p): return
        from scipy.spatial import cKDTree
        tree = cKDTree(p); best = np.full(len(p), .01)
        for i in np.flatnonzero(self.OVER):
            T = self.P[i]; c = T.mean(0); k = np.array(tree.query_ball_point(c, np.linalg.norm(T-c, axis=1).max()+.02), int)
            if not len(k): continue
            v0, v1, v2 = T[1]-T[0], T[2]-T[0], p[k]-T[0]; d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1; den = d00*d11-d01*d01
            if den < 1e-18: continue
            d20, d21 = v2 @ v0, v2 @ v1; bv = (d11*d20-d01*d21)/den; bw = (d00*d21-d01*d20)/den; plane = np.abs(v2 @ self.FN[i])
            k = k[(n[k] @ self.FN[i] > min_dot) & (bv >= -.02) & (bw >= -.02) & (bv+bw <= 1.02) & (plane < best[k])]
            best[k] = np.abs((p[k]-T[0]) @ self.FN[i]); tri[k] = i; found[k] = True

    def sample(self, p, n, min_dot=.9):
        """Halo 2 page colour (0..1, as stored) at world points p with normals n; found = a facing triangle was near."""
        if len(p) > 250000:   # in parts: the per-candidate arrays below are 16 per point
            parts, dirs = [], []
            for k in range(0, len(p), 250000):
                parts.append(self.sample(p[k:k+250000], n[k:k+250000], min_dot)); dirs.append(self.last_dir)
            self.last_dir = None if self.DIR is None else np.concatenate(dirs)
            return np.concatenate([a for a, _ in parts]), np.concatenate([b for _, b in parts])
        # only candidates within 0.5 units can count (found below), so the search stops there: same result, and far
        # faster where texels have no lighting triangle near (h1bundle 2026-12-18: several sections, 11.7M sample points)
        d, j = self.tree.query(p, k=16, distance_upper_bound=.5)
        j = np.minimum(j, len(self.ids)-1)
        cand = self.ids[j]
        dots = np.einsum('ij,ikj->ik', n, self.FN[cand])
        dd = np.where(dots > min_dot, d, np.inf)
        # Prefer a candidate triangle the point lies on (inside its edges, near its plane): the nearest sample point can
        # belong to a small neighbour, whose clipped barycentric colour then repeats its edge texel in steps (Prisoner's
        # walls, h1bundle 2026-12-18). Otherwise the nearest facing candidate, as before.
        A, B, C = self.P[cand, 0], self.P[cand, 1], self.P[cand, 2]
        v0, v1, v2 = B-A, C-A, p[:, None, :]-A
        d00 = (v0*v0).sum(2); d01 = (v0*v1).sum(2); d11 = (v1*v1).sum(2); d20 = (v2*v0).sum(2); d21 = (v2*v1).sum(2)
        den = np.where(np.abs(d00*d11-d01*d01) > 1e-18, d00*d11-d01*d01, 1e-18)
        bv = (d11*d20-d01*d21)/den; bw = (d00*d21-d01*d20)/den
        plane = np.abs((v2*self.FN[cand]).sum(2))
        inside = (bv >= -1e-4) & (bw >= -1e-4) & (bv+bw <= 1+1e-4) & (plane < .5) & np.isfinite(dd)
        di = np.where(inside, plane, np.inf)
        best = np.where(inside.any(1), di.argmin(1), dd.argmin(1)); found = np.isfinite(dd.min(1)) & (dd.min(1) < .5)
        tri = cand[np.arange(len(cand)), best]
        self._override(p, n, min_dot, tri, found)
        A, B, C = self.P[tri, 0], self.P[tri, 1], self.P[tri, 2]
        v0, v1, v2 = B-A, C-A, p-A
        d00 = (v0*v0).sum(1); d01 = (v0*v1).sum(1); d11 = (v1*v1).sum(1); d20 = (v2*v0).sum(1); d21 = (v2*v1).sum(1)
        den = d00*d11-d01*d01
        bv = (d11*d20-d01*d21)/den; bw = (d00*d21-d01*d20)/den
        bar = np.clip(np.stack([1-bv-bw, bv, bw], 1), 0, None); bar /= bar.sum(1, keepdims=True)
        out = np.zeros((len(p), 3))
        self.last_dir = None if self.DIR is None else (bar[:, :, None]*self.DIR[tri]).sum(1)
        pg = self.PG[tri]
        pv = pg < 0
        out[pv] = (bar[pv, :, None]*self.COL[tri[pv]]).sum(1)
        uv = (bar[:, :, None]*self.UV[tri]).sum(1)
        for k in np.unique(pg[~pv]):
            m = pg == k
            img = self.pages[int(k)]; h, w = img.shape[:2]
            x = uv[m, 0]*w-.5; y = uv[m, 1]*h-.5
            x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x-x0)[:, None]; fy = (y-y0)[:, None]
            def g(xx, yy): return img[np.clip(yy, 0, h-1), np.clip(xx, 0, w-1)].astype(np.float64)/255
            out[m] = g(x0, y0)*(1-fx)*(1-fy)+g(x0+1, y0)*fx*(1-fy)+g(x0, y0+1)*(1-fx)*fy+g(x0+1, y0+1)*fx*fy
        return out, found


def irradiance(coef, n):
    return .886227*coef[:, 0]+1.023328*(-coef[:, 1]*n[:, 1:2]+coef[:, 2]*n[:, 2:3]-coef[:, 3]*n[:, 0:1])


def h2_directional(n, d, target):
    """SH c0..c3 (N,4,3) along Halo 2 light directions d (N,3, length = directionality), irradiance target at n."""
    L = np.linalg.norm(d, axis=1); u = d/np.maximum(L, 1e-9)[:, None]
    c = (u*n).sum(1)
    w = u-c[:, None]*n; wl = np.linalg.norm(w, axis=1)
    lean = c < H2_DIR_MIN_DOT
    wt = np.where(wl[:, None] > 1e-6, w/np.maximum(wl, 1e-9)[:, None], 0)
    u[lean] = H2_DIR_MIN_DOT*n[lean]+np.sqrt(1-H2_DIR_MIN_DOT**2)*wt[lean]
    u[lean & (wl < 1e-6)] = n[lean & (wl < 1e-6)]
    u /= np.linalg.norm(u, axis=1)[:, None]
    K = H2_DIR_K*np.clip(L, 0, 1)
    E1 = .886227+1.023328*K*(u*n).sum(1)
    sc = target/E1[:, None]
    out = np.empty((len(n), 4, 3))
    out[:, 0] = sc
    out[:, 1] = -(K*u[:, 1])[:, None]*sc; out[:, 2] = (K*u[:, 2])[:, None]*sc; out[:, 3] = -(K*u[:, 0])[:, None]*sc
    return out


def relight(coef, intensity, n, target, force=None, dirs=None):
    """coef (N,4,3) SH c0..c3, intensity (N,3), normals (N,3), target irradiance (N,3) -> new coef, intensity, fallback
    mask. force: texels that take the direction-free form regardless. dirs: Halo 2 light directions (N,3) or None."""
    E = irradiance(coef, n)
    ok = (E > .02*target).all(1) & (target > 0).all(1)
    if force is not None:
        ok &= ~force
    f = np.where(ok[:, None], target/np.where(E > 0, E, 1), 0)
    out = coef*f[:, None, :]
    inten = intensity*f
    fb = ~ok
    c0 = target[fb]/(.886227+1.023328*.5)
    out[fb, 0] = c0
    out[fb, 1] = -.5*c0*n[fb, 1:2]; out[fb, 2] = .5*c0*n[fb, 2:3]; out[fb, 3] = -.5*c0*n[fb, 0:1]
    inten[fb] = 0
    if dirs is not None:
        h = (np.linalg.norm(dirs, axis=1) > .1) & (target > 0).all(1)
        if force is not None:
            h &= ~force
        out[h] = h2_directional(n[h], dirs[h], target[h])
        fb = fb & ~h
    return out, inten, fb


def _decode_pairs(raw, w, h, n):
    from PIL import Image
    size = w*h
    s = [np.asarray(Image.frombytes('RGBA', (w, h), raw[i*size:(i+1)*size], 'bcn', 3), np.float64)/255 for i in range(n)]
    return [((s[2*k][..., :3]+s[2*k+1][..., :3])*2-2)*(s[2*k][..., 3]*s[2*k+1][..., 3])[..., None] for k in range(n//2)]


def _encode_pair(values):
    """values (H,W,3) in decoded units (|value| <= 1) -> two BC3 slices, as encode_c0 in powerhouse_room_atlas.py."""
    import io
    from PIL import Image
    m = np.abs(values).max(2)
    if not np.isfinite(values).all():
        raise ValueError('Non-finite lightmap value')
    clipped = int((m > 1).sum())
    values = values/np.maximum(m, 1)[..., None]; m = np.minimum(m, 1)
    rgba = np.zeros((*m.shape, 4))
    rgba[..., :3] = .5+np.divide(values, m[..., None], out=np.zeros_like(values), where=m[..., None] > 0)*.25
    product = m*255**2
    lower = np.maximum(1, np.floor(np.sqrt(product))); upper = np.maximum(1, np.ceil(np.sqrt(product)))
    pl = np.rint(product/lower).clip(0, 255); pu = np.rint(product/upper).clip(0, 255)
    choose = abs(lower*pl-product) <= abs(upper*pu-product)
    a = np.rint(rgba*255).clip(0, 255).astype(np.uint8); b = a.copy()
    a[..., 3] = np.where(choose, lower, upper).astype(np.uint8); b[..., 3] = np.where(choose, pl, pu).astype(np.uint8)
    out = []
    for img in (a, b):
        st = io.BytesIO(); Image.fromarray(img).save(st, format='DDS', pixel_format='DXT5')
        dds = st.getvalue()
        if dds[84:88] != b'DXT5':
            raise ValueError('Unexpected DDS encoding')
        out.append(dds[128:])
    return out, clipped


def raster(atlas, w, h):
    """Texel world position and face normal for every atlas texel whose centre lies in a triangle."""
    pos = np.zeros((h, w, 3)); nrm = np.zeros((h, w, 3)); cov = np.zeros((h, w), bool)
    for xyz, uv, tris, owner in atlas:
        pix = uv*np.array([w, h])-.5
        for t in tris:
            p = pix[t]; a, b, c = p
            det = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(det) < 1e-9:
                continue
            lo = np.maximum(np.ceil(p.min(0)).astype(int), 0); hi = np.minimum(np.floor(p.max(0)).astype(int), [w-1, h-1])
            if np.any(hi < lo):
                continue
            x, y = np.meshgrid(np.arange(lo[0], hi[0]+1), np.arange(lo[1], hi[1]+1))
            u = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/det
            v = ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/det
            ins = (u >= -1e-6) & (v >= -1e-6) & (1-u-v >= -1e-6)
            if not ins.any():
                continue
            P = xyz[t]; nn = np.cross(P[1]-P[0], P[2]-P[0]); ln = np.linalg.norm(nn)
            if ln < 1e-12:
                continue
            xx, yy, uu, vv = x[ins], y[ins], u[ins, None], v[ins, None]
            pos[yy, xx] = uu*P[0]+vv*P[1]+(1-uu-vv)*P[2]; nrm[yy, xx] = nn/ln; cov[yy, xx] = True
    return pos, nrm, cov


def port_atlas(sh_raw, int_raw, w, h, atlas, h2, gain_atlas, flat=False, chroma=False):
    """New SH (8 slices) and intensity (2 slices) BC3 pixel data; report dict."""
    from scipy.ndimage import distance_transform_edt
    coef = _decode_pairs(sh_raw, w, h, 8); inten = _decode_pairs(int_raw, w, h, 2)[0]
    pos, nrm, cov = raster(atlas, w, h)
    colour, found = h2.sample(pos[cov], nrm[cov])
    hdir = None if h2.last_dir is None else h2.last_dir[found]
    sel = np.zeros_like(cov); sel[cov] = found
    target = gain_atlas*colour[found]**GAMMA
    if flat or chroma:
        # chroma alone (Turf, 2026-12-21): Halo 2's palettised pages give the same blotches in shadow.
        # Halo 1's lightmap pages hold 5:6:5 colour, so in dark places each channel has only a few levels and the colour
        # comes out as pink/blue/purple blotches once brightened (Prisoner, user 2026-12-19: "dark areas have a sort of
        # low resolution look in the shadows"). Each texel keeps its own brightness exactly; its colour becomes the
        # brightness-weighted colour of its neighbourhood (Gaussian, CHROMA_SIGMA atlas texels, about one Halo 1 texel).
        from scipy.ndimage import gaussian_filter
        img = np.zeros((h, w, 3)); img[sel] = target
        lum = target@LUM; limg = np.zeros((h, w)); limg[sel] = lum
        num = np.stack([gaussian_filter(img[..., k], CHROMA_SIGMA) for k in range(3)], -1)[sel]
        den = gaussian_filter(limg, CHROMA_SIGMA)[sel]
        ok = (den > 1e-12) & (lum > 0)
        target[ok] = num[ok]/den[ok, None]*lum[ok, None]
    c = np.stack([x[sel] for x in coef], 1)
    dist, (iy, ix) = distance_transform_edt(~sel, return_indices=True)
    fill = (~sel) & (dist <= 3)
    ys, xs = np.nonzero(sel)
    force = np.full(len(ys), bool(flat))   # flat: every texel direction-free (--h2-lightmap-flat, Halo 1 lighting)
    # BC3 keeps each coefficient to a few percent, but where the directional terms nearly cancel the ambient one
    # (faces turned from the kit bake's light) that error becomes a black or coloured speck. Texels whose encoded
    # irradiance strays more than 1.6x from the target, and the rest of their 4x4 block, are re-done direction-free.
    for attempt in range(4):
        newc, newi, fb = relight(c, inten[sel], nrm[sel], target, force, hdir)
        out_c = [x.copy() for x in coef]; out_i = inten.copy()
        for k in range(4):
            out_c[k][sel] = newc[:, k]; out_c[k][fill] = out_c[k][iy[fill], ix[fill]]
        out_i[sel] = newi; out_i[fill] = out_i[iy[fill], ix[fill]]
        sh, clipped = [], 0
        for k in range(4):
            pair, cl = _encode_pair(out_c[k]); sh += pair; clipped += cl
        got = irradiance(np.stack([x[sel] for x in _decode_pairs(b''.join(sh), w, h, 8)], 1), nrm[sel])
        bad = ((got <= 0) | (np.abs(np.log2(np.maximum(got, 1e-9)/np.maximum(target, 1e-9))) > .7)).any(1) & ~force
        if attempt == 3 or not bad.any():
            break
        blocks = np.zeros((h//4, w//4), bool); blocks[ys[bad]//4, xs[bad]//4] = True
        force |= blocks[ys//4, xs//4]
    ip, cl = _encode_pair(out_i); clipped += cl
    return b''.join(sh), b''.join(ip), dict(texels=int(cov.sum()), matched=int(sel.sum()), fallback=int(fb.sum()),
                                            still_off=int(bad.sum()), passes=attempt+1,
                                            gutter_filled=int(fill.sum()), clipped=clipped,
                                            target_median=float(np.median(target@LUM)))


def port_vertices(raw, control, fixes, vertex, h2, gain):
    """Rewrite per-vertex lighting records (converted 360 buffers) with Halo 2's lighting; returns new raw and report."""
    from reach_lighting import pack_lighting_coefficients
    raw = bytearray(raw)
    table = fixes[28] & 0x1fffffff
    done, fallback, missing = 0, 0, 0
    for vi, (xyz, tris, owners) in vertex.items():
        descriptor = fixes[table+vi*12] & 0x1fffffff
        n, fmt, stride = struct.unpack_from('>IHH', control, descriptor)
        if (n, fmt, stride) != (len(xyz), 6, 20):
            raise ValueError('Converted per-vertex lighting layout changed')
        offset = fixes[descriptor+20] & 0x1fffffff
        rec = np.frombuffer(bytes(raw[offset:offset+n*20]), np.int8).reshape(n, 5, 4)
        # record colour k: byte 0 = quarter-stop exponent, bytes 1..3 = b, g, r mantissas (fill_vertices layout)
        col = rec[:, :, [3, 2, 1]].astype(float)/127*np.exp2(rec[:, :, 0].astype(float)/4)[:, :, None]
        fn = np.cross(xyz[tris[:, 1]]-xyz[tris[:, 0]], xyz[tris[:, 2]]-xyz[tris[:, 0]])
        vn = np.zeros_like(xyz)
        for k in range(3):
            np.add.at(vn, tris[:, k], fn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
        colour, found = h2.sample(xyz, vn, .5)
        vdir = h2.last_dir
        if not found.all():
            c2, f2 = h2.sample(xyz, vn, -1.)
            if vdir is not None:
                vdir[~found] = h2.last_dir[~found]
            colour[~found] = c2[~found]; found |= f2
        missing += int((~found).sum())
        target = gain*colour**GAMMA
        newc, newi, fb = relight(col[:, 1:], col[:, 0], vn, target, dirs=vdir)
        keep = ~found
        newc[keep] = col[keep, 1:]; newi[keep] = col[keep, 0]
        allc = np.concatenate([newi[:, None], newc], 1).astype(np.float32)
        allc[np.abs(allc) < 1e-7] = 0   # below the record's smallest exponent (2^-31.75); scaled-down kit values reach it
        raw[offset:offset+n*20] = pack_lighting_coefficients(allc)
        done += 1; fallback += int(fb.sum())
    return bytes(raw), dict(buffers=done, fallback_vertices=fallback, unmatched_vertices=missing)


def _array(cache, bitmaps, tag, depth_expected):
    from encode_bitmap import mip_size
    info = bitmaps.info(tag)
    if len(info) != 1 or info[0]['format'] != 16 or info[0]['mips'] != 1:
        raise ValueError('Halo 2 lighting port requires single-mip BC3 lightmap arrays')
    row = cache.block(cache.tags[tag]['offset']+96, 56)[0]
    if cache.data[row+8] != depth_expected or cache.unpack('H', row+10)[0] != 3:
        raise ValueError('Unexpected lightmap array depth')
    w, h = info[0]['width'], info[0]['height']
    px = bitmaps.pixels(tag)
    if len(px) != mip_size(w, h, 16)*depth_expected:
        raise ValueError('Unexpected lightmap array size')
    return px, w, h, cache.data[row+21]


def atlas_textures(cache, lighting, bitmaps):
    """{bitmap tag index: (record, control, raw)} for the SH and intensity arrays of one Lbsp, plus a report."""
    from encode_bitmap import encode_lightmap_pixels
    done = getattr(cache, 'h2_lightmap_textures', {})
    if lighting in done:
        return done[lighting]
    sh_tag = cache.u(lighting+0xe0+12) & 65535
    in_tag = cache.u(lighting+0xf0+12) & 65535
    sh, w, h, curve = _array(cache, bitmaps, sh_tag, 8)
    it, w2, h2_, curve2 = _array(cache, bitmaps, in_tag, 2)
    if (w, h) != (w2, h2_):
        raise ValueError('SH and intensity arrays differ in size')
    scale = cache.unpack('f', lighting+8)[0]
    atlas = cache.h2_lightmap_geometry[lighting]
    if not hasattr(cache, 'h2_lightmap_scale'): cache.h2_lightmap_scale = {}
    if scale < 1e-2:
        # A section baked with no light at all: the kit writes scale 1e-4, every carried value clipped and the room came out
        # black (h1bundle's starting box, 2026-12-22). 2 x gain holds full page brightness; lightmap_importer writes it.
        scale = 2*cache.h2_lightmap_gain
    nsh, nit, report = port_atlas(sh, it, w, h, atlas, cache.h2_lightmap, cache.h2_lightmap_gain/scale, getattr(cache, 'h2_lightmap_flat', False),
                                  getattr(cache, 'h2_lightmap_chroma', False))
    report['sh_scale'] = cache.h2_lightmap_scale[lighting] = scale
    result = ({sh_tag: encode_lightmap_pixels(nsh, w, h, 8, curve), in_tag: encode_lightmap_pixels(nit, w, h, 2, curve2)}, report)
    done[lighting] = result
    cache.h2_lightmap_textures = done
    return result


def apply_bsp(cache, bsp, lighting, source, converted):
    """BSP conversion hook: per-vertex records rewritten in `converted`, atlas geometry kept for the lightmap import."""
    if getattr(cache, 'h2_lightmap', None) is None:
        return None
    atlas, vertex = gather(cache, bsp, lighting, source)
    import os
    if os.environ.get('H2_DENSITY_OUT'):  # diagnostic: atlas texels per metre per mesh (uv units, x atlas size later)
        rows = []
        for xyz, uv, tris, owner in atlas:
            p, q = xyz[tris], uv[tris]
            wa = np.linalg.norm(np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]), axis=1)/2
            ua = np.abs(np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]))/2
            ok = wa > 1e-6
            rows.append(dict(owner=owner, area=float(wa.sum()), uv_area=float(ua.sum()), centre=xyz.mean(0).tolist(),
                             tri_density=np.sqrt(ua[ok]/wa[ok]).tolist() if ok.any() else [],
                             tri_centre=p[ok].mean(1).round(2).tolist()))
        import json
        json.dump(rows, open(os.environ['H2_DENSITY_OUT'], 'w'))
    if not hasattr(cache, 'h2_lightmap_geometry'):
        cache.h2_lightmap_geometry = {}
    cache.h2_lightmap_geometry[lighting] = atlas
    raw, report = port_vertices(converted['raw'], converted['control'], dict(converted['fixups']), vertex,
                                cache.h2_lightmap, cache.h2_lightmap_gain)
    converted['raw'] = raw
    report.update(atlas_meshes=len(atlas), gain=cache.h2_lightmap_gain, gamma=GAMMA)
    return report
