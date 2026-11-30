"""Run MaterialSwap (ManagedBlam, H3 kit) hidden, with its arguments after the kit folder.
Usage: ms.py <MaterialSwap command> [args...]"""
import os, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\asset-library')
import hidden_run
K = r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source'
D = r'C:\Programming\GitHub\OpenH3M\.local\material-swap'
e = os.environ.copy(); e['TEMP'] = e['TMP'] = K + r'\temp'
rc, out = hidden_run.run([D + r'\MaterialSwap.exe', K] + sys.argv[1:], K, D + r'\logs\ms.log', timeout=900, env=e)
print(out[-3000:])
sys.exit(rc)
