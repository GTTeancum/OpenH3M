r"""Impact's look = Void's (user 2026-12-04: "Build it as Impact. Don't go taking shortcuts", after "Why build it as a totally
different looking map"). Void's lighting settings are read from its converted map (.local\ho2h3out\void.map) with ho2h3
`fielddump` and written into Impact's own H3EK tags with the official ManagedBlam (TagEdit):

  camera exposure  levels\test\impact\impact.camera_fx_settings: Void's own camera_fx_settings (levels\eldewrito\canvas\void),
                   value for value. Kit and game fields match one to one except the auto-exposure screen brightness, which
                   the game stores as its base-2 logarithm (kit 0.035 -> game -4.8365, checked on Valhalla's own tag).
                   The tag is started from Valhalla's (riverworld) for its kit-only parts (SSAO, colour grading, light
                   shafts, which the 360 game does not have; Void has none either).
  haze             levels\test\impact\impact.sky_atm_parameters: Void's 45_aftship sky_atm_parameters, value for value (kit
                   and game units are the same; the tool computes the beta terms, checked on Heretic's own tag). Its weather
                   effect (Reach's m45 space debris) is not in the Halo 3 kit and is ported separately.
  object lighting  Valhalla's chocolate_mountain_new and performance throttles, the same stock tags Void uses.
  sky lights       Void's sky render model's 104 sky lights and default lightprobe -> Impact's sky render model (sky_lights.py).
Usage: void_lighting.py   (run after build_sky.py; scenario.py points the scenario at these tags)"""
import os, re, subprocess, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92); wp = lambda *p: B.join(p)
R = r'C:\Programming\GitHub\OpenH3M'
OUT = R + r'\.local\impact\void-lighting'
VOID = R + r'\.local\ho2h3out\void.map'
HO = R + r'\.local\asset-tools\temp\ho2h3\ho2h3.dll'
CFX = wp('levels', 'test', 'impact', 'impact.camera_fx_settings')
ATM = wp('levels', 'test', 'impact', 'impact.sky_atm_parameters')
os.makedirs(OUT, exist_ok=True)


def dump(group, tag, name):
    p = os.path.join(OUT, name)
    if not os.path.exists(p):
        r = subprocess.run(['dotnet', HO, 'fielddump', VOID, group, tag, '300'], capture_output=True, text=True)
        open(p, 'w', encoding='utf-8').write(r.stdout)
    d = {}
    for line in open(p, encoding='utf-8'):
        m = re.match(r'(/\S+) = (.*)', line.rstrip('\n'))
        if m: d[m.group(1)] = m.group(2)
    return d


def vec(s):  # "{ Red: 1, Green: 1, Blue: 1 }" / "{ I: .., J: .., K: .. }" -> "1,1,1"
    return ','.join(re.findall(r':\s*(-?[\d.E+-]+)', s))


c = dump('cfxs', wp('levels', 'eldewrito', 'canvas', 'void'), 'cfxs.txt')
a = dump('skya', wp('levels', 'multi', '45_aftship', '45_aftship'), 'skya.txt')
lo, hi = re.findall(r'-?[\d.]+', c['/Exposure/ExposureRange'])
flags = lambda s: '|'.join(x for x, k in (('use default (ignore these values)', 'UseDefault'), ('auto-adjust target', 'AutoAdjustTarget'), ('fixed', 'Fixed1')) if k in s)
assert 'MaximumChangeIsRelative' not in str(c.values()), 'flag not mapped'
S = 'Struct:%s[0]/'
cfx = {S % 'exposure' + 'flags': flags(c['/Exposure/Flags']),
       S % 'exposure' + 'exposure': c['/Exposure/Strength'],
       # not Void's .05 / .01: the camera crept up to its fixed exposure over the first seconds of a game
       # (user 2026-12-22: "the weird brightening at the start"); this takes it there at once
       S % 'exposure' + 'maximum change': '20',
       S % 'exposure' + 'blend speed (0-1)': '1',
       S % 'exposure' + 'minimum': lo, S % 'exposure' + 'maximum': hi,
       S % 'exposure' + 'auto-exposure screen brightness': repr(2 ** float(c['/Exposure/AutoBrightness'])),
       S % 'exposure' + 'auto-exposure delay': c['/Exposure/AutoBrightnessDelay'],
       S % 'auto_exposure_sensitivity' + 'flags': flags(c['/AutoExposureSensitivity/Flags']),
       S % 'auto_exposure_sensitivity' + 'sensitivity (0-1)': c['/AutoExposureSensitivity/Value'],
       S % 'auto_exposure_anti_bloom' + 'flags': flags(c['/AutoExposureAntiBloom/Flags']),
       S % 'auto_exposure_anti_bloom' + 'anti-bloom (0-1)': c['/AutoExposureAntiBloom/Value']}
