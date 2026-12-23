"""Generate Spartan's per-piece magnet tables from the clean-room spec.

Input : tools/h4-forge/spec/06-magnet-placement-rules.md, section 7 (each magnet
        described as a feature of our own piece, in our coordinates).
Output: halo3mp/src/forge/forge_magnets.cpp (code tables; no data file).
Rows the parser cannot place unambiguously are reported and must be authored
by hand in OVERRIDES below.

Usage: python generate_magnet_tables.py <06-magnet-placement-rules.md> <forge_magnets.cpp> <palettes.json>

Tables are bound to Forge palette names; Spartan matches them at run time against
the names in the map file it loaded, so a rebuilt map keeps its magnets.
palettes.json (from extract_palettes.py) lists the names in the installed maps with
each piece's model bounds: every piece bound to a spec table must have the spec's
"Our bounds" (within 0.011), or nothing is written.
"""
import json
import math
import re
import sys

from derived_magnets import DERIVED

SPEC, OUT, PALETTES = sys.argv[1:4]
# Void (1755): its pieces are Reach Forge World objects under their own object names. A spec table is bound to a
# Void piece when the names match (pieces shared with Gulch/Cove) or through VOID_NAMES below (Void object name ->
# spec name; user 2026-11-28 "write magnets for the remaining pieces"). Every bound piece's model bounds were
# checked against the spec's "Our bounds" (all within 0.01).
VOID_NAMES = {
    'ff_large_brace': 'Brace, Large', 'ff_plat_1x1_flat': 'Block, 1x1, Flat', 'ff_plat_1x1_short': 'Block, 1x1, Short',
    'ff_plat_1x1_tall': 'Block, 1x1 Tall', 'ff_plat_1x1_tall_thin': 'Block, 1x1, Tall and Thin',
    'ff_plat_1x2': 'Block, 1x2', 'ff_plat_1x4': 'Block, 1x4', 'ff_plat_2x1_flat': 'Block, 2x1, Flat',
    'ff_plat_2x2': 'Block, 2x2', 'ff_plat_2x2_45': 'Corner, 45 Degrees', 'ff_plat_2x2_corner': 'Corner, 2x2',
    'ff_plat_2x2_flat': 'Block, 2x2, Flat', 'ff_plat_2x2_short': 'Block 2x2, Short', 'ff_plat_2x2_tall': 'Block, 2x2, Tall',
    'ff_plat_2x3': 'Block, 2x3', 'ff_plat_2x4': 'Block, 2x4', 'ff_plat_3x1_flat': 'Block, 3x1, Flat',
    'ff_plat_3x3': 'Block, 3x3', 'ff_plat_3x3_flat': 'Block, 3x3, Flat', 'ff_plat_3x3_short': 'Block, 3x3, Short',
    'ff_plat_3x4': 'Block, 3x4', 'ff_plat_4x4': 'Block, 4x4', 'ff_plat_4x4_corner': 'Corner, 4x4',
    'ff_plat_4x4_flat': 'Block, 4x4, Flat', 'ff_plat_4x4_tall': 'Block, 4x4, Tall', 'ff_plat_4x6': 'Landing Pad',
    'ff_plat_5x1_flat': 'Block, 5x1, Short',   # Void's "Block 5x1, Flat": same bounds as the spec piece
    'ff_plat_y_cross': 'Platform, Y', 'ff_plat_y_cross_large': 'Platform, Y, Large', 'ff_pyramid': 'Pyramid',
    'ff_race_stunt_ramp': 'Ramp, Stunt', 'ff_railing_1': 'Railing, Small', 'ff_railing_2': 'Railing, Medium',
    'ff_railing_3': 'Railing, Long', 'ff_ramp_1x2': 'Ramp, 1x2', 'ff_ramp_1x2_shallow': 'Ramp, 1x2, Shallow',
    'ff_ramp_2x2': 'Ramp, 2x2', 'ff_ramp_3': 'Ramp, Bridge, Small', 'ff_ramp_4': 'Ramp, Bridge, Medium',
    'ff_ramp_4x2': 'Ramp, XL', 'ff_ramp_5': 'Ramp, Bridge, Large', 'ff_ramp_circle_large': 'Ramp, Circular, Large',
    'ff_ramp_circle_small': 'Ramp, Circular, Small', 'ff_ramp_plat': 'Platform, Ramped', 'ff_stair_case': 'Staircase',
    'ff_tunnel_3x3': 'Tunnel, Long', 'ff_walkway_small': 'Walkway, Large', 'ff_wall_2x2_window': 'Window, Double',
    'ff_wall_2x4': 'Wall, Double',
}

# Forge Gulch and Forge Cove names (packages of 2026-12-12) whose words differ from the spec's.
BASE_NAMES = {
    'brace_large': 'Brace, Large', 'corner_45': 'Corner, 45 Degrees', 'plat_2x2_corner': 'Corner, 2x2',
    'plat_4x4_corner': 'Corner, 4x4', 'plat_landing_pad': 'Landing Pad', 'plat_ramped': 'Platform, Ramped',
    'plat_y': 'Platform, Y', 'plat_y_large': 'Platform, Y, Large', 'block_5x1_flat': 'Block, 5x1, Short',
    'block_1x1_tall_thin': 'Block, 1x1, Tall and Thin', 'railing_short': 'Railing, Small', 'ramp_4x2': 'Ramp, XL', 'stair_case': 'Staircase', 'walkway': 'Walkway, Large',
}

# Void pieces with no spec table, derived from Void's own collision geometry by the spec 06 rules (user decision
# 2026-11-26, spec 06: "Derive magnets as best you can when you have no template"). Positions are the measured
# construction planes (collision surfaces of objects\levels\forge\<name> in Void_20261128_v3); frames: forward =
# outward face normal (U5), up +Z. Not authored: rocks and the grid (U10), Sniper Nest and Glass Sail (user
# decision, U10).
PX, NX, PY, NY = [1., 0., 0.], [-1., 0., 0.], [0., 1., 0.], [0., -1., 0.]
UP = [0., 0., 1.]


