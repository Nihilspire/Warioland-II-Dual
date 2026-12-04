#!/bin/bash
# Builds the desktop test driver: ~/.cache/wl2-dual-build/out/host/drive (also linked as out/host/drive in the repo's WSL view).
set -e
N=$HOME/.cache/wl2-dual-build
GAMBATTE=${GAMBATTE:-$HOME/src/gambatte-wl2}
make -C "$N/native" ROOT="$N" TARGET=host GAMBATTE="$GAMBATTE" -j8 host
ls -la "$N/out/host/drive"
