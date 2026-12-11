#!/bin/bash
# Measure uncapped FPS at the Sky Bridge benchmark spots for each given package, back to back.
# Usage: fps_pair.sh <label>=<LIVE package> [...]   -> .local/drawcount/fps/<label>/result.txt
cd /c/Programming/GitHub/OpenH3M
PY=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe; SR=tools/map-review/speed-review
for pair in "$@"; do
  L=${pair%%=*}; PKG=${pair#*=}; R=.local/drawcount/fps/$L; rm -rf "$R"; mkdir -p "$R"
  while tasklist | grep -qi -E "spartan|halo3mp"; do sleep 10; done
  $PY -B "$SR/run_pc_port.py" --build /c/X360/OpenH3M --exe /c/X360/OpenH3M/Spartan.exe --game /c/X360/OpenH3M/game \
    --package "$PKG" --map sky_bridge --run "$R/pain" --seconds 245 --benchmark-points .local/pc-port/sky-bridge-points.txt \
    --captures 118000,144000,170000 "--extra-args=--halo3mp_benchmark_uncapped=true --d3d12_log_frame_workload=true" > "$R/pain.out" 2>&1
  rm -rf "$R/pain/bin" "$R/pain/cache" "$R/pain/0000000000000000"
  cat "$R"/pain/runtime*.log | grep -aE "map-benchmark\] (placed|RESULT)|\[workload\]" | sort | awk '
  /placed/ {n++; d=0; i=0; c=0; next}
  /workload/ && n {match($0,/draws_per_frame=[0-9]+/); a=substr($0,RSTART+16,RLENGTH-16); match($0,/indices_per_frame=[0-9]+/); b=substr($0,RSTART+18,RLENGTH-18); d+=a; i+=b; c++}
  /RESULT/ {match($0,/fps=[0-9.]+/); printf "spot %d: %s draws/frame %.0f triangles/frame %.0f\n", n, substr($0,RSTART,RLENGTH), d/c, i/c/3}' > "$R/result.txt"
  rm -f "$R"/pain/runtime*.log
  echo "== $L"; cat "$R/result.txt"
done
