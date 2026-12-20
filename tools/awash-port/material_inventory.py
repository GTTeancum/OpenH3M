"""Inventory of the H2A materials the converted natural pieces use: each material tag exported to XML with the H2A kit's
tool, then its material shader and bitmap parameters (with 'scale uniform' tiling) written to
.local\\awash\\materials.json. Materials are found by file name anywhere under the kit's objects\\levels\\forge.
Usage: material_inventory.py <name> ... (H2A material file names, without extension)"""
import json, os, re, subprocess, sys
from pathlib import Path
KIT = Path(os.environ.get('AWASH_KIT', r'C:\Programming\GitHub\OpenH3M\.local\h2a\kit'))   # AWASH_KIT: see export_object.py
X = Path(r'C:\Programming\GitHub\OpenH3M\.local\h2a\xml')
OUT = Path(os.environ.get('AWASH_WORK', r'C:\Programming\GitHub\OpenH3M\.local\awash')) / 'materials.json'   # AWASH_WORK: export_object.py
index = {}
for p in (KIT / 'tags').rglob('*.material'): index.setdefault(p.stem, p)
inv = json.loads(OUT.read_text()) if OUT.exists() else {}
for name in sys.argv[1:]:
    if name in inv: continue
    tag = index.get(name)
    if not tag: inv[name] = {'missing': True}; print(name, 'MISSING'); continue
    x = X / ('mat_' + name + '.xml')
    if not x.exists():
        subprocess.run([str(KIT / 'tool.exe'), 'export-tag-to-xml', str(tag), str(x)], cwd=KIT, capture_output=True, timeout=300)
    s = x.read_text(encoding='utf-8', errors='replace')
    shader = re.search(r'name="material shader" value="([^"]*)"', s).group(1).split(',')[0]
    params = {}
    for m in re.finditer(r'name="parameter name" value="([^"]+)"(.*?)(?=name="parameter name"|\Z)', s, re.S):
        bmp = re.search(r'name="bitmap" value="([^"]*),bitm"', m.group(2))
        if not bmp: continue
        sc = re.search(r'name="real" value="([^"]*)"', m.group(2))
        params[m.group(1)] = {'bitmap': bmp.group(1), 'scale': float(sc.group(1)) if sc else 1.0}
    inv[name] = {'tag': str(tag.relative_to(KIT / 'tags')), 'shader': shader.split('\\')[-1], 'maps': params}
    print(name, inv[name]['shader'], list(params))
OUT.write_text(json.dumps(inv, indent=1))
