#!/usr/bin/env bash
# test.sh <package> <run name> <downs> [points file]
# Spartan.exe in place, private user-data folder holding the four cube layouts; Forge; dense captures
cd /c/Programming/GitHub/OpenH3M
Q=.local/quadcube; R=$Q/runs/$2; downs=$3   # run folders, private user-data folder, layouts under .local/quadcube
while tasklist | grep -qiE "halo3mp.exe|Spartan.exe"; do sleep 20; done
mkdir -p $Q/runs
inp=""; for ((k=0;k<downs;k++)); do inp="$inp,$((70500+k*400)):DOWN+180"; done
inp="${inp#,}"
caps=$(seq -s, 71000 3000 182000)
U=$Q/ud; rm -rf $U; mkdir -p $U/B13EBABEBABEBABE/4D5307E6/00000001; cp -r $Q/layouts/saves/* $U/B13EBABEBABEBABE/4D5307E6/00000001/
extra=(); [ -n "$4" ] && extra=(--benchmark-points $4 --benchmark-seconds 6)
[ -n "$inp" ] && extra+=(--extra-input "$inp")
python -B tools/map-review/speed-review/run_pc_port.py --exe C:/X360/OpenH3M/Spartan.exe --build C:/X360/OpenH3M --game C:/X360/OpenH3M/game \
  --package $1 --map quadcube --run $R --user-data-root $U --forge --seconds 185 --captures $caps "${extra[@]}" > $R.out 2>&1
tail -2 $R.out
