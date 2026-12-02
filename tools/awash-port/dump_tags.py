"""Dump H3EK tags (TagEdit/ManagedBlam) to .local\\awash\\xml\\<name>.txt. Usage: dump_tags.py <tag path> ..."""
import sys
from pathlib import PureWindowsPath
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
O = r'C:\Programming\GitHub\OpenH3M\.local\awash\xml'
te.edit([{'op': 'dump', 'tag': t, 'out': O + '\\' + PureWindowsPath(t).name + '.txt'} for t in sys.argv[1:]])
print('dumped', len(sys.argv) - 1)