def box(x, y, z0, z1):
    """3.1 Box: midpoints of the 8 horizontal edges (top and bottom of each side face)."""
    rows = []
    for f, p in ((PX, (x, 0)), (NX, (-x, 0)), (PY, (0, y)), (NY, (0, -y))):
        rows += [([p[0], p[1], z1], f), ([p[0], p[1], z0], f)]
    return rows


def wall(x, y, z0, z1):
    """3.2 Wall: on each large face, top-edge and bottom-edge midpoints and both side edges at mid-height."""
    zm = (z0 + z1) / 2
    rows = []
    for f, yy in ((PY, y), (NY, -y)):
        rows += [([0, yy, z1], f), ([0, yy, z0], f), ([x, yy, zm], f), ([-x, yy, zm], f)]
    return rows


def arm(axis, end, faces, z0, z1):
    """One arm of an L/T/corner wall by the wall rule (3.2). axis: the arm runs along 'X' or 'Y'; end: the free
    end's coordinate; faces: two tuples (face coordinate, outward normal, face span start) for its two large
    faces. Gives each face's top and bottom edge midpoints and its free-end side edge at mid-height (the same
    places a plain wall has them, so walls continue in line and stack level)."""
    zm = (z0 + z1) / 2
    rows = []
    for c, f, start in faces:
        mid = (start + end) / 2
        at = (lambda a: [a, c]) if axis == 'X' else (lambda a: [c, a])
        rows += [(at(mid) + [z1], f), (at(mid) + [z0], f), (at(end) + [zm], f)]
    return rows


AUTHORED = [
    # name, kind, Void object name, rows, measured basis
    ('Block 1x1', 'Box', 'ff_plat_1x1', box(0.5, 0.5, -0.5, 0.5),
     'sides X,Y=+-0.5 from Z -0.5 to 0.5 (the 0.52 top is a 0.02 raised panel: trim, U1)'),
    ('Block 3x3, Tall', 'Box', 'ff_plat_3x3_tall', box(1.5, 1.5, -1.5, 1.5), 'cube X,Y,Z=+-1.5'),
    ('Block 4x4, Short', 'Box', 'ff_plat_4x4_short', box(2.0, 2.0, -0.25, 0.25), 'X,Y=+-2, Z=+-0.25'),
    ('Block 5x5, Flat', 'Box', 'ff_plat_5x5_flat', box(2.5, 2.5, -0.1, 0.1), 'X,Y=+-2.5, Z=+-0.1'),
    ('Window', 'Wall', 'ff_wall_2x1_window', wall(1.0, 0.1, -0.5, 0.495),
     'large faces Y=+-0.1, ends X=+-1, Z -0.5..0.495; the top is the narrow cap top (0.075 off the large face, '
     'where the construction planes meet) so stacked walls seat on the cap; the window adds none (3.2)'),
    ('Door, Double', 'Wall', 'ff_wall_2x1_door', [
        ([0, 0.1, 0.994], PY), ([0.925, 0.1, 0.0], PY), ([0, -0.1, 0.994], NY), ([-0.925, 0.1, 0.0], PY),
        ([-0.925, -0.1, 0.0], NY), ([0.925, -0.1, 0.0], NY), ([0.925, 0.1, 0.497], PY), ([0.925, -0.1, 0.497], NY),
        ([-0.925, 0.1, 0.497], PY), ([-0.925, -0.1, 0.497], NY)],
     'door wall (3.2) with the roles of Door, 2: faces Y=+-0.1, arched doorway between posts X=+-0.85..1.0 (post '
     'centres +-0.925); top centre of each face at the cap top 0.994, each post foot at Z=0 and at mid-height 0.497'),
    ('Wall, Corner', 'Wall', 'ff_wall_2x1_corner',
     arm('X', 1.4, ((-0.7, NY, -0.6), (-0.5, PY, -0.4)), -0.495, 0.495)
     + arm('Y', 1.3, ((-0.6, NX, -0.7), (-0.4, PX, -0.5)), -0.495, 0.495),
     'L of two 0.2-thick arms, Z +-0.495: X arm faces Y=-0.7 (outer) / -0.5 (inner) ending at X=1.4, Y arm faces '
     'X=-0.6 (outer) / -0.4 (inner) ending at Y=1.3. Wall rule per arm (3.2): top and bottom edge midpoints of each '
     'face, free-end side edge at mid-height, so plain walls continue it in line'),
    ('Ramp, 2x2, Steep', 'Ramp / wedge', 'ff_ramp_2x2_steep', [([-1.0, 0, 0.0], NX), ([1.0, 0, 2.0], PX)],
     'hollow wedge like Ramp, 2x2 rising from X=-1, Z=0 to X=1, Z=2: low-end bottom and high-end top midpoints (3.4)'),
    ('Bridge, Diagonal, Small', 'Bridge / walkway', 'ff_bridge_diag_short', [([2.0, -1.0, 0.0], PX), ([-1.0, 2.0, 0.0], PY)],
     'Bridge Diag at 4x4: end faces X=2 (Y -2..0) and Y=2 (X -2..0), deck Z=0 (3.5; one per end, as Bridge Diag)'),
    ('Tunnel, Short', 'Bridge / walkway', 'ff_tunnel_2x1', [
        ([0, -0.5, 2.0], NY), ([0.8, -0.5, 0.0], NY), ([-0.8, 0.5, 0.0], PY), ([0, 0.5, 2.0], PY),
        ([-1.0, 0, 1.9], NX), ([1.0, 0, 1.9], PX), ([-0.8, -0.5, 0.0], NY), ([-1.0, 0, 0.0], NX), ([1.0, 0, 0.0], PX),
        ([0.8, 0.5, 0.0], PY)],
     'the 10 roles of Tunnel, Long on our piece: mouths Y=+-0.5, walls between X=+-0.6 and +-1.0 (mouth sides at the '
     'wall centre +-0.8, floor Z=0), mouth top centre Z=2.0, outer sides X=+-1 at floor and at 1.9 below the roof chamfer'),
    ('Platform, Large', 'Structure', 'ff_plat_tower_4x4', box(2.0, 2.0, 0.0, 1.0) + [
        ([1.2, 0, -2.0], PX), ([-1.2, 0, -2.0], NX), ([0, 1.2, -2.0], PY), ([0, -1.2, -2.0], NY)],
     '4x4 deck X,Y=+-2 from Z 0 to 1 (box rule, 3.1) on a pedestal X,Y=+-1.2, solid to Z=-1.5 then four corner '
     'legs to Z=-2: one virtual foot at the middle of each pedestal side at Z=-2 (0.5 from the nearest leg, as '
     'Bunker Stair #9) so the platform centres on what it stands on (3.9, U2)'),
]

