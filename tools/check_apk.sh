#!/bin/bash
# Pre-delivery checks (playbook 08 "Symbol checks"): the library's undefined symbols against bionic's own export lists
# (not the stub sysroot's), Native.java's natives against the exported Java_ symbols, and the APK's contents.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SO=$HOME/.cache/wl2-dual-build/out/android/libwl2dual.so
BIONIC=$HOME/src/bionic
echo "== undefined symbols not exported by bionic (libc, libm, libdl, liblog):"
llvm-nm -D --undefined-only "$SO" | awk '{print $2}' | sed 's/@.*//' | sort -u > /tmp/wl2_undef.txt
cat "$BIONIC/libc/libc.map.txt" "$BIONIC/libm/libm.map.txt" "$BIONIC/libdl/libdl.map.txt" 2>/dev/null \
  | grep -oE '^\s+[A-Za-z_][A-Za-z0-9_]*;' | tr -d ' \t;' | sort -u > /tmp/wl2_bionic.txt
echo "__android_log_write" >> /tmp/wl2_bionic.txt; echo "__android_log_print" >> /tmp/wl2_bionic.txt
comm -23 /tmp/wl2_undef.txt <(sort -u /tmp/wl2_bionic.txt) || true
echo "== natives in Native.java without a Java_ export:"
llvm-nm -D --defined-only "$SO" | grep -o 'Java_com_jack_wl2dual_Native_[A-Za-z0-9_]*' | sed 's/Java_com_jack_wl2dual_Native_//' | sort -u > /tmp/wl2_exp.txt
grep -oE 'native [a-zA-Z<>\[\]]+ [a-zA-Z0-9_]+\(' "$ROOT/app/src/com/jack/wl2dual/Native.java" | awk '{print $3}' | tr -d '(' | sort -u > /tmp/wl2_nat.txt
comm -23 /tmp/wl2_nat.txt /tmp/wl2_exp.txt || true
echo "== APK contents:"
unzip -l "$ROOT/out/Wario Land 2 Dual $(grep -o 'VERSION = "[^"]*"' "$ROOT/app/src/com/jack/wl2dual/MainActivity.java" | cut -d'"' -f2).apk"
