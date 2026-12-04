#!/bin/bash
# One-time set-up of this machine's work areas for Wario Land 2 Dual (see CLAUDE.md "This machine").
#   /home/claude/wl2-dual          link to the repo (a path without spaces, for scripts)
#   /home/claude/wl2-work          test material: wl2.gbc (the ROM), user.srm (the user's battery save), st/ (states)
#   ~/.cache/wl2-dual-build        native build tree: native/ and tools/ linked back to the repo, out/ real (sysroot etc.)
#   ~/src/gambatte-wl2             gambatte-libretro @ 77f2567 with native/gambatte-dual.patch (Shantae's stays in ~/src/gambatte)
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd -P)                  # this repo (the real path, not the link)
PROJ="$(dirname "$REPO")"
[ -e /home/claude/wl2-dual ] || ln -s "$REPO" /home/claude/wl2-dual
W=/home/claude/wl2-work; mkdir -p "$W/st" "$W/smoke"
cp -n "$PROJ/Wario Land II (USA, Europe) (SGB Enhanced) (GB Compatible).gbc" "$W/wl2.gbc"
[ -f "$W/user.srm" ] || (cd "$W" && python3 -c "import zipfile; z=zipfile.ZipFile('$PROJ/Wario Land 2.zip'); open('user.srm','wb').write(z.read('Wario Land 2.srm'))")
N=$HOME/.cache/wl2-dual-build; mkdir -p "$N/out/android" "$N/out/host"
[ -e "$N/native" ] || ln -s "$REPO/native" "$N/native"
[ -e "$N/tools" ] || ln -s "$REPO/tools" "$N/tools"
# libc++'s two generated config headers live in the repo (tools/libcxx). The sysroot and builtins are the same for every
# gambatte Dual: seed them from Shantae's build if it's there, else build them (tools/setup_toolchain.sh, into $N/out).
mkdir -p "$N/out/libcxx"; cp -r "$REPO/tools/libcxx/include" "$N/out/libcxx/"
SH=${SHANTAE_DUAL:-$PROJ/../Shantae/shantae-dual}/out     # Shantae Dual's build output, if it's beside this project
for d in sysroot builtins; do [ -d "$N/out/$d" ] || { [ -d "$SH/$d" ] && cp -r "$SH/$d" "$N/out/$d"; }; done
[ -d "$N/out/sysroot" ] || bash "$N/tools/setup_toolchain.sh"
G=$HOME/src/gambatte-wl2
if [ ! -d "$G" ]; then
  git clone -q "$HOME/src/gambatte" "$G"            # local clone: no network
  (cd "$G" && git checkout -q 77f2567 && git checkout -q -- . && git apply "$REPO/native/gambatte-dual.patch")
fi
(cd "$G" && git log --oneline -1 && git status --short | wc -l)
ls -la /home/claude/wl2-dual "$W" "$N" "$N/out"
python3 - "$W/wl2.gbc" <<'EOF'
import sys, zlib
d = open(sys.argv[1], 'rb').read()
print('ROM', len(d), 'CRC32 %08X' % (zlib.crc32(d) & 0xffffffff))
EOF
