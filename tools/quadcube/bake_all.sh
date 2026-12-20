#!/usr/bin/env bash
# draft light bake of each cube section in turn; cube A (which holds the scenario-placed spawn markers) last, because each bake rewrites the scenario-wide object lighting samples
cd /c/Programming/GitHub/OpenH3M
n=0; for k in d c b a; do n=$((n+1));
  /c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe -B tools/map-review/speed-review/bake.py 'levels\test\quadcube\quadcube' quadcube_$k draft --workers 4 --blob 76$n --log 'C:\Programming\GitHub\OpenH3M\.local\quadcube\bake_'$k'.log' || { echo bake $k failed; exit 1; }
done
echo all baked