# Stock Sandbox (map 730, user 2026-11-29: "the same magnets work on Sandbox ... bespoke magnets as the map has never
# had them"). Halo 3's own hand-modelled pieces: no spec table fits, so every set is derived from the piece's
# collision geometry in the stock sandbox.map (objects\levels\dlc\sandbox\...) by the spec 06 rules, on its measured
# construction planes (the pieces are not grid-exact or centred, so the planes are per piece). Frames: forward =
# outward face normal (U5), up +Z; top-centre magnets face +Z. Man Cannon uses its spec table (same stock object as
# Forge Gulch's). No magnets (U10): barricade, antenna mast, fusion coil, pallet, grav lift, shield door, sword
# holder, lights, screen effects, golf items, damage sphere.
TOP = [0., 0., 1.]


def box8(x0, x1, y0, y1, z0, z1):
    """3.1 Box on measured planes: top and bottom edge midpoints of the four sides."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rows = []
    for f, p in ((PX, (x1, cy)), (NX, (x0, cy)), (PY, (cx, y1)), (NY, (cx, y0))):
        rows += [([p[0], p[1], z1], f), ([p[0], p[1], z0], f)]
    return rows


def wall8(x0, x1, yp, yn, z0, z1):
    """3.2 Wall: on each large face (Y=yp facing +Y, Y=yn facing -Y) top and bottom midpoints and both side edges."""
    cx, zm = (x0 + x1) / 2, (z0 + z1) / 2
    rows = []
    for f, y in ((PY, yp), (NY, yn)):
        rows += [([cx, y, z1], f), ([cx, y, z0], f), ([x1, y, zm], f), ([x0, y, zm], f)]
    return rows


def door10(x0, x1, yp, yn, z0, z1, post0, post1):
    """3.2 door wall with Door, 2's roles: top centre of each face, each post's foot and mid-height on each face."""
    cx, zm = (x0 + x1) / 2, (z0 + z1) / 2
    rows = [([cx, yp, z1], PY), ([cx, yn, z1], NY)]
    for x in (post0, post1):
        rows += [([x, yp, z0], PY), ([x, yn, z0], NY), ([x, yp, zm], PY), ([x, yn, zm], NY)]
    return rows


def wedge3(low, high, z0, ztop):
    """3.4 solid wedge: low-end bottom, high-end bottom, high-end top. low/high = (x, y, forward)."""
    return [([low[0], low[1], z0], low[2]), ([high[0], high[1], z0], high[2]), ([high[0], high[1], ztop], high[2])]


def mouth(c, n, zfloor, ztop):
    """3.8 opening threshold: on the mouth's outer plane, centred, at floor level and at the roof."""
    f = [n[0], n[1], 0.]
    return [([c[0], c[1], zfloor], f), ([c[0], c[1], ztop], f)]


def column(x0, x1, y0, y1, z0, z1, tall):
    """3.1 square post: the 8 edge midpoints; posts 2.5 or more tall also get the top-face centre."""
    rows = box8(x0, x1, y0, y1, z0, z1)
    if tall:
        rows.append(([(x0 + x1) / 2, (y0 + y1) / 2, z1], TOP))
    return rows


