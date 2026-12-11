#!/usr/bin/env bash
# Sky Bridge triangle experiment (user 2026-12-08: "Cut triangles in half. Export into H3 360 and test in Spartan with
# FPS unlocked"). One variant: import an .ass into the kit's Sky Bridge scenario, draft-bake, kit build, convert to
# original Xbox 360 Halo 3, package, measure at the three pain spots with the installed Spartan.exe (frame cap released
# after load, hidden desktop). The package stays in this run's folder; nothing is installed into the game.
# Usage: build_and_measure.sh <label> <source .ass>
set -u
LABEL=$1; SRC_ASS=$2
REPO=/c/Programming/GitHub/OpenH3M; PY=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe
KIT=$REPO/.local/h3ek-source; T=$REPO/tools/warlock-conversion/snapshot/tools; SR=$REPO/tools/map-review/speed-review
O=$REPO/.local/sky-bridge-kit; R=$REPO/.local/skybridge/$LABEL
SCN='levels\multi\s3d_sky_bridgenew\s3d_sky_bridgenew'
mkdir -p "$R"; cd "$REPO" || exit 1
say() { echo "[$(date +%H:%M:%S)] $*"; }

if [ -z "${SKIP_IMPORT:-}" ]; then
say "import $SRC_ASS"
cp "$SRC_ASS" "$KIT/data/levels/multi/s3d_sky_bridgenew/structure/s3d_sky_bridgenew.ass" || exit 1
$PY -B - "$R/structure.log" <<'EOF' || { say "structure import failed"; tail -5 "$R/structure.log"; exit 1; }
import os, subprocess, sys
K = r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source'
env = dict(os.environ); env['TEMP'] = env['TMP'] = K + r'\temp'
p = subprocess.run([K + r'\tool.exe', 'structure', r'levels\multi\s3d_sky_bridgenew\structure\s3d_sky_bridgenew.ass'], cwd=K, env=env,
                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000, timeout=5400)
text = p.stdout.decode('latin-1'); open(sys.argv[1], 'w', encoding='utf-8').write(text)
sys.exit(1 if ('FATAL' in text or 'pipeline failed' in text or p.returncode) else 0)
EOF
say "structure ok"
fi

# Fastest lighting (user 2026-12-08: "No bake. Just flat lighting"): the 360 converter needs lightmap data
# (bsp_source.py: Lbsp binding), so the kit's quickest farm quality ("debug") stands in for flat lighting.
$PY -B "$SR/bake.py" "$SCN" s3d_sky_bridgenew ${BAKE:-debug} --workers 14 --log "$R/bake.log" > /dev/null || { say "bake failed"; tail -5 "$R/bake.log"; exit 1; }
say "bake ${BAKE:-debug} ok"

bash "$SR/kit_to_360.sh" sky-bridge "exp-$LABEL" > "$R/kit_to_360.out" 2>&1 || { say "kit build/convert failed"; tail -5 "$R/kit_to_360.out"; exit 1; }
say "converted"

# package (as package_and_measure.sh, but into this run's folder)
rm -rf "$R/payload" "$R/pkg"; mkdir -p "$R/pkg"
$PY -B $T/build_dlc_payload.py --converted "$O" --stock .local/xenia-canary/game-local/maps --output "$R/payload" \
  --report "$R/payload.json" --map sky_bridge --source-map "$O/zanzibar-exp-$LABEL.map" > "$R/payload.log" 2>&1 || { say "payload failed"; exit 1; }
cp work/speed-review/sky-bridge-360/*.blf "$R/payload/"
$PY -B $T/build_dlc_live.py --payload "$R/payload" --output "$R/pkg/p.pending" --report "$R/package.json" > /dev/null 2>&1 || { say "package failed"; exit 1; }
PKG=$(ls "$R/pkg" | head -1); rm -rf "$R/payload"; say "packaged $PKG"

while tasklist | grep -qi -E "spartan|halo3mp"; do sleep 10; done
rm -rf "$R/pain"
$PY -B "$SR/run_pc_port.py" --build /c/X360/OpenH3M --exe /c/X360/OpenH3M/Spartan.exe --game /c/X360/OpenH3M/game \
  --package "$R/pkg/$PKG" --map sky_bridge --run "$R/pain" --seconds 245 --benchmark-points .local/pc-port/sky-bridge-points.txt \
  --captures 118000,144000,170000 "--extra-args=--halo3mp_benchmark_uncapped=true --d3d12_log_frame_workload=true" > "$R/pain.out" 2>&1
rm -rf "$R/pain/bin" "$R/pain/cache" "$R/pain/0000000000000000"
cat "$R"/pain/runtime*.log | grep -aE "map-benchmark\] (placed|RESULT)|\[workload\]" | sort | awk '
/placed/ {n++; d=0; i=0; c=0; next}
/workload/ && n {match($0,/draws_per_frame=[0-9]+/); a=substr($0,RSTART+16,RLENGTH-16); match($0,/indices_per_frame=[0-9]+/); b=substr($0,RSTART+18,RLENGTH-18); d+=a; i+=b; c++}
/RESULT/ {match($0,/fps=[0-9.]+/); printf "spot %d: %s draws/frame %.0f triangles/frame %.0f\n", n, substr($0,RSTART,RLENGTH), d/c, i/c/3}' | tee "$R/result.txt"
say done
