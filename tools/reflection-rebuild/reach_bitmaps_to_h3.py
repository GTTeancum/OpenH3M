"""Export Reach (HREK) bitmap tags with the Reach kit's own tool (export-bitmap-tga) and write them as TIFF sources into a
Halo 3 kit data folder for the Halo 3 tool's `bitmaps` import (first frame only), as h2_bitmaps_to_h3.py does for Halo 2.
Usage: reach_bitmaps_to_h3.py <H3 data folder> <HREK bitmap tag path (no extension)>..."""
import subprocess, sys
from pathlib import Path
from PIL import Image
KIT = Path(r'C:\Programming\GitHub\OpenH3M\.local\asset-kit-hrek')
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
tmp = Path(r'C:\Programming\GitHub\OpenH3M\.local\reflection-swap\glass\tga'); tmp.mkdir(parents=True, exist_ok=True)
for rel in sys.argv[2:]:
    name = rel.replace('/', '\\').split('\\')[-1]
    prefix = tmp / name
    subprocess.run([str(KIT / 'tool.exe'), 'export-bitmap-tga', rel, str(prefix)], cwd=str(KIT), capture_output=True, timeout=300,
                   creationflags=0x08000000)
    tgas = sorted(tmp.glob(name + '*.tga'))
    if not tgas: print('FAILED', rel); continue
    im = Image.open(tgas[0]); im.save(out / (name + '.tif')); print(name, im.size, im.mode, '<-', tgas[0].name)