D2 = 0.7071068
SANDBOX_AUTHORED = [
    # name, kind, palette name, rows, measured basis
    ('Sandbox Wall', 'Wall', 'sand_wall', wall8(-0.893, 0.913, 0.086, -0.104, -0.080, 1.708),
     'faces Y=+0.086/-0.104, ends X=-0.893/+0.913, Z -0.080..1.708'),
    ('Sandbox Wall x2', 'Wall', 'sand_wallx2', wall8(-1.822, 1.772, 0.111, -0.078, -0.083, 1.705),
     'faces Y=+0.111/-0.078, ends X=-1.822/+1.772, Z -0.083..1.705'),
    ('Sandbox Wall, Slit', 'Wall', 'sand_wall_slit', wall8(-0.908, 0.899, 0.096, -0.092, -0.089, 1.699),
     'faces Y=+0.096/-0.092, ends X=-0.908/+0.899, Z -0.089..1.699; the slit adds none'),
    ('Sandbox Wall, Half Door', 'Wall', 'sand_wall_halfdoor', door10(-0.888, 0.909, 0.086, -0.104, -0.093, 1.700, -0.807, 0.8285),
     'door wall: faces Y=+0.086/-0.104, Z -0.093..1.700, doorway X -0.726..0.748 to Z 0.894, posts centred -0.807/+0.8285'),
    ('Sandbox Wall, Low Door', 'Wall', 'sand_wall_lowdoor', door10(-0.887, 0.910, 0.086, -0.104, -0.084, 1.709, -0.8065, 0.8295),
     'door wall: faces Y=+0.086/-0.104, Z -0.084..1.709, opening X -0.726..0.749 to Z 0.477, posts centred -0.8065/+0.8295'),
    ('Sandbox Wall, L', 'Wall', 'sand_wall_lsection',
     arm('X', 1.750, ((0.086, PY, -0.080), (-0.104, NY, 0.110)), -0.079, 1.709)
     + arm('Y', -1.759, ((-0.080, NX, 0.086), (0.110, PX, -0.104)), -0.079, 1.709),
     'corner wall, Z -0.079..1.709: X arm faces Y=+0.086 (outer, from X=-0.080) and -0.104 (inner, from X=0.110) '
     'ending at X=1.750; Y arm faces X=-0.080 (outer, from Y=0.086) and +0.110 (inner, from Y=-0.104) ending at '
     'Y=-1.759. Wall rule per arm: top and bottom edge midpoints of each face, free-end side edge at mid-height'),
    ('Sandbox Wall, T', 'Wall', 'sand_wall_tsection',
     [r for k, r in enumerate(wall8(-1.782, 1.812, 0.086, -0.104, -0.083, 1.705)) if k not in (4, 5)]
     + arm('Y', -1.759, ((-0.081, NX, -0.104), (0.111, PX, -0.104)), -0.083, 1.705),
     'T wall, Z -0.083..1.705: through wall faces Y=+0.086/-0.104 from X=-1.782 to 1.812 (plain wall rule, without '
     'the -Y face centre top and bottom, which lie where the stem joins); stem faces X=-0.081/+0.111 from Y=-0.104 '
     'to its free end Y=-1.759 (top and bottom edge midpoints, end at mid-height)'),
    ('Sandbox Large Cube', 'Box', 'sand_large_cube', box8(-0.915, 0.872, -0.935, 0.852, 0.008, 1.793),
     'X -0.915..0.872, Y -0.935..0.852, Z 0.008..1.793'),
    ('Sandbox Large Cube x2', 'Box', 'sand_large_cubex2', box8(-1.709, 1.871, -0.915, 0.860, 0.012, 1.788),
     'X -1.709..1.871, Y -0.915..0.860, Z 0.012..1.788'),
    ('Sandbox Large Half Cube', 'Box', 'sand_large_halfcube', box8(-0.444, 0.412, -0.882, 0.880, 0.022, 1.783),
     'X -0.444..0.412, Y -0.882..0.880, Z 0.022..1.783'),
    ('Sandbox Large Half Cube x2', 'Box', 'sand_large_halfcube2x', box8(-0.441, 0.438, -1.741, 1.812, 0.010, 1.788),
     'X -0.441..0.438, Y -1.741..1.812, Z 0.010..1.788'),
    ('Sandbox Block', 'Box', 'sand_block', box8(-0.498, 0.493, -0.495, 0.500, 0.0, 1.0), 'X -0.498..0.493, Y -0.495..0.500, Z 0..1'),
    ('Sandbox Block, Flat', 'Box', 'sand_block_flat', box8(-0.5, 0.5, -0.493, 0.5, 0.0, 0.493),
     'X +-0.5, Y -0.493..0.5, Z 0..0.493'),
    ('Sandbox Block, Wittle', 'Box', 'sand_block_wittle', box8(-0.227, 0.211, -0.546, 0.465, -0.060, 0.711),
     'irregular small block: main faces X -0.227..0.211, Y -0.546..0.465, Z -0.060..0.711'),
    ('Sandbox Block, Large', 'Polygon floor', 'sand_block_large', [
        ([-0.990, 0.0, 0.490], NX), ([-0.990, 0.0, 0.0], NX), ([0.0, 0.990, 0.490], PY), ([0.0, 0.990, 0.0], PY),
        ([0.990, 0.4965, 0.490], PX), ([0.990, 0.4965, 0.0], PX), ([-0.4965, -0.990, 0.490], NY), ([-0.4965, -0.990, 0.0], NY),
        ([0.495, -0.495, 0.490], [D2, -D2, 0.]), ([0.495, -0.495, 0.0], [D2, -D2, 0.])],
     '5-sided slab Z 0..0.490: sides X=-0.990, Y=+0.990, X=+0.990 (Y 0..0.990), Y=-0.990 (X -0.990..0) and the cut '
     'corner from (0,-0.993) to (0.993,0); top and bottom midpoint of each side (3.3)'),
    ('Sandbox Large Cube Pillar', 'Box', 'sand_large_cube_pillar', box8(-0.887, 0.891, -0.890, 0.886, 0.029, 1.807),
     'slab X -0.887..0.891, Y -0.890..0.886, top 1.807, on a pillar X -0.398..0.402 standing at Z 0.029: box rule over '
     'the whole piece, the bottom magnets on the slab planes at the pillar base (virtual, 0.49 from the pillar) so '
     'pillars stack foot on top and stand side by side without the slabs overlapping (checked by simulated joins)'),
    ('Sandbox Column, Short', 'Box', 'sand_column_short', column(-0.308, 0.285, -0.413, 0.414, 0.0, 1.842, False),
     'post X -0.308..0.285, Y -0.413..0.414, Z 0..1.842'),
    ('Sandbox Column, Short Red', 'Box', 'sand_column_short_red', column(-0.307, 0.286, -0.413, 0.414, 0.0, 1.842, False),
     'post X -0.307..0.286, Y -0.413..0.414, Z 0..1.842'),
    ('Sandbox Stone Column, Short', 'Box', 'stone_column_short', column(-0.294, 0.280, -0.407, 0.410, 0.012, 1.829, False),
     'post X -0.294..0.280, Y -0.407..0.410, Z 0.012..1.829'),
    ('Sandbox Column, Damaged', 'Box', 'sand_column_damaged', box8(-0.299, 0.280, -0.381, 0.403, 0.012, 0.012)[1::2],
     'post X -0.299..0.280, Y -0.381..0.403 from Z 0.012; broken top (no construction face): bottom edges only'),
    ('Sandbox Column, Tall', 'Box', 'sand_column_tt', column(-0.305, 0.288, -0.413, 0.414, 0.0, 3.592, True),
     'tall post X -0.305..0.288, Y -0.413..0.414, Z 0..3.592: 8 edges and the top centre (3.1)'),
    ('Sandbox Stone Column, Tall', 'Box', 'stone_column_tall', column(-0.317, 0.281, -0.418, 0.411, 0.007, 3.575, True),
     'tall post X -0.317..0.281, Y -0.418..0.411, Z 0.007..3.575: 8 edges and the top centre (3.1)'),
    ('Sandbox Ramp', 'Ramp / wedge', 'sand_ramp', wedge3((0.0, -0.994, NY), (0.0, 0.987, PY), 0.007, 0.489),
     'wedge X +-0.99 rising from Y=-0.994 at Z 0 to the face Y=+0.987, top 0.489'),
    ('Sandbox Small Cube Ramp', 'Ramp / wedge', 'sand_small_cuberamp', wedge3((0.829, -0.012, PX), (-0.898, -0.012, NX), 0.023, 1.763),
     'wedge Y -0.890..0.866 rising from X=+0.829 to the face X=-0.898, Z 0.023..1.763'),
    ('Sandbox Long Cube Ramp', 'Ramp / wedge', 'sand_long_cuberamp', wedge3((1.923, 0.0115, PX), (-1.676, 0.0115, NX), -0.022, 1.776),
     'wedge Y -0.434..0.457 rising from X=+1.923 to the face X=-1.676, Z -0.022..1.776'),
    ('Sandbox Lil Ramp 1x1', 'Ramp / wedge', 'sand_1x1_lilramp',
     wedge3((0.0155, 0.418, PY), (0.0155, -0.478, NY), 0.0, 0.189) + [([0.913, -0.03, 0.0], PX), ([-0.882, -0.03, 0.0], NX)],
     'curb X -0.882..0.913: vertical face Y=-0.478 (top 0.189) sloping down to Y=+0.418; plus the two end bottoms so '
     'curbs continue in line'),
    ('Sandbox Lil Ramp 2x2', 'Ramp / wedge', 'sand_2x2_lilramp',
     wedge3((0.077, 0.422, PY), (0.077, -0.479, NY), 0.0, 0.189) + [([1.871, -0.0285, 0.0], PX), ([-1.717, -0.0285, 0.0], NX)],
     'curb X -1.717..1.871: vertical face Y=-0.479 (top 0.189) sloping down to Y=+0.422; plus the two end bottoms'),
    ('Sandbox Cylinder End', 'Ramp / wedge', 'sand_cylinder_end', wedge3((-0.006, 0.340, PY), (-0.006, -0.225, NY), 0.003, 0.226),
     'lip X -0.676..0.664: vertical face Y=-0.225 (top 0.226) sloping down to Y=+0.340'),
    ('Sandbox Pyramid Bridge', 'Ramp / wedge', 'sand_pyr_bridge', wedge3((0.0, 0.465, PY), (0.0, -0.461, NY), 0.010, 0.346),
     'small wedge X +-0.309 rising from Y=+0.465 to the face Y=-0.461, Z 0.010..0.346'),
    ('Sandbox Pyramid Corner Extender', 'Ramp / wedge', 'sand_pyr_corner_extender',
     wedge3((-0.0095, -0.671, NY), (-0.0095, 0.691, PY), 0.0, 0.575),
     'wedge X -0.339..0.320 rising from Y=-0.671 to the face Y=+0.691, Z 0..0.575'),
    ('Sandbox Block Ramp', 'Ramp / wedge', 'sand_block_ramp', [
        ([-0.977, -0.006, 0.012], NX), ([-0.0, 0.978, 0.012], PY),
        ([0.986, 0.4895, 0.012], PX), ([-0.478, -0.980, 0.012], NY),
        ([0.495, -0.495, 0.012], [D2, -D2, 0.]), ([0.495, -0.495, 0.497], [D2, -D2, 0.])],
     'corner ramp (bank rule, 3.4): bottom midpoint of each footprint side, X=-0.977, Y=+0.978, X=+0.986 (Y 0..0.978), '
     'Y=-0.980 (X -0.977..0.021) and the cut corner; the two high sides are triangles, so only the cut corner (full '
     'height, top 0.497) also gets its top'),
    ('Sandbox Slant Cube', 'Box', 'sand_slant_cube',
     box8(-0.869, 0.892, -0.877, 0.808, -0.011, -0.011)[0::2] + [
         ([0.0115, 0.808, -1.770], PY), ([0.892, 0.45, -1.770], PX), ([-0.869, 0.45, -1.770], NX)],
     'overhang block hanging below its top Z=-0.011 (X -0.869..0.892, Y -0.877..0.808), its -Y side sloping in to a '
     'bottom strip Y 0.092..0.808 at Z=-1.770: top edge midpoints of all four sides, bottom midpoints of the three '
     'vertical sides'),
    ('Sandbox Slant Cube Corner', 'Box', 'sand_slant_cube_corner', [
        ([-0.462, -0.347, -0.014], NX), ([0.415, 0.522, -0.014], PY), ([0.415, -1.230, -0.014], NY), ([1.298, -0.347, -0.014], PX),
        ([-0.462, 0.096, -1.780], NX), ([-0.0285, 0.522, -1.780], PY)],
     'corner overhang: top Z=-0.014 over X -0.468..1.298, Y -1.230..0.536, vertical sides X=-0.462 and Y=+0.522, '
     '-Y and +X sides sloping in to a bottom X -0.463..0.406, Y -0.344..0.536 at Z=-1.780: top midpoints of the four '
     'sides, bottom midpoints of the two vertical sides'),
    ('Sandbox Pyramid Corner', 'Ramp / wedge', 'sand_pyr_corner', [
        ([1.191, 0.1525, 0.040], PX), ([1.191, 0.1525, 0.228], PX), ([-0.259, 1.193, 0.040], PY), ([-0.259, 1.193, 0.228], PY),
        ([-0.959, 0.3575, 0.037], NX), ([-0.959, 0.3575, 0.708], NX), ([0.357, -0.959, 0.037], NY), ([0.357, -0.959, 0.708], NY)],
     'stepped corner rising to (-X,-Y), top 1.172: low lip faces X=+1.191 (Y -0.866..1.171) and Y=+1.193 '
     '(X -0.959..0.441) from Z 0.040 to 0.228; back faces X=-0.959 (Y -0.48..1.195) and Y=-0.959 (X -0.48..1.194) '
     'from 0.037 to 0.708: bottom and top midpoint of each'),
    ('Sandbox Bridge', 'Bridge / walkway', 'sand_bridge', [
        ([0.992, 0.0, 0.243], PX), ([0.992, 0.0, 0.093], PX), ([-0.992, 0.0, 0.243], NX), ([-0.992, 0.0, 0.093], NX)],
     'slab bridge X +-0.992, Y +-0.5, deck Z 0.243: each end at deck height and 0.15 below (3.5)'),
    ('Sandbox Large Wood Bridge', 'Bridge / walkway', 'sand_large_wood_bridge', [
        ([2.100, -0.014, 0.071], PX), ([2.100, -0.014, 0.006], PX), ([-2.142, -0.014, 0.071], NX), ([-2.142, -0.014, 0.006], NX)],
     'plank X -2.142..2.100, Y -0.868..0.840, Z 0.006..0.071: each end at deck top and underside (thinner than 0.15)'),
    ('Sandbox Small Wood Bridge', 'Bridge / walkway', 'sand_small_wood_bridge', [
        ([2.070, -0.026, 0.033], PX), ([2.070, -0.026, -0.032], PX), ([-2.172, -0.026, 0.033], NX), ([-2.172, -0.026, -0.032], NX)],
     'plank X -2.172..2.070, Y -0.435..0.383, Z -0.032..0.033: each end at deck top and underside'),
    ('Sandbox Arch Top', 'Bridge / walkway', 'sand_archtop', [
        ([-0.0055, 1.642, 0.711], PY), ([-0.0055, 1.642, -0.048], PY), ([-0.0055, -1.418, 0.711], NY), ([-0.0055, -1.418, -0.048], NY)],
     'beam X -0.252..0.241 from Y=-1.418 to +1.642, top 0.711, end blocks down to -0.048: top and bottom of each end'),
    ('Sandbox Scaffold', 'Structure', 'sand_scaffold', box8(-1.128, 1.083, -0.671, 0.703, 0.0, 2.098),
     'table: deck X -1.128..1.083, Y -0.671..0.703 at 1.796 on four corner legs from Z=0 whose posts rise to 2.098: '
     'midpoints of the deck sides at the post-top height and virtual feet on the same planes at Z=0 (3.9, as Bunker '
     'Stair #9), so a stacked scaffold stands on the posts below and scaffolds join side by side (checked by '
     'simulated joins)'),
    ('Sandbox Gatehouse', 'Strut / prop', 'sand_gatehouse', [
        ([-0.686, 0.0, 0.010], NX), ([0.697, 0.0, 0.010], PX), ([-0.183, 0.488, 0.010], PY), ([-0.183, -0.487, 0.010], NY),
        ([0.514, 0.0, 3.125], TOP)],
     'tall post: base X -0.686..0.320, Y -0.487..0.488 at Z 0.010 (one foot per side; the +X foot on the piece\'s full '
     'width X=0.697 because the slanted top overhangs the base), top face X 0.334..0.694 at 3.125 (top joint, 3.9)'),
    ('Sandbox Mast House', 'Strut / prop', 'sand_mast_house', [
        ([0.963, 0.0, -0.049], PX), ([-1.044, 0.0, -0.049], NX), ([-0.0405, 0.249, -0.049], PY), ([-0.0405, -0.251, -0.049], NY),
        ([-0.7355, 0.0035, 1.928], TOP)],
     'slanted mast on a base plate X -1.044..0.963, Y -0.251..0.249 at Z=-0.049 (one foot per side) with a flat top '
     'X -0.982..-0.489 at 1.928 (top joint, 3.9)'),
    ('Sandbox Tunnel', 'Structure', 'sand_cylinder',
     mouth((-0.0035, 0.817), (0., 1.), -1.600, -0.031) + mouth((-0.0035, -0.778), (0., -1.), -1.600, -0.031),
     'square tunnel hanging from Z=-0.031: mouths Y=+0.817/-0.778 (outer rims), passage between X=-0.672/+0.665, '
     'floor -1.600: each mouth at floor and roof, centred (3.8, U9)'),
    ('Sandbox Tunnel, L', 'Structure', 'sand_cylinder_lturn',
     mouth((2.215, 0.2585), (1., 0.), 0.250, 1.795) + mouth((-0.2535, -2.235), (0., -1.), 0.250, 1.795),
     'L tunnel: +X arm passage Y -0.41..0.927 ending at X=2.215, -Y arm passage X -0.922..0.415 ending at Y=-2.235, '
     'floor 0.250, top 1.795'),
    ('Sandbox Tunnel, Three Way', 'Structure', 'sand_cylinder_threeway',
     mouth((-0.043, 1.601), (0., 1.), 0.231, 1.825) + mouth((-1.653, -0.828), (-0.683, -0.7305), 0.231, 1.825)
     + mouth((1.582, -0.824), (0.6866, -0.727), 0.231, 1.825),
     'six-sided tunnel room, floor 0.231, top 1.825; mouths are the three short floor edges (top, lower left, lower '
     'right), each magnet on the mouth outer plane (0.05-0.06 beyond the floor edge), facing along the mouth normal'),
]
AUTHORED += [(n, k, ('sandbox', o), r, b) for n, k, o, r, b in SANDBOX_AUTHORED]
AUTHORED_OBJECTS = {}
for _n, _k, _o, _r, _b in AUTHORED:
    AUTHORED_OBJECTS[_o[1] if isinstance(_o, tuple) else _o] = _n
