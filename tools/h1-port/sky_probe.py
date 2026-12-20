r"""Direction-free object light for the bundle's sky (run after h1_sky.py, before the kit build).

Objects take their light from the sky render model's default lightprobe (tools\map-review\H3-LEVEL-BUILDING.md, Q12), and
`tool render` writes a generic placeholder there that lights everything from one horizontal side (coefficients 0.895,
-1.085, 0, -1.085: light from +x +y). In Prisoner that cast the player's shadow sideways onto the walls (user 2026-12-19,
mark 3: "It should also have no shadows"). Halo 1's lighting has no direction (README, --h2-lightmap-flat), so the probe is
an even fill from every side: no light direction, so no directional object shadow. One sky serves all three maps.
FILL is the irradiance an object gets on every side, about the placeholder's average (0.886 x 0.895 = 0.79 ambient, plus
its one lit side); tune by eye in game.
Usage: sky_probe.py"""
import os, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\h1port\tagedit')
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\warlock-conversion\snapshot\tools')
import te
from set_default_lightprobe import probe as make_probe
B = chr(92)
TAG = B.join(['levels', 'test', 'h1bundle', 'sky', 'sky.render_model'])
FILL = (1.0, 1.0, 1.0)
ops = []
for c, channel in zip('rgb', make_probe(FILL, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))):
    for i, v in enumerate(channel):
        ops.append({'op': 'set', 'tag': TAG, 'field': 'Array:default lightprobe %s[%d]/coefficient' % (c, i), 'value': repr(v)})
te.edit(ops)
print('default lightprobe set direction-free, fill', FILL)
