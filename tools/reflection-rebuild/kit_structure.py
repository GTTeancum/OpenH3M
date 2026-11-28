"""Run H3EK `tool structure` on Reflection's ASS windowless on the normal desktop (per-vertex PRT needs Direct3D, which
the private desktop lacks). Usage: kit_structure.py <bsp suffix> <log>"""
import os, subprocess, sys
K = r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source'
env = dict(os.environ); env['TEMP'] = env['TMP'] = K + r'\temp'
p = subprocess.run([K + r'\tool.exe', 'structure', 'levels\\test\\reflection\\structure\\reflection_%s.ass' % sys.argv[1]], cwd=K, env=env,
                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000, timeout=3400)
text = p.stdout.decode('latin-1'); open(sys.argv[2], 'w', encoding='utf-8').write(text)
fatal = 'FATAL' in text or 'pipeline failed' in text
print('structure', sys.argv[1], 'rc', p.returncode, 'FAILED' if fatal else 'ok')
sys.exit(1 if fatal else 0)