AX = {'X': 0, 'Y': 1, 'Z': 2}
NUM = r'(-?\d+(?:\.\d+)?)'

# Hand-authored rows keyed by (piece name, magnet number): (x, y, z), each with
# the reason. Empty unless the parser cannot read a row.
OVERRIDES = {}


def axis_vector(sign_axis):
    v = [0.0, 0.0, 0.0]
    v[AX[sign_axis[1]]] = 1.0 if sign_axis[0] == '+' else -1.0
    return v


def frame(text):
    m = re.match(r'faces ([+-][XYZ]), up ([+-][XYZ])$', text)
    if m:
        return axis_vector(m.group(1)), axis_vector(m.group(2))
    m = re.match(r'faces horizontal at ' + NUM + r' deg from \+X toward \+Y, up \+Z$', text)
    if m:
        a = math.radians(float(m.group(1)))
        return [math.cos(a), math.sin(a), 0.0], [0.0, 0.0, 1.0]
    m = re.match(r'faces \(' + NUM + ', ' + NUM + ', ' + NUM + r'\), up \(' + NUM + ', ' + NUM + ', ' +
                 NUM + r'\)$', text)
    if m:
        return [float(m.group(i)) for i in (1, 2, 3)], [float(m.group(i)) for i in (4, 5, 6)]
    raise ValueError('frame: ' + text)


