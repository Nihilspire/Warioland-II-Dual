#!/bin/bash
# Regenerates native/gambatte-dual.patch from the WL2 copy of the core (~/src/gambatte-wl2, gambatte-libretro @ 77f2567).
set -e
G=${GAMBATTE:-$HOME/src/gambatte-wl2}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
(cd "$G" && git diff 77f2567 -- . ) > "$ROOT/native/gambatte-dual.patch"
wc -l "$ROOT/native/gambatte-dual.patch"
