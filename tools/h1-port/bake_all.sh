#!/usr/bin/env bash
# Draft Halo 3 light bake of each section in turn (it supplies only the lightmap layout and light directions; the
# brightness and colour are Halo 1's own, carried in by the converter). The base box, which holds the scenario-placed
# spawn markers, goes last: each bake rewrites the scenario-wide object lighting samples (quadcube finding 2026-12-18).
cd /c/Programming/GitHub/OpenH3M
n=0; for k in ${*:-boardingaction prisoner chiron chiron34 base}; do n=$((n+1));
  /c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe -B tools/map-review/speed-review/bake.py 'levels\test\h1bundle\h1bundle' $k draft --workers 4 --blob 81$n --log 'C:\Programming\GitHub\OpenH3M\.local\h1port\work\bake_'$k'.log' || { echo bake $k failed; exit 1; }
done
echo all baked
