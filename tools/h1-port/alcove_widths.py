"""Width of each teleporter alcove, measured on Halo 1's collision (the bundle's ASS collision triangles): from each
shield's origin, rays along the shield's sideways axis at several heights and depths to the nearest wall each side.
The CE wall teleporter's box trigger (1.084 long, from the portal model) does not reach the walls of every alcove, so a
player walking along an alcove side could miss it (user 2026-12-18). make_layouts.py sizes each placement's box from this.
Library: widths(section, shields) -> [(left, right)] per shield; run alone it prints them for the three maps."""
import sys, math, numpy as np
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\map-review\speed-review')
import ass_io
D = r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\data\levels\test\h1bundle\structure'
_cache = {}

def collision(section):
    if section not in _cache:
        a = ass_io.read(D + '\\' + section + '.ass'); o = a['objs'][0]; P = np.array(o.pos) / 100.0
        tri = [list(t[1:4]) for t in o.tris if a['mats'][t[0]][0].startswith('"coll_')]
        _cache[section] = P[np.array(tri)]
    return _cache[section]

def hit(T, o, d, far=4.0):
    """Nearest distance along d from o to any triangle of T (Moller-Trumbore), or far."""
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    pv = np.cross(d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-9
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - T[:, 0]
    u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv * d).sum(1) * inv; t = (qv * e2).sum(1) * inv
    m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4) & (t < far)
    return float(t[m].min()) if m.any() else far

MARGIN = 0.1   # past each wall, so the edge of the opening is covered
def box(left, right):
    """Box length (full, centred on the shield) reaching both walls plus MARGIN, never under the installed 1.084132."""
    return max(1.084132, 2 * (max(left, right) + MARGIN))

def widths(section, shields):
    """shields: [(x, y, z, yaw radians)] in bundle coordinates -> [(left, right)] wall distances (widest over samples)."""
    T = collision(section); out = []
    for x, y, z, yaw in shields:
        f = np.array([math.cos(yaw), math.sin(yaw), 0.]); l = np.array([-math.sin(yaw), math.cos(yaw), 0.])
        near = T[(np.abs(T.mean(1) - [x, y, z]) < 6).all(1)]
        sides = []
        for s in (1, -1):
            # widest point of the opening from the shield back 0.3 out (the alcove opens behind the shield's
            # facing), so the box reaches both walls wherever a player walks in
            d = [hit(near, np.array([x, y, z]) + f * df + [0, 0, dz], s * l) for df in (0.0, -0.15, -0.3) for dz in (0.3, 0.9)]   # knee and chest: higher rays pass over the opening
            d = [v for v in d if v < 2.0]   # a ray that finds no wall within 2 units left the alcove (above or past its mouth)
            sides.append(max(d) if d else None)
        # a side with no wall (Boarding Action's lower-deck shield at 1.85,241.56 stands against one wall only, in Halo 1's
        # render and collision alike) takes the walled side's reach
        if sides[0] is None and sides[1] is None: raise ValueError('no alcove wall beside the shield at %.2f,%.2f' % (x, y))
        out.append(tuple(v if v is not None else max(w for w in sides if w is not None) for v in sides))
    return out

if __name__ == '__main__':
    sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\h1-port'); import h1tags
    for section, tag, off in (('chiron34', r'levels\test\putput\putput', (120, 60, 0)), ('boardingaction', r'levels\test\boardingaction\boardingaction', (0, 250, 0))):
        s = h1tags.read(tag + '.scenario')['Data']; pal = [q['name']['path'] for q in s['scenery palette']]
        sh = [(q['position'][0] + off[0], q['position'][1] + off[1], q['position'][2] + off[2], math.radians(q['rotation'][0]))
              for q in s['scenery'] if 0 <= q['type'] < len(pal) and pal[q['type']].endswith('teleporter')]
        for p, (a, b) in zip(sh, widths(section, sh)): print(section, [round(v, 2) for v in p[:3]], 'left %.3f right %.3f box %.3f' % (a, b, box(a, b)))


def outward(section, shields, far=8.0):
    """For each shield (x, y, z, yaw): its yaw turned to face out of its alcove, into the room. Rays from 1.0 above the
    shield along +-forward: the alcove's back wall is the near side. Halo 3 turns a teleported player by the two ends'
    facings (seen 2026-12-19: Halo 1's mixed facings left players exiting into the destination's back wall), so every
    end must face its room the same way."""
    T = collision(section); out = []
    for x, y, z, yaw in shields:
        o = np.array([x, y, z + 1.0]); f = np.array([math.cos(yaw), math.sin(yaw), 0.0])
        ahead, behind = hit(T, o, f, far), hit(T, o, -f, far)
        if min(ahead, behind) > 2.0: raise ValueError('no alcove wall near the shield at %.2f %.2f %.2f' % (x, y, z))
        out.append(yaw if ahead > behind else yaw + math.pi)
    return out

