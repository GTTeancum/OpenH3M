#!/usr/bin/env bash
# test.sh <package> <run name> <downs> [points file]   (as tools/quadcube/test.sh)
# Spartan.exe in place, private user-data folder holding the three Halo 1 layouts; Forge; dense captures.
# downs: 0 = the base map, 1..3 = the layouts in the Forge lobby's order.
# points file: up to 3 lines 'x y z yaw' (benchmark camera); NOHUD=1 hides HUD and gun (preview shots, spawn-N.png in the run)
cd /c/Programming/GitHub/OpenH3M
Q=.local/h1port; R=$Q/runs/$2; downs=$3
[ -n "${PARALLEL:-}" ] || while tasklist | grep -qiE "halo3mp.exe|Spartan.exe"; do sleep 20; done
mkdir -p $Q/runs
inp=""; [ -n "${EXTRA_INPUT:-}" ] && inp="${inp:+$inp,}$EXTRA_INPUT"   # e.g. walking steps after the benchmark point
caps=$(seq -s, 71000 3000 182000)
U=$Q/ud${PARALLEL:+-$2}; rm -rf $U; mkdir -p $U/B13EBABEBABEBABE/4D5307E6/00000001; cp -r ${LAYOUTS:-$Q/layouts}/saves/* $U/B13EBABEBABEBABE/4D5307E6/00000001/
extra=(--layout-downs $downs); [ -n "${4:-}" ] && extra+=(--benchmark-points $4 --benchmark-seconds ${BENCH_SECONDS:-6})
[ -n "$inp" ] && extra+=(--extra-input "$inp")
[ -n "${NOHUD:-}" ] && extra+=(--extra-args=--nohud=true)
[ -n "${TRACK_BOX:-}" ] && extra+=(--extra-args=--halo3mp_benchmark_track_box=$TRACK_BOX)
python -B tools/map-review/speed-review/run_pc_port.py --exe C:/X360/OpenH3M/Spartan.exe --build C:/X360/OpenH3M --game C:/X360/OpenH3M/game \
  --package $1 --map h1bundle --run $R --user-data-root $U --forge --seconds ${SECONDS_RUN:-185} --captures $caps "${extra[@]}" > $R.out 2>&1
B=C:/X360/ISOs/H3M/.local/OpenH3M-source/.local/map-benchmarks/speed-review
[ -n "${PARALLEL:-}" ] || for k in 1 2 3; do [ -f $B/spawn-$k.png ] && mv $B/spawn-$k.png $R/; done; rm -f $B/$(basename $R).txt
tail -2 $R.out
[ -n "${PARALLEL:-}" ] && rm -rf "$Q/ud-$2"; true   # PARALLEL=1: own save folder, does not wait for other game copies
