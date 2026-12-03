#!/usr/bin/env bash
# Diagnostic Sword Base variants (never staged): take build.sh's converted map (.local\swordbase\swap\swordbase.map, kept
# after a build), apply ReachPort set edits to a copy, then the same compaction / Forge order / payload / preview / LIVE steps.
# Usage: post_variant.sh <variant name> '<ReachPort set argument>' ...   -> .local\swordbase\variants\<name>\<name>
set -euo pipefail
NAME=$1; shift
cd /c/Programming/GitHub/OpenH3M
S=.local/swordbase; V=$S/variants/$NAME; P=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe; T=tools/warlock-conversion/snapshot/tools
RP=.local/asset-tools/src/Assembly/src/ReachPort/bin/dev/ReachPort.exe
rm -rf $V; mkdir -p $V/conv
cp $S/swap/swordbase.map $V/v.map
# VARIANT_PATCH="<old hex> <new hex>": exact byte patch first (patch_bytes.py); the set below re-seals the checksums
[ -n "${VARIANT_PATCH:-}" ] && $P -I tools/swordbase-port/patch_bytes.py $V/v.map $VARIANT_PATCH
[ $# -gt 0 ] && "$RP" set "C:\\Programming\\GitHub\\OpenH3M\\.local\\swordbase\\variants\\$NAME\\v.map" "$@" | tail -1
export TEMP='C:\Programming\GitHub\OpenH3M\.local\build-temp' TMP='C:\Programming\GitHub\OpenH3M\.local\build-temp'
$P -B $T/compact_native.py $V/v.map $V/c.map --report $V/compact.json > /dev/null; rm $V/v.map
$P -B $T/fix_simulation_order.py $V/c.map $V/conv/isolation.map > /dev/null; rm $V/c.map
$P -B $T/build_dlc_payload.py --converted $V/conv --stock .local/xenia-canary/game-local/maps --output $V/payload --report $V/payload.json --map sword_base > $V/payload.log 2>&1
$P -B $T/build_dlc_previews.py --workshop D:/SteamLibrary/steamapps/workshop/content/976730 --payload $V/payload --report $V/previews.json --map sword_base --image sword_base=$S/preview/m_10_sword_slayer.jpg > /dev/null
mkdir -p $V/pkg
$P -B $T/build_dlc_live.py --payload $V/payload --output $V/pkg/p.pending --report $V/package.json > /dev/null
f=$(ls $V/pkg); mv $V/pkg/$f $V/$NAME; rmdir $V/pkg; rm -rf $V/conv $V/payload
echo "variant $V/$NAME"