def features(text):
    out = {}
    for m in re.finditer(r'\b([XYZ])=' + NUM + r' (?:plane|bbox extreme)', text):
        out.setdefault(m.group(1), float(m.group(2)))
    return out


def place(loc, feat, bounds):
    lo = {a: bounds[a][0] for a in 'XYZ'}
    hi = {a: bounds[a][1] for a in 'XYZ'}
    centre = {a: (lo[a] + hi[a]) / 2 for a in 'XYZ'}
    loc = re.sub(r'\*\*.*?\*\*', '', loc)
    loc = re.sub(r'\(on the construction planes[^)]*\)', '', loc).strip()
    p = {}

    def extreme(sign, a):
        if a in feat:
            return feat[a]
        return hi[a] if sign == '+' else lo[a]

    face = None
    m = re.search(r'the ([+-])([XY])-facing plane at \2=' + NUM, loc)
    if m:
        face = m.group(2)
        p[face] = float(m.group(3))
    if face is None:
        m = re.search(r'(?:^|of |; )([XY])=' + NUM + r', facing ([+-])\1, off any measured', loc)
        if m:
            face = m.group(1)
            p[face] = float(m.group(2))
    if face is None:
        m = re.search(r'the ([+-])([XY]) face', loc)
        if m:
            face = m.group(2)
            p[face] = extreme(m.group(1), face)
    if face is None:
        m = re.search(r'the ([XY]) centre plane', loc)
        if m:
            face = m.group(1)
            p[face] = centre[face]
    for m in re.finditer(r'\b([XY])=' + NUM + r' \(-?\d+% across', loc):
        p.setdefault(m.group(1), float(m.group(2)))
    for m in re.finditer(r'on the measured ([XY])=' + NUM + ' plane', loc):
        p.setdefault(m.group(1), float(m.group(2)))
    for m in re.finditer(r'at the ([+-])([XY]) extreme', loc):
        p.setdefault(m.group(2), extreme(m.group(1), m.group(2)))
    m = re.search(r'(top|bottom) corner at the ([+-])([XY]) end', loc)
    if m:
        p.setdefault(m.group(3), extreme(m.group(2), m.group(3)))
    if 'centred in X' in loc:
        p.setdefault('X', centre['X'])
    if 'centred in Y' in loc:
        p.setdefault('Y', centre['Y'])
    for a in 'XY':
        if a not in p and ('centred across it' in loc or loc.startswith('middle of')):
            p[a] = centre[a]
    zfeat = feat.get('Z')
    if re.search(r'top face', loc):
        p['Z'] = zfeat if zfeat is not None else hi['Z']
    elif re.search(r'bottom face', loc):
        p['Z'] = zfeat if zfeat is not None else lo['Z']
    else:
        m = re.search(r'at (?:the level of the horizontal surface )?' + NUM + ' above the base', loc)
        if m:
            p['Z'] = lo['Z'] + float(m.group(1))
        elif re.search(r'\btop edge\b|at top\b|top corner', loc):
            p['Z'] = zfeat if zfeat is not None else hi['Z']
        elif re.search(r'\bbottom edge\b|at bottom\b|bottom corner', loc):
            p['Z'] = zfeat if zfeat is not None else lo['Z']
        elif 'mid-height' in loc:
            p['Z'] = zfeat if zfeat is not None else centre['Z']
    missing = [a for a in 'XYZ' if a not in p]
    if missing:
        raise ValueError('cannot place %s: %s' % (missing, loc))
    return [p['X'], p['Y'], p['Z']]


