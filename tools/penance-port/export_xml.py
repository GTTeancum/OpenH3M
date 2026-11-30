"""Export one tag to XML with a kit's own tool (export-tag-to-xml), on a private desktop.
Usage: export_xml.py <kit root> <tag path relative to tags, with extension> <xml out>"""
import sys
from pathlib import Path
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\asset-library')
from hidden_run import run

kit, tag, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
code, text = run([str(kit / 'tool.exe'), 'export-tag-to-xml', str(kit / 'tags' / tag), str(out)], str(kit),
                 out.with_suffix('.log'), timeout=1800)
print('exit', code, 'xml', out.exists() and out.stat().st_size)
