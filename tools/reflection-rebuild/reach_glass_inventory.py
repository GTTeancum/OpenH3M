"""Export Reflection's six Reach glass materials (HREK levels\\solo\\m52\\shaders\\glass\\*.shader_glass) to XML with the
Reach kit's own tool and list their options, bitmaps and plain values. Read-only.
Usage: reach_glass_inventory.py"""
import re, subprocess
from pathlib import Path
KIT = Path(r'C:\Programming\GitHub\OpenH3M\.local\asset-kit-hrek')
OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\reflection-hrek\glass')
NAMES = ['glass_zen_cheap', 'glass_zen_high_opacity', 'glass_breakable_zen', 'glass_zen_cheap_breakable',
         'glass_zen_cheap_curved_reflection', 'glass_zen_cheap_reflection_ceiling']
OUT.mkdir(parents=True, exist_ok=True)
for n in NAMES:
    x = OUT / (n + '.xml')
    if not x.exists() or x.stat().st_size == 0:
        subprocess.run([str(KIT / 'tool.exe'), 'export-tag-to-xml', str(KIT / 'tags/levels/solo/m52/shaders/glass' / (n + '.shader_glass')), str(x)],
                       cwd=str(KIT), capture_output=True, timeout=300, creationflags=0x08000000)
    s = x.read_text(encoding='utf-8', errors='replace')
    print('==', n, 'options', re.findall(r'<field name="short" value="([^"]*)"', s)[:14])
    for m in re.finditer(r'name="parameter name" value="([^"]*)" type="string id"/>\s*<field name="parameter type" value="([^"]*)"[^>]*/>\s*'
                         r'<field name="bitmap" value="([^"]*)"[^>]*/>\s*<field name="real" value="([^"]*)"', s):
        print('   ', m.groups())
