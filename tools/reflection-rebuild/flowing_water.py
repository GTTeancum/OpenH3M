"""Flowing water for Reflection (user 2026-11-28: Reach's running water is missing).

The Reach water surfaces (shader_water water_fountain_zen, water_koi_ponds_zen) draw as black patches in Halo 3, so the
map uses the stock Halo 3 puddle surface (Rat's Nest levels\\dlc\\armory\\shaders\\water_puddle) in their place. That puddle
drifts its small ripples very slowly in no clear direction, which reads as still water. These are copies of the stock
puddle (same template, textures and values) whose ripple size, direction and speed are Reach's own, read from the source
shaders' animated parameters (ho2h3 animprobe): a time ramp from 0 to +-1 texture repeat over the period, written in the
same function layout the stock puddle uses for its own scrolling.
  water_fountain_zen: bump x2 (X -1 per 20 s, Y +1 per 10 s), detail x4 (X -1 per 10 s, Y -1 per 10 s)
  water_koi_ponds_zen: bump x0.6 (X +1, Y +1 per 60 s), detail x0.4 (X -1, Y -1 per 60 s)
Written over the kit's grey placeholders of the same names (levels\\test\\reflection\\shaders\\water_fountain_zen,
water_koi_ponds_zen), which the kit structure already uses, so they reach the Halo 3 cache and the basis port (basis.sh),
as reach_glass_shaders.py does for the glass.
Usage: flowing_water.py"""
import shutil, struct, subprocess, sys
from pathlib import Path
B = chr(92)
KIT = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\tags')
MS = r'C:\Programming\GitHub\OpenH3M\tools\reflection-rebuild\ms.py'
STOCK = KIT / 'levels/dlc/armory/shaders/water_puddle.shader'
TAIL = '000000000000000000000000000000000C00000000CDCDCD000000000000803F00CDCDCD000000000000803F00CDCDCD000000000000803FCDCDCDCDCDCDCDCDCDCDCDCD'


def f(v): return struct.pack('<f', v).hex().upper()
def const(v): return '01240000' + f(v) + f(v) + '00' * 20
def move(end): return '0224000000000000' + f(end) + TAIL


SPEC = {'water_fountain_zen': {'bump_map': (2, (20, -1), (10, 1)), 'bump_detail_map': (4, (10, -1), (10, -1))},
        'water_koi_ponds_zen': {'bump_map': (0.6, (60, 1), (60, 1)), 'bump_detail_map': (0.4, (60, -1), (60, -1))}}
for tag, params in SPEC.items():
    shutil.copy2(STOCK, KIT / 'levels/test/reflection/shaders' / (tag + '.shader'))
    rel = B.join(['levels', 'test', 'reflection', 'shaders', tag + '.shader'])
    for p, (scale, (px, ex), (py, ey)) in params.items():
        out = ''
        for i, kind, period, data in ((0, 2, 0, const(scale)), (1, 5, px, move(ex)), (2, 6, py, move(ey))):
            out = subprocess.run([sys.executable, MS, 'anim', rel, p, str(i), str(kind), str(period), data], capture_output=True, text=True).stdout
        print(tag, p); print('\n'.join(l for l in out.splitlines() if l.startswith('ANIM')))