def fl(v):
    if abs(v) < 1e-9:
        v = 0.0
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    if s in ('-0', ''):
        s = '0'
    return s + ('.f' if '.' not in s else 'f')


def vec(v):
    return '{' + ', '.join(fl(x) for x in v) + '}'


def tokens(name):
    words = re.findall(r'[a-z0-9]+', name.lower())
    return frozenset(w for w in words if w not in ('ff', 'forge'))


def main():
    palettes = json.load(open(PALETTES))
    text = open(SPEC, encoding='utf8').read()
    body = text.split('## 7. Exact per-piece magnet sets', 1)[1]
    body = body.split('## User decision, 2026-11-26', 1)[0]
    pieces = re.split(r'\n#### ', body)[1:]
    out_pieces, problems, total, unbound, spec_bounds = [], [], 0, [], {}
    for chunk in pieces:
        head = chunk.split('\n', 1)[0]
        m = re.match(r'(.*) \((.*), (\d+) magnets?\)$', head)
        name, kind, count = m.group(1), m.group(2), int(m.group(3))
        em = re.search(r'^Entries: (.*?)\. Our bounds X ' + NUM + r'\.\.' + NUM + ', Y ' + NUM + r'\.\.' + NUM +
                       ', Z ' + NUM + r'\.\.' + NUM, chunk, re.M)
        spec_bounds[name] = [float(em.group(k)) for k in range(2, 8)]
        bounds = {'X': (float(em.group(2)), float(em.group(3))), 'Y': (float(em.group(4)), float(em.group(5))),
                  'Z': (float(em.group(6)), float(em.group(7)))}
        rows = []
        for line in chunk.splitlines():
            if not re.match(r'^\| \d+ \|', line):
                continue
            cols = [c.strip() for c in line.strip().strip('|').split('|')]
            n = int(cols[0])
            f, u = frame(cols[2])
            try:
                pos = OVERRIDES.get((name, n)) or place(cols[1], features(cols[3]), bounds)
            except ValueError as e:
                problems.append('%s #%d: %s' % (name, n, e))
                pos = None
            rows.append((n, pos, f, u))
        if len(rows) != count:
            problems.append('%s: %d rows, header says %d' % (name, len(rows), count))
        total += len(rows)
        out_pieces.append((name, kind, rows))
    for name, kind, obj, rows, basis in AUTHORED:
        where = 'stock Sandbox' if isinstance(obj, tuple) else 'Void'
        out_pieces.append((name, kind + '; derived from ' + where + ' geometry: ' + basis,
                           [(k + 1, pos, f, UP if abs(f[2]) < 0.5 else PX)
                            for k, (pos, f) in enumerate(rows)]))
        total += len(rows)
    for pname, kind, bounds, basis, rows in DERIVED:
        out_pieces.append((pname, kind + '; ' + basis, [(k + 1, p, f, u) for k, (p, f, u) in enumerate(rows)]))
        total += len(rows)
    for name, kind, rows in out_pieces:
        for n, pos, f, u in rows:
            if abs(f[0] * u[0] + f[1] * u[1] + f[2] * u[2]) > 0.001:
                problems.append('%s #%d: forward and up are not perpendicular' % (name, n))
    if problems:
        print('\n'.join(problems))
        sys.exit(1)
    lines = ['// Generated by halo3mp/tools/forge/generate_magnet_tables.py from',
             '// tools/h4-forge/spec/06-magnet-placement-rules.md section 7. Do not edit by hand:',
             '// change the generator (or its OVERRIDES) and regenerate.',
             "// Positions are in each piece's own frame (Z up); order is the spec order.",
             '// Bound by Forge palette name; the names come from the installed maps (tools/forge/palettes.json).',
             '#include "forge_core.h"', '', 'namespace forge {', 'namespace {']
    tables = []
    all_names = {n for pal in palettes.values() for n in pal['pieces']}
    taken = {}
    derived_bounds = {row[0]: row[2] for row in DERIVED}

    def owner(pname, name):
        explicit = VOID_NAMES.get(pname) or BASE_NAMES.get(pname) or AUTHORED_OBJECTS.get(pname)
        return explicit == name if explicit else tokens(pname) == tokens(name)

    for i, (name, kind, rows) in enumerate(out_pieces):
        lines.append('// %s (%s, %d magnets)' % (name, kind, len(rows)))
        lines.append('constexpr MagnetDef kPiece%d[] = {' % i)
        for n, pos, f, u in rows:
            lines.append('    {%s, %s, %s},  // %d' % (vec(pos), vec(f), vec(u), n))
        lines.append('};')
        bound = [name] if name in derived_bounds else sorted(pname for pname in all_names if owner(pname, name))
        for pname in bound:
            if pname in taken:
                problems.append('%s: bound to both %s and %s' % (pname, taken[pname], name))
            taken[pname] = name
            sizes = [derived_bounds[pname]] if pname in derived_bounds else []
            sizes += [pal['pieces'][pname]['bounds'] for pal in palettes.values() if pname in pal['pieces']]
            if None in sizes or max(abs(x - y) for size in sizes for x, y in zip(size, sizes[0])) > 0.011:
                problems.append('%s: no single model size (%s)' % (pname, sizes))
                continue
            for mp, pal in palettes.items():
                got = pal['pieces'].get(pname, {}).get('bounds')
                if name not in spec_bounds or pname not in pal['pieces']:
                    continue
                if got is None or max(abs(x - y) for x, y in zip(got, spec_bounds[name])) > 0.011:
                    problems.append('%s on map %s: bounds %s, spec %s has %s' % (pname, mp, got, name, spec_bounds[name]))
            tables.append('    {"%s", "%s", kPiece%d, %d, {%s}},' % (
                pname, name.replace('"', ''), i, len(rows), ', '.join(fl(x) for x in sizes[0])))
        if palettes and not bound:
            unbound.append(name)
    if problems:
        print('\n'.join(problems))
        sys.exit(1)
    lines += ['}  // namespace', '', 'constexpr MagnetTable kTables[] = {'] + tables + ['};', '',
              'const MagnetTable* FindMagnets(std::string_view piece) {',
              '  for (const auto& t : kTables)',
              '    if (piece == t.piece) return &t;',
              '  return nullptr;', '}', '',
              '}  // namespace forge', '']
    open(OUT, 'w', encoding='utf8', newline='\n').write('\n'.join(lines))
    print('pieces %d, bound entries %d, magnets %d' % (len(out_pieces), len(tables), total))
    if unbound:
        print('not in the installed maps (%d): %s' % (len(unbound), ', '.join(unbound)))


main()
