#!/usr/bin/env bash
# Awash (H2A Forge map) prototype: H3EK kit build -> 360 conversion (Last Resort slot; Forge palette authored in the scenario, forge_palette.py) -> DLC payload,
# previews, LIVE package. Usage: build.sh <package name> [preview image]
# Output: the candidate package in .local/awash-kit/<package name> (not staged; AGENTS.md: stage only after its checks pass)
set -u
NAME=$1; IMG=${2:-C:/Programming/GitHub/OpenH3M/.local/awash/preview.png}   # preview: --nohud capture from the grid (2026-12-02, .local/awash/thumb)
R=/c/Programming/GitHub/OpenH3M; P=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe
T=tools/warlock-conversion/snapshot/tools; O=.local/awash-kit
MW='D:/SteamLibrary/steamapps/common/Halo The Master Chief Collection/halo3'   # read only
cd $R
# the two maps share the building pieces' textures: Impacted's build swaps its own gray in (tools/impact-port/build.sh)
until mkdir .local/awash/pieces.lock 2>/dev/null; do sleep 3; done; trap 'rmdir .local/awash/pieces.lock' EXIT
(cd .local/h3ek-source && TEMP='C:\Programming\GitHub\OpenH3M\.local\h3ek-source\temp' TMP='C:\Programming\GitHub\OpenH3M\.local\h3ek-source\temp' ./tool.exe build-cache-file 'levels\test\awash\awash' pc > ../awash/kit-build.log 2>&1) || { echo kit failed; tail -5 .local/awash/kit-build.log; exit 1; }
rmdir .local/awash/pieces.lock; trap - EXIT
rm -rf $O/work; mkdir -p $O/work
export TEMP='C:\Programming\GitHub\OpenH3M\.local\build-temp' TMP='C:\Programming\GitHub\OpenH3M\.local\build-temp'
$P -B $T/build_scenario_checkpoint.py --project C:/Programming/GitHub/OpenH3M --disc-maps C:/X360/ISOs/H3M/maps --slot zanzibar --stock-materials \
  --mcc-shared "$MW/maps/shared.map" --source C:/Programming/GitHub/OpenH3M/.local/h3ek-source/maps/awash.map \
  --basis C:/X360/ISOs/H3M/maps/zanzibar.map --xex C:/Programming/GitHub/OpenH3M/.local/xenia-canary/game-local/default.xex \
  --sound-bank "$MW/fmod/pc/sfx.fsb" --decoder C:/X360/ISOs/H3M/.local/tools/vgmstream-r2117/vgmstream-cli.exe \
  --output $O/work/zanzibar-awash.map --report $O/work/build.json > $O/work/build.log 2>&1 || { echo convert failed; grep -E "Error|error" $O/work/build.log | tail -3; exit 1; }
rm -f .local/h3ek-source/maps/awash.map
$P -B $T/build_dlc_payload.py --converted $O/work --stock .local/xenia-canary/game-local/maps --output $O/work/payload --report $O/work/payload.json --map awash --source-map $O/work/zanzibar-awash.map > $O/work/payload.log 2>&1 || { echo payload failed; tail -3 $O/work/payload.log; exit 1; }
$P -B $T/build_dlc_previews.py --workshop D:/SteamLibrary/steamapps/workshop/content/976730 --payload $O/work/payload --report $O/work/previews.json --map awash --image awash=$IMG > $O/work/previews.log 2>&1 || { echo previews failed; tail -3 $O/work/previews.log; exit 1; }
mkdir -p $O/work/pkg; $P -B $T/build_dlc_live.py --payload $O/work/payload --output $O/work/pkg/p.pending --report $O/work/package.json > $O/work/live.log 2>&1 || { echo live failed; tail -3 $O/work/live.log; exit 1; }
f=$(ls $O/work/pkg | head -1); mv "$O/work/pkg/$f" "$O/$NAME"; rm -rf $O/work/pkg $O/work/payload
ls -la "$O/$NAME"; echo "built $NAME content id $f"
