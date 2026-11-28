"""Reflection lift (authorized Reach gravity-lift exception, REACH-CONVERSION-PROCESS.md): an invisible Halo 3 crate whose
physics are Reach's ivorytower_lift copied value for value (HREK tags, tool export-tag-to-xml):
- two phantom boxes from Reach's two polyhedra (node space; JMS units = world units x 100):
  phantom_up  x -0.451981..0.435495, y -0.504057..0.483144, z -0.2836..3.58032
  phantom_out x -0.533183..0.516695, y -0.594054..0.573144, z 3.24191..4.50911
- markers from Reach's render model: up (0, 0, 0.25) quaternion 0.5,-0.5,0.5,0.5;
  out (0.000850563, 0, 3.84325) quaternion 0.700708,-0.0949151,0.0949151,0.700708 (JMS quaternions are stored as the
  tag stores them; checked against Elongation's belt_push marker).
- phantom types: written by set_lift_phantoms() after `tool physics`, Reach values (see PHANTOMS).
Render: one tiny triangle with an invisible material (as Elongation's belt_push); the visible effect is stock Halo 3
(The Pit's airlift effect scenery), placed at Reach's effect-scenery positions by reach_lifts_to_h3.py.
Usage: make_lift.py jms | tags"""
import os, sys
B = chr(92)
NAME = 'reflection_lift'
DATA = r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\data\levels\test\reflection\objects' + B + NAME
TAG = B.join(['levels', 'test', 'reflection', 'objects', NAME, NAME])
BOXES = {'phantom_up': ((-0.451981, 0.435495), (-0.504057, 0.483144), (-0.2836, 3.58032)),
         'phantom_out': ((-0.533183, 0.516695), (-0.594054, 0.573144), (3.24191, 4.50911))}
MARKERS = [('up', (0.5, -0.5, 0.5, 0.5), (0.0, 0.0, 0.25)),
           ('out', (0.700708, -0.0949151, 0.0949151, 0.700708), (0.000850563, 0.0, 3.84325))]
# Reach ivorytower_lift.physics_model phantom types (flags limited to those Halo 3 has)
PHANTOMS = [dict(material='phantom_up', marker='up', flags='ignores vehicles|ignores garbage|ignores scenery|ignores machines|ignores controls|ignores sound scenery',
                 axis_acc=6, axis_max=4, dir_acc=9, dir_max=6),
            dict(material='phantom_out', marker='out', flags='ignores vehicles|ignores garbage|ignores scenery|ignores machines|ignores controls|ignores sound scenery|latching disabled',
                 axis_acc=14, axis_max=9, dir_acc=4, dir_max=2)]
HEAD = ';### VERSION ###\n8210\n\n;### NODES ###\n1\n\n;NODE 0\nframe root\n-1\n0.0000000000\t0.0000000000\t0.0000000000\t1.0000000000\n0.0000000000\t0.0000000000\t0.0000000000\n\n'
TAIL_EMPTY = ''.join(';### %s ###\n0\n\n' % s for s in ('CAPSULES', 'CONVEX SHAPES', 'RAGDOLLS', 'HINGES', 'CAR_WHEEL', 'POINT_TO_POINT', 'PRISMATIC', 'BOUNDING SPHERE'))


def f(v): return '%.10f' % v


def render():
    s = HEAD + ';### MATERIALS ###\n1\n\n;MATERIAL 0\nlift_invisible\n(1) \n\n;### MARKERS ###\n%d\n\n' % len(MARKERS)
    for i, (n, q, t) in enumerate(MARKERS):
        s += ';MARKER %d\n%s\n0\n%s\n%s\n\n-1.0000000000\n' % (i, n, '\t'.join(map(f, q)), '\t'.join(f(v * 100) for v in t))
    s += ';### INSTANCE XREF PATHS ###\n0\n\n;### INSTANCE MARKERS ###\n0\n\n;### VERTICES ###\n3\n'
    for p in ((0, 0, 0), (10, 0, 0), (0, 10, 0)):
        s += '%s\n0.0\t0.0\t1.0\n1\n0\n1.0\n0\n' % '\t'.join('%.1f' % v for v in p)
    s += '\n;### TRIANGLES ###\n1\n0\n0\t1\t2\n\n;### SPHERES ###\n0\n\n;### BOXES ###\n0\n\n' + TAIL_EMPTY
    return s


def physics():
    s = HEAD + ';### MATERIALS ###\n%d\n\n' % len(BOXES)
    for i, n in enumerate(BOXES): s += ';MATERIAL %d\n%s\n(1) \n\n' % (i, n)
    s += ';### MARKERS ###\n0\n\n;### INSTANCE XREF PATHS ###\n0\n\n;### INSTANCE MARKERS ###\n0\n\n;### VERTICES ###\n0\n\n;### TRIANGLES ###\n0\n\n;### SPHERES ###\n0\n\n'
    s += ';### BOXES ###\n%d\n\n' % len(BOXES)
    for i, (n, (x, y, z)) in enumerate(BOXES.items()):
        c = [(a + b) / 2 * 100 for a, b in (x, y, z)]; d = [(b - a) * 100 for a, b in (x, y, z)]
        s += ';BOX %d\n%s_zone\n0\n%d\n0.0000000000\t0.0000000000\t0.0000000000\t1.0000000000\n%s\n%s\n%s\n%s\n\n' % (
            i, n, i, '\t'.join(map(f, c)), f(d[0]), f(d[1]), f(d[2]))
    return s + TAIL_EMPTY


def write_jms():
    for sub, text in (('render', render()), ('physics', physics())):
        os.makedirs(os.path.join(DATA, sub), exist_ok=True)
        open(os.path.join(DATA, sub, NAME + '.jms'), 'w', newline='\r\n').write(text)
    print('wrote', DATA)


def write_tags():
    sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit'); import te
    P = TAG + '.physics_model'
    ops = [{'op': 'clear', 'tag': P, 'block': 'Block:phantom types'},
           {'op': 'add', 'tag': P, 'block': 'Block:phantom types', 'count': len(PHANTOMS)}]
    for i, ph in enumerate(PHANTOMS):
        b = 'Block:phantom types[%d]/' % i
        ops += [{'op': 'set', 'tag': P, 'field': b + 'flags', 'value': ph['flags']},
                {'op': 'set', 'tag': P, 'field': b + 'marker name', 'value': ph['marker']},
                {'op': 'set', 'tag': P, 'field': b + 'axis acc', 'value': str(ph['axis_acc'])},
                {'op': 'set', 'tag': P, 'field': b + 'axis max vel', 'value': str(ph['axis_max'])},
                {'op': 'set', 'tag': P, 'field': b + 'direction acc', 'value': str(ph['dir_acc'])},
                {'op': 'set', 'tag': P, 'field': b + 'direction max vel', 'value': str(ph['dir_max'])},
                # materials are in JMS order (phantom_up, phantom_out): bind each to its phantom type
                {'op': 'set', 'tag': P, 'field': 'Block:materials[%d]/phantom type' % i, 'value': str(i)}]
    out = te.edit(ops)
    print(out[-200:])


if sys.argv[1] == 'jms': write_jms()
else: write_tags()
