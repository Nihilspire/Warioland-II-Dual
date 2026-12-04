#!/bin/bash
# One-time fork of Shantae Dual 0.60 into wl2-dual (2026-11-30). Kept for the record; running it again overwrites.
# Leaves out: git history, build output, keys, the 3DS/recomp/VC/NDS/RetroArch-Link trees, Shantae's own RE tools,
# docs and tests that only make sense for Shantae.
set -e
DST=$(cd "$(dirname "$0")/.." && pwd)                       # this repo
SRC=${SHANTAE_DUAL:-$DST/../../Shantae/shantae-dual}        # Shantae Dual's repo beside it (GBC/Shantae)
mkdir -p "$DST"
rsync -a \
  --exclude '.git' --exclude 'out' --exclude 'nds' --exclude 'vcplugin' --exclude 'linkapp' \
  --exclude 'native/ctr' --exclude 'native/recomp' \
  --exclude 'tools/re' --exclude 'tools/*.keystore*' --exclude '*.pass' --exclude '*.jks' \
  --exclude 'tools/build_link_apk.sh' --exclude 'tools/build_recomp_apk.sh' --exclude 'tools/setup_recomp.sh' \
  --exclude 'tools/fixpaths.py' --exclude 'tools/icon' \
  --exclude 'docs' --exclude 'CHANGELOG.md' --exclude 'README.md' --exclude 'SHANTAE-RAM.md' --exclude 'CLAUDE.md' \
  --exclude 'app/assets/view3d' --exclude 'app/res' \
  --exclude 'tests/duo' --exclude 'tests/ra' --exclude 'tests/__pycache__' \
  "$SRC/" "$DST/"
cd "$DST/tests"
rm -f bosstest.py buttonstest.py caravantest.py dancetest.py dancebeattest.py DanceBeatTest.java monstertest.py \
  openmaptest.py playthrough.py rapagetest.py ratest.py mock_ra.py ra_snapshot.py ra_state.py recomptest.py \
  showreel.py showreel_buttons.py showreel_clips.py showreel_gifs.py spawntest.py view3dsamples.py view3dsweep.py \
  view3dtest.py icontest.py maptime.py
rm -f "$DST/app/src/com/jack/shantaedual/DanceBeat.java"
echo "forked into $DST"
find "$DST" -type f | sed "s|$DST/||" | sort
