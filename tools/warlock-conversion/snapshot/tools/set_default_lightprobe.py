"""Set the default lightprobe (object fill light) of a finished 360 Halo 3 map's sky render model.

Written 2026-12-11 for Impacted (user: "Impacted needs a brighter lighting sweep. Compare against Relay in Halo 4
screenshots ... matching brightness/color tone is important. Find a good mix of light and shadow color. I don't think we
should have that harsh of contrast"). Objects out over open space (no lightmapped floor under them) take their light
from the sky render model's default lightprobe: 16 spherical-harmonic coefficients per colour, red then green then blue,
at render_model +0xF4 (checked on stock Valhalla: levels\\multi\\riverworld\\sky\\sky holds its tag's values there).

The probe is built from an ambient fill colour and one directional light, so light and shadow colour and the contrast
between them are set directly, in irradiance units of the surface they light:
  facing the light   = fill + light
  side on            = fill + light / 3
  facing away        = fill - light / 3          (a 3rd-order probe cannot hold a pure point light without this dip)
Only the first two bands are written (the rest zero). Coefficient order is [L00, -y, z, -x, ...] with the usual real-SH
constants (0.2821, 0.4886), checked against the sun direction and band-1 coefficients of four stock skies.

The render model is found by its current values (--expect: the kit tag's 48 coefficients, as written by sky_lights.py),
so nothing else is touched; nothing but these 192 bytes and the header digests change, and the file keeps its size.
Usage: set_default_lightprobe.py <map> <output map> --xex <default.xex> --expect <tagedit dump of the sky render model>
       --fill r,g,b --light r,g,b --direction x,y,z [--report <json>]
"""
import argparse
import json
import math
import re
import struct
from pathlib import Path

from build_scenario_checkpoint import resource_salt
from map_builder import MapBuilder

PROBE = 0xF4          # render_model: default lightprobe r[16], g[16], b[16] (reals)


def triple(text):
    v = [float(x) for x in text.split(',')]
    if len(v) != 3 or not all(math.isfinite(x) for x in v):
        raise ValueError('Expected three numbers: ' + text)
    return v


def probe(fill, light, direction):
    n = math.sqrt(sum(x * x for x in direction))
    x, y, z = (d / n for d in direction)
    out = []
    for f, s in zip(fill, light):
        k = s / 0.75                                   # facing irradiance of the truncated delta light = 0.75 k
        l00 = f / 0.886 + 0.2821 * k                   # cosine-convolved band 0 = 0.886 * L00
        l1 = 0.4886 * k
        out.append([l00, -l1 * y, l1 * z, -l1 * x] + [0.0] * 12)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('map', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--xex', type=Path, required=True)
    p.add_argument('--expect', type=Path, required=True)
    p.add_argument('--fill', type=triple, required=True)
    p.add_argument('--light', type=triple, required=True)
    p.add_argument('--direction', type=triple, required=True)
    p.add_argument('--report', type=Path)
    a = p.parse_args()
    if any(v < 0 or v > 50 for v in a.fill + a.light):
        raise ValueError('Fill or light out of range')
    dump = a.expect.read_text(encoding='utf-8', errors='replace')
    old = [float(re.search(r'default lightprobe %s\[%d\]/coefficient\t\w+\t(\S+)' % (c, i), dump).group(1))
           for c in 'rgb' for i in range(16)]
    new = [v for channel in probe(a.fill, a.light, a.direction) for v in channel]
    salt = resource_salt(a.xex)
    b = MapBuilder(str(a.map), 0)
    c = b.cache
    try:
        found = []
        for index, t in c.tags.items():
            if t['group'] != 'mode':
                continue
            at = c.base + (t['offset'] + PROBE - c.start)
            values = struct.unpack('>48f', b.read(at, 192))
            if all(abs(u - v) <= 1e-5 * max(1.0, abs(v)) for u, v in zip(values, old)):
                found.append((index, at))
        if len(found) != 1:
            raise ValueError('Expected one render model holding the expected probe, found %d' % len(found))
        index, at = found[0]
        for i, v in enumerate(new):
            b.put(at + 4 * i, 'f', v)
        payload = b.finish(salt)
    finally:
        b.close()
    if len(payload) != a.map.stat().st_size:
        raise ValueError('Map size changed')
    a.output.write_bytes(payload)
    shade = lambda cos: [round(f + s * (1 / 3 + 2 / 3 * cos) if cos > -0.5 else f - s / 3, 4) for f, s in zip(a.fill, a.light)]
    report = dict(map=str(a.map), output=str(a.output), tag_index=index, fill=a.fill, light=a.light, direction=a.direction,
                  probe_before=old, probe_after=new, facing=shade(1), side=shade(0), away=shade(-1))
    if a.report:
        a.report.write_text(json.dumps(report, indent=1))
    print('render model', index, 'probe set; facing', report['facing'], 'side', report['side'], 'away', report['away'])


if __name__ == '__main__':
    main()
