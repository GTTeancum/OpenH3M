"""TEST BUILDS ONLY: give each Reach material the structure import could not find a stock grey Halo 3 shader under its
own name (levels\\test\\reflection\\shaders\\<name>.shader), so geometry is visible for collision tests.
Real Reach material translations replace these; overwrite these when they exist.
Usage: placeholder_shaders.py <structure import log>"""
import re, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\swordbase\tagedit')   # Sword Base's TagEdit copy (write guard)
import te

SOURCE = 'levels\\shared\\shaders\\simple\\grey150.shader'
DEST = 'levels\\test\\swordbase\\shaders\\'
names = sorted(set(re.findall(r"unable to find shader '([^']+)'", open(sys.argv[1], encoding='latin-1').read())))
print(len(names), 'materials')
print(te.edit([{'op': 'copy', 'from': SOURCE, 'to': DEST + n + '.shader'} for n in names])[-300:])