for kit, game, val in (('bloom_point', 'BloomPoint', 'bloom point'), ('bloom_inherent', 'InherentBloom', 'inherent bloom'),
                       ('bloom_intensity', 'BloomIntensity', 'bloom intensity'), ('bling_intensity', 'BlingIntensity', 'bling intensity'),
                       ('bling_size', 'BlingSize', 'bling length'), ('bling_angle', 'BlingAngle', 'bling angle'),
                       ('self_illum_preferred', 'SelfIllumPreferred', 'preferred exposure'), ('self_illum_scale', 'SelfIllumScale', 'exposure change')):
    cfx[S % kit + 'flags'] = flags(c['/%s/Flags' % game])
    cfx[S % kit + val] = c['/%s/Strength' % game]
    cfx[S % kit + 'maximum change'] = c['/%s/MaximumChange' % game]
    cfx[S % kit + 'blend speed (0-1)'] = c['/%s/BlendSpeed' % game]
for kit, game, val in (('bloom_large_color', 'HighlightBloomTint', 'large color'), ('bloom_medium_color', 'InherentBloomTint', 'medium color'),
                       ('bloom_small_color', 'LightingBloomTint', 'small color')):
    cfx[S % kit + 'flags'] = flags(c['/%s/Flags' % game]); cfx[S % kit + val] = vec(c['/%s/Color' % game])
cfx[S % 'bling_count' + 'flags'] = flags(c['/BlingCount/Flags']); cfx[S % 'bling_count' + 'bling spikes'] = c['/BlingCount/BlingSpikes']

P = '/AtmosphereSettings[0]/'; K = 'Block:atmosphere settings[0]/'
atm = {'Fog Bitmap': '', 'Texture repeat rate': a['/TextureRepeatRate'], 'Distance between sheets': a['/DistanceBetweenSheets'],
       'Depth fade factor': a['/DepthFadeFactor'], 'Cluster search radius': a['/ClusterSearchRadius'],
       'Falloff start distance': a['/FalloffStartDistance'], 'Distance falloff power': a['/DistanceFalloffPower'],
       'Transparent sort distance': a['/TransparentSortDistance'],
       K + 'Flags': 'Enable Atmosphere|Override Real Sun Values', K + 'Name': '', K + 'Pitch [0 to 90]': a[P + 'SunAnglePitch'],
       K + 'Heading [0 to 360]': a[P + 'SunAngleYaw'], K + 'Color': vec(a[P + 'Color']), K + 'Intensity': a[P + 'Intensity'],
       K + 'Sea Level': a[P + 'SeaLevel'], K + 'Rayleign Height Scale': a[P + 'RayleignHeightScale'],
       K + 'Mie Height Scale': a[P + 'MieHeightScale'], K + 'Rayleigh Multiplier': a[P + 'RayleighMultiplier'],
       K + 'Mie Multiplier': a[P + 'MieMultiplier'], K + 'Sun Phase Function': a[P + 'SunPhaseFunction'],
       K + 'De-saturation': a[P + 'Desaturation'], K + 'Distance Bias': a[P + 'DistanceBias'],
       K + 'Max Fog Thickness': a[P + 'MaxFogThickness'], K + 'Sheet density': a[P + 'SheetDensity'],
       K + 'Full intensity height': a[P + 'FullIntensityHeight'], K + 'Half intensity height': a[P + 'HalfIntensityHeight'],
       K + 'Wind direction': vec(a[P + 'WindDirection'])}
assert a['/Flags'] == 'None' and a[P + 'Flags'] == 'EnableAtmosphere, OverrideRealSunValues' and a['/FogBitmap'] == 'null', 'unexpected flags'

ops = [{'op': 'copy', 'from': wp('levels', 'multi', 'riverworld', 'riverworld.camera_fx_settings'), 'to': CFX, 'overwrite': True},
       {'op': 'copy', 'from': wp('levels', 'dlc', 'midship', 'sky', 'midship.sky_atm_parameters'), 'to': ATM, 'overwrite': True}]
ops += [{'op': 'set', 'tag': CFX, 'field': f, 'value': v} for f, v in cfx.items()]
ops += [{'op': 'set', 'tag': ATM, 'field': f, 'value': v} for f, v in atm.items()]
ops += [{'op': 'dump', 'tag': CFX, 'out': OUT + B + 'impact_cfxs.txt'}, {'op': 'dump', 'tag': ATM, 'out': OUT + B + 'impact_skya.txt'}]
te.edit(ops)
print('camera exposure and haze written:', len(cfx), 'and', len(atm), 'values')
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sky_lights.py')], check=True)
