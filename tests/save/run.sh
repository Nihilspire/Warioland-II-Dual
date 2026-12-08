#!/bin/bash
# tests/save (0.20): IMPORT SAVE / EXPORT SAVE.
#   bash tests/save/run.sh
# 1. SaveFile.java (the app's own file) on the PC's JVM: sizes, footers, RetroArch's RZIP v1/v2, export names, the old
#    save and every state set aside together byte for byte, pruning.
# 2. verdict.py: the game's own check on the real core, as MainActivity.gameCheck runs it.
# 3. savemenutest.py: the SYSTEM page's rows, the toast, the question, the page's calls (headless Chromium).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
WK=${WL2_WORK:-/home/claude/wl2-work}
W=$WK/save
rm -rf "$W"; mkdir -p "$W/java"
javac -nowarn -d "$W/java" "$ROOT/app/src/com/jack/wl2dual/SaveFile.java" "$HERE/SaveFileTest.java"
java -cp "$W/java" com.jack.wl2dual.SaveFileTest "$WK/user.srm" "$W/files"
python3 "$HERE/verdict.py"
python3 "$HERE/savemenutest.py"
