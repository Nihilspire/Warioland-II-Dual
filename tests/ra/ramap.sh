#!/bin/bash
# tests/ra/ramap.sh (0.14, 0.15): RetroAchievements' GBC addresses (native/ra.c) against the real core (RetroArch's fixed
# banks since 0.15), over the user's save on the stage select and corpus states in play (tests/ra/ramap.c). Needs the host build (tools/build_host.sh) for
# libgambatte.a. Run: wsl -d Ubuntu -e bash /home/claude/wl2-dual/tests/ra/ramap.sh
set -e
P=$(cd "$(dirname "$0")/../.." && pwd)
N=$HOME/.cache/wl2-dual-build
WORK=${WL2_WORK:-/home/claude/wl2-work}
B=$WORK/ra/map
mkdir -p "$B"
RC=$P/native/rcheevos
mapfile -t RCS < <(find "$RC/src" -name '*.c' | sort)
cd "$P/native"
clang -O1 -g -w -std=gnu99 -D_GNU_SOURCE -DRC_DISABLE_LUA=1 -DRC_HASH_NO_DISC -DRC_HASH_NO_ENCRYPTED -DRC_HASH_NO_ZIP \
  -D__LIBRETRO__ -DHAVE_STDINT_H -DHAVE_INTTYPES_H -DVIDEO_RGB565 -DNDEBUG -DGBX_TRACE \
  -I"${GAMBATTE:-$HOME/src/gambatte-wl2}/libgambatte/libretro-common/include" -I. -I"$RC/include" -I"$RC/src" -o "$B/ramap" "$P/tests/ra/ramap.c" gbcore.c wide.c wake.c extract.c "${RCS[@]}" \
  "$N/out/host/libgambatte.a" -lstdc++ -lm -lpthread
STATES=("$WORK/st/user_t6.st")
for s in $(ls "$WORK/corpus" | grep -E '\.st$' | awk 'NR % 150 == 1'); do STATES+=("$WORK/corpus/$s"); done
"$B/ramap" "$WORK/wl2.gbc" "${STATES[@]}"
