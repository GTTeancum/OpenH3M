#!/usr/bin/env bash
# Draw / triangle / FPS reading at up to three spots on the PC port (uncapped, 20 s per spot, the game's own D3D12
# frame-workload counter), same method as tools\map-review\speed-review\pain.sh but with an explicit package path.
# usage: pain.sh <run name> <package file> <map> <points file>   (waits for any running game; one game at a time)
set -u
PY=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe
B=/c/X360/ISOs/H3M/.local/OpenH3M-source/work/rexglue-sdk/out/win-amd64
cd /c/Programming/GitHub/OpenH3M
R=.local/penance/runs/$1
# shared game slot (Reflection session, 2026-11-29): start only after the game has been closed for 60 s, so other
# sessions waiting for a free slot get a turn
while :; do while tasklist | grep -qiE "halo3mp|Spartan"; do sleep 10; done; sleep 60; tasklist | grep -qiE "halo3mp|Spartan" || break; done
rm -rf $R
$PY -B tools/map-review/speed-review/run_pc_port.py --build $B --game .local/xenia-canary/game-local --package $2 --map $3 --run $R --seconds 245 --benchmark-points $4 --captures 118000,144000,170000 "--extra-args=--halo3mp_benchmark_uncapped=true --d3d12_log_frame_workload=true" > $R.out 2>&1
rm -rf $R/bin $R/cache $R/0000000000000000
cat $R/runtime*.log | grep -aE "map-benchmark\] (placed|RESULT)|\[workload\]" | sort | awk '
/placed/ {n++; d=0; i=0; c=0; next}
/workload/ && n {match($0,/draws_per_frame=[0-9]+/); a=substr($0,RSTART+16,RLENGTH-16); match($0,/indices_per_frame=[0-9]+/); b=substr($0,RSTART+18,RLENGTH-18); d+=a; i+=b; c++}
/RESULT/ {match($0,/fps=[0-9.]+/); printf "%s spot %d: %s draws/frame %.0f triangles/frame %.0f\n", name, n, substr($0,RSTART,RLENGTH), d/(c?c:1), i/(c?c:1)/3}' name=$1
