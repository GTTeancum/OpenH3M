#!/usr/bin/env bash
# Halo 1 bundle prototype: H3EK kit build -> 360 conversion on the Last Resort slot with all five sections loaded together
# (--always-loaded-bsps, as tools/quadcube), Halo 1's own baked lighting carried into the lightmap (--h2-lightmap, the
# Turf route: the npz from h1_level.py/merge_light.py), DMR and CE Magnum as Forge-only weapons on Headlong's privately
# ported basis (Inject360), with the installed conversions' CE wall teleporter, menu limit 32 for Chiron TL-34's 30 shields -> DLC payload (map ID 1766,
# "Halo CE Bundle Test"), previews, LIVE package.
# Usage: build.sh <package name>   (H1_GAIN = brightness of the carried lighting, default 3.0, matched to a Halo 1 reference shot of Chiron)
# Output: the candidate package in .local/h1port/<package name> (a test candidate; not staged)
set -u
NAME=$1; IMG=C:/Programming/GitHub/OpenH3M/.local/h1port/preview.png
LIGHT=C:/Programming/GitHub/OpenH3M/.local/h1port/work/h1-lighting.npz
R=/c/Programming/GitHub/OpenH3M; P=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe
T=tools/warlock-conversion/snapshot/tools; O=.local/h1port
MW='D:/SteamLibrary/steamapps/common/Halo The Master Chief Collection/halo3'   # read only
HEADLONG_BASIS='C:\Programming\GitHub\OpenH3M\.local\headlong\weapons\zanzibar.map'   # stock Last Resort + CE Magnum + DMR
BASIS=C:/Programming/GitHub/OpenH3M/.local/h1port/basis/zanzibar.map   # that, plus Halo 1's teleporter shield (below)
X=/c/Programming/GitHub/OpenH3M/.local/asset-tools/inject360/bin/Release/net48/Inject360.exe
cd $R
[ -n "${SKIP_KIT:-}" ] || (cd .local/h3ek-source && TEMP='C:\Programming\GitHub\OpenH3M\.local\h3ek-source\temp' TMP='C:\Programming\GitHub\OpenH3M\.local\h3ek-source\temp' ./tool.exe build-cache-file 'levels\test\h1bundle\h1bundle' pc > ../h1port/work/kit-build.log 2>&1) || { echo kit failed; tail -5 .local/h1port/work/kit-build.log; exit 1; }
# The CE wall teleporter of the installed Chiron and Boarding Action conversions (Halo Generational Combat, workshop
# 2962955878, read only) ported into a private copy of Headlong's basis with Inject360, stock-style salts (Headlong's
# resalt.py), then the installed conversions' box trigger (tele_box.py)
HGC='D:\SteamLibrary\steamapps\workshop\content\976730\2962955878\maps\putput.map'   # read only
TELE='custom\objects\scen\mp_obj\hce_tele_flat_wide\hce_tele_2_way_flat_wide'
mkdir -p $O/basis; rm -f $O/basis/zanzibar.map
$X port "$HGC" "$HEADLONG_BASIS" 'C:\Programming\GitHub\OpenH3M\.local\h1port\basis\zanzibar.map' "$TELE" > $O/work/basis-port.log 2>&1 || { echo teleporter port failed; tail -5 $O/work/basis-port.log; exit 1; }
$P -B .local/headlong/weapons/resalt.py $O/basis/zanzibar.map > $O/work/basis-resalt.log 2>&1 || { echo resalt failed; tail -3 $O/work/basis-resalt.log; exit 1; }
$P -B tools/h1-port/tele_box.py $O/basis/zanzibar.map || exit 1
rm -rf $O/build; mkdir -p $O/build
export TEMP='C:\Programming\GitHub\OpenH3M\.local\build-temp' TMP='C:\Programming\GitHub\OpenH3M\.local\build-temp'
$P -B $T/build_scenario_checkpoint.py --project C:/Programming/GitHub/OpenH3M --disc-maps C:/X360/ISOs/H3M/maps --slot zanzibar --stock-materials --always-loaded-bsps \
  --stock-forge-palette --prune-donor-bitmaps \
  --forge-extra-weapon 'objects\weapons\pistol\ce_magnum\ce_magnum=objects\weapons\pistol\magnum\magnum|ce_magnum|CE Magnum' \
  --forge-extra-weapon 'objects\weapons\rifle\reach_dmr\reach_dmr=objects\weapons\rifle\battle_rifle\battle_rifle|reach_dmr|DMR' \
  --forge-extra-teleporter "$TELE=objects\multi\teleporter_2way\teleporter_2way|hce_teleporter|Halo 1 Teleporter" \
  --forge-limit hce_tele_2_way_flat_wide=32 \
  --h2-lightmap $LIGHT --h2-lightmap-flat --h2-lightmap-gain ${H1_GAIN:-3.0} \
  --mcc-shared "$MW/maps/shared.map" --source C:/Programming/GitHub/OpenH3M/.local/h3ek-source/maps/h1bundle.map \
  --basis $BASIS --xex C:/Programming/GitHub/OpenH3M/.local/xenia-canary/game-local/default.xex \
  --sound-bank "$MW/fmod/pc/sfx.fsb" --decoder C:/X360/ISOs/H3M/.local/tools/vgmstream-r2117/vgmstream-cli.exe \
  --output $O/build/zanzibar-h1bundle.map --report $O/build/build.json > $O/build/build.log 2>&1 || { echo convert failed; grep -E "Error|error" $O/build/build.log | tail -3; exit 1; }
$P -B tools/h1-port/sky_link.py $O/build/zanzibar-h1bundle.map C:/Programming/GitHub/OpenH3M/.local/xenia-canary/game-local/default.xex || { echo sky link failed; exit 1; }   # object light in Chiron TL-34
[ -n "${DROP_KIT_MAP:-}" ] && rm -f .local/h3ek-source/maps/h1bundle.map   # kept by default so SKIP_KIT=1 can re-run the conversion alone (one copy, replaced by each kit build)
$P -B $T/build_dlc_payload.py --converted $O/build --stock .local/xenia-canary/game-local/maps --output $O/build/payload --report $O/build/payload.json --map h1bundle --source-map $O/build/zanzibar-h1bundle.map > $O/build/payload.log 2>&1 || { echo payload failed; tail -3 $O/build/payload.log; exit 1; }
$P -B $T/build_dlc_previews.py --workshop D:/SteamLibrary/steamapps/workshop/content/976730 --payload $O/build/payload --report $O/build/previews.json --map h1bundle --image h1bundle=$IMG > $O/build/previews.log 2>&1 || { echo previews failed; tail -3 $O/build/previews.log; exit 1; }
mkdir -p $O/build/pkg; $P -B $T/build_dlc_live.py --payload $O/build/payload --output $O/build/pkg/p.pending --report $O/build/package.json > $O/build/live.log 2>&1 || { echo live failed; tail -3 $O/build/live.log; exit 1; }
cp "$(find $O/build/payload -name h1bundle.map | head -1)" $O/build/h1bundle.map   # the packaged map, for make_layouts.py
f=$(ls $O/build/pkg | head -1); rm -f $O/HaloCEBundleTest_*; mv "$O/build/pkg/$f" "$O/$NAME"; rm -rf $O/build/pkg $O/build/payload
ls -la "$O/$NAME"; echo "built $NAME content id $f"
