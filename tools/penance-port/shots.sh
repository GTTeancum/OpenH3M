#!/usr/bin/env bash
# Screenshots of a Penance candidate on the PC port at up to three benchmark points (x y z yaw per line), with optional
# timed stick input (e.g. 166000:RSDOWN+350 to pitch down). Points are placed about 106 s, 132 s and 158 s after launch
# (20 s each); captures are given in ms after launch. Does not wait for other games (user 2026-11-29: concurrent runs are fine while nothing is measured for speed).
# usage: shots.sh <run name> <package file> <points file> <captures ms,ms,...> [extra input] [seconds]
set -u
PY=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe
B=/c/X360/ISOs/H3M/.local/OpenH3M-source/work/rexglue-sdk/out/win-amd64
cd /c/Programming/GitHub/OpenH3M
R=.local/penance/runs/$1
rm -rf $R $R.out
$PY -B tools/map-review/speed-review/run_pc_port.py --build $B --game .local/xenia-canary/game-local --package $2 --map penance --run $R --seconds ${6:-185} --benchmark-points $3 --captures $4 ${5:+--extra-input $5} ${7:+--benchmark-seconds $7} > $R.out 2>&1
rm -rf $R/bin $R/cache $R/0000000000000000
tail -1 $R.out
grep -a "map-benchmark\] placed\|violation" $R/runtime*.log | cut -c1-130
