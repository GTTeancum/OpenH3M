#!/usr/bin/env bash
# Penance: the ho2h3 conversion (Halo Online package, riverworld basis, tools\reach360-port\maps\penance.cfg) with the
# structure collision taken from the H3EK build of the HREK source (kit_donor.sh -> .local\penance\kit-out\zanzibar-p1.map,
# cave-rock collision simplified per user 2026-11-28; tools\ho2h3\CollSwap.cs), then the DLC payload, previews and LIVE
# package. Usage: build.sh <package name> [preview image]  -> .local\penance\candidate\<package name>
# Same steps as Reflection's .local\reflection-swap\build.sh.
set -euo pipefail
NAME=$1; IMG=${2:-.local/penance/preview_original.png}   # the Penance picture from MCC (levelstexturepack HREACHMP_PENANCELARGE, 668x292)
cd /c/Programming/GitHub/OpenH3M
S=.local/penance; P=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe; T=tools/warlock-conversion/snapshot/tools
rm -rf $S/swap $S/payload $S/candidate $S/conv $S/pkg $S/payload.json $S/previews.json $S/package.json; mkdir -p $S/swap
export HO2H3_STOCK_DIR='C:\X360\ISOs\H3M\maps' HO2H3_DLL=${PENANCE_HO2H3_DLL:-/c/Programming/GitHub/OpenH3M/.local/penance/ho2h3-bin-fix/ho2h3.dll} HO2H3_EXCLUDE_STOCK=construct.map
[ -n "${PENANCE_NO_DONOR:-}" ] || export HO2H3_COLLISION_DONOR='levels\dlc\cex_damnation\cex_damnation|C:\Programming\GitHub\OpenH3M\.local\penance\kit-out\zanzibar-p1.map|C:\Programming\GitHub\OpenH3M\.local\penance\kit_collision_materials.txt'
bash tools/ho2h3/build_map.sh ${PENANCE_CFG:-tools/reach360-port/maps/penance.cfg} 'C:\Programming\GitHub\OpenH3M\.local\penance\swap\penance.map' > $S/swap/build.out 2>&1
tail -1 $S/swap/build.out
# Reach custom-points emitters -> Halo 3 line emitters (custom_points_to_line.py), then the map's integrity data re-sealed by a
# ReachPort set of the same shape value
python tools/penance-port/custom_points_to_line.py 'C:\Programming\GitHub\OpenH3M\.local\penance\swap\penance.map'
.local/asset-tools/src/Assembly/src/ReachPort/bin/dev/ReachPort.exe set 'C:\Programming\GitHub\OpenH3M\.local\penance\swap\penance.map' \
  'effe:levels\dlc\cex_damnation\fx\ca_damnation_mist_01|Events[0]/Particle Systems[0]/Emitters[0]/Emission Shape=9' | tail -1 || true   # (no mist effect in a build that leaves it out)
# decal constants and the wet rock's water scroll (fix_shaders.sh)
bash tools/penance-port/fix_shaders.sh 'C:\Programming\GitHub\OpenH3M\.local\penance\swap\penance.map'
# diagnostic builds only: extra post-conversion steps on swap\penance.map, then the integrity re-seal they need
[ -z "${PENANCE_POST:-}" ] || eval "$PENANCE_POST"
export TEMP='C:\Programming\GitHub\OpenH3M\.local\build-temp' TMP='C:\Programming\GitHub\OpenH3M\.local\build-temp'
$P -B $T/compact_native.py $S/swap/penance.map $S/swap/penance_compact.map --report $S/swap/compact.json > /dev/null
$P -B $T/fix_simulation_order.py $S/swap/penance_compact.map $S/swap/penance_sorted.map | tail -1
mkdir -p $S/conv; mv $S/swap/penance_sorted.map $S/conv/riverworld.map; rm $S/swap/penance_compact.map
$P -B $T/build_dlc_payload.py --converted $S/conv --stock .local/xenia-canary/game-local/maps --output $S/payload --report $S/payload.json --map penance > $S/payload.log 2>&1 || { tail -5 $S/payload.log; exit 1; }
$P -B $T/build_dlc_previews.py --workshop D:/SteamLibrary/steamapps/workshop/content/976730 --payload $S/payload --report $S/previews.json --map penance --image penance=$IMG > $S/previews.log 2>&1 || { tail -5 $S/previews.log; exit 1; }
mkdir -p $S/pkg $S/candidate
$P -B $T/build_dlc_live.py --payload $S/payload --output $S/pkg/p.pending --report $S/package.json > $S/live.log 2>&1 || { tail -5 $S/live.log; exit 1; }
f=$(ls $S/pkg); mv $S/pkg/$f $S/candidate/$NAME; rmdir $S/pkg; rm -rf $S/conv $S/payload
echo "candidate $S/candidate/$NAME content id $f"
