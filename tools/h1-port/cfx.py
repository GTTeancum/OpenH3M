"""Bundle camera exposure: Last Resort's camera_fx_settings with auto exposure off, at one fixed exposure
(levels\\test\\h1bundle\\h1bundle.camera_fx_settings; scenario.py points the scenario at it).
User 2026-12-19: on all three maps a wall looked darker for a second and lightened as you looked at it. Last Resort's
settings auto-adjust exposure between 0 and 3 stops, slowly, and Halo 1's dim rooms next to bright light panels kept
it moving; Halo 1 itself has no auto exposure.
EXPOSURE: stops, chosen against screenshots of the auto-exposure build after it had settled (README).
Usage: cfx.py [exposure]"""
import sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\h1port\tagedit')
import te
EXPOSURE = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
SRC = r'levels\multi\zanzibar\sky\zanzibar.camera_fx_settings'
DST = r'levels\test\h1bundle\h1bundle.camera_fx_settings'
print(te.edit([{'op': 'copy', 'from': SRC, 'to': DST, 'overwrite': True},
               {'op': 'set', 'tag': DST, 'field': 'Struct:exposure[0]/flags', 'value': 'fixed'},
               {'op': 'set', 'tag': DST, 'field': 'Struct:exposure[0]/exposure', 'value': repr(EXPOSURE)}])[-40:], 'exposure', EXPOSURE)
