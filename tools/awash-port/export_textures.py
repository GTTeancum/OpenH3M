"""Export H2A bitmaps to TGA with the H2A kit's own tool (export-bitmap-tga) into .local\\h2a\\tex.
Usage: export_textures.py <bitmap tag path without extension> ..."""
import subprocess, sys
from pathlib import Path
KIT = Path(r'C:\Programming\GitHub\OpenH3M\.local\h2a\kit'); OUT = r'C:\Programming\GitHub\OpenH3M\.local\h2a\tex' + '\\'
for t in sys.argv[1:]:
    subprocess.run([str(KIT / 'tool.exe'), 'export-bitmap-tga', t, OUT], cwd=KIT, capture_output=True, timeout=600)
    name = t.split('\\')[-1]
    print(name, 'ok' if list(Path(OUT).glob(name + '_00_00.tga')) else 'MISSING')
