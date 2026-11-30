#!/usr/bin/env bash
# Penance collision donor: H3EK cache build of levels\test\penance\penance (official tool, from the HREK source authoring)
# -> original 360 Halo 3 cache, the same conversion as the Reflection rebuild (.local\reflection-rebuild\rebuild.sh).
# Only its structure collision is used: ho2h3's CollSwap takes it into the ho2h3 Penance (HO2H3_COLLISION_DONOR).
# Output: .local\penance\kit-out\zanzibar-p1.map. Usage: kit_donor.sh
set -u
R=/c/Programming/GitHub/OpenH3M; P=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe
T=tools/warlock-conversion/snapshot/tools; O=.local/penance/kit-out
MW='D:/SteamLibrary/steamapps/common/Halo The Master Chief Collection/halo3'   # read only
cd $R
(cd .local/h3ek-source && TEMP='C:\Programming\GitHub\OpenH3M\.local\h3ek-source\temp' TMP='C:\Programming\GitHub\OpenH3M\.local\h3ek-source\temp' ./tool.exe build-cache-file 'levels\test\penance\penance' pc > ../penance/kit-build.log 2>&1) || { echo kit failed; tail -5 .local/penance/kit-build.log; exit 1; }
rm -rf $O; mkdir -p $O
export TEMP='C:\Programming\GitHub\OpenH3M\.local\build-temp' TMP='C:\Programming\GitHub\OpenH3M\.local\build-temp'
$P -B $T/build_scenario_checkpoint.py --project C:/Programming/GitHub/OpenH3M --disc-maps C:/X360/ISOs/H3M/maps --slot zanzibar --stock-materials --stock-forge-palette \
  --mcc-shared "$MW/maps/shared.map" --source C:/Programming/GitHub/OpenH3M/.local/h3ek-source/maps/penance.map \
  --basis C:/X360/ISOs/H3M/maps/zanzibar.map --xex C:/Programming/GitHub/OpenH3M/.local/xenia-canary/game-local/default.xex \
  --sound-bank "$MW/fmod/pc/sfx.fsb" --decoder C:/X360/ISOs/H3M/.local/tools/vgmstream-r2117/vgmstream-cli.exe \
  --output $O/zanzibar-p1.map --report $O/build-p1.json > $O/build-p1.log 2>&1 || { echo convert failed; grep -E "Error|error" $O/build-p1.log | tail -5; exit 1; }
rm -f .local/h3ek-source/maps/penance.map
echo "donor $O/zanzibar-p1.map"
