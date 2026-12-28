#!/bin/bash
# The public copy for GitHub (Nihilspire/Warioland-II-Dual), Dual and Link, from the Link's source zip (the newest tree):
#   bash tools/make_public_tree.sh 0.2 [out-dir]        (default ~/wl2-release/tree)
# Then <out-dir>.zip is the release's "Wario.Land.2.Link.<V>.source.zip" (the same files under wl2-dual/).
#
# README.md = the project's RELEASE.md as it is now (the players' page; GitHub shows it), DEVELOPMENT.md = the
# project's README.md (build, test, changes), LICENSE = GPL-2.0 (gambatte's). Left out: RELEASE-discord.txt and out/.
# The source zip is make_source_zip.py's, which refuses keys and passwords; this only takes files away and renames, then
# checks again for key files, the ROM's kinds of files, pictures other than the icons, and paths on this machine.
# (Portrait of Ruin's tools/make_public_tree.sh did the same for its first release.)
set -euo pipefail
V=${1:?Link version, e.g. 0.2}
OUT=${2:-$HOME/wl2-release/tree}
HERE=$(cd "$(dirname "$0")/.." && pwd)
# ZIP= another source zip of the same tree, e.g. the Dual's when only the Dual changed (v0.16: Link still 0.2)
ZIP=${ZIP:-"$HERE/../Wario Land 2 Link $V source.zip"}
# Not handed on: zip (Info-ZIP) takes an exported $ZIP as its own options. Given ZIP=... (v0.16, v0.20, v0.22), the
# zip step below wrote the tree into Desktop\Claude\DUAL.zip (the path cut at its first space) and made no $OUT.zip.
export -n ZIP
[ -f "$ZIP" ] || { echo "no source zip: $ZIP"; exit 1; }
grep -q "Link $V" "$HERE/RELEASE.md" || { echo "RELEASE.md doesn't name Link $V"; exit 1; }

rm -rf "$OUT" "$OUT.zip"; mkdir -p "$OUT"
T=$(mktemp -d); unzip -q "$ZIP" -d "$T"
cp -a "$T/wl2-dual/." "$OUT/"; rm -rf "$T"
cd "$OUT"
rm -rf out
rm -f RELEASE-discord.txt
mv README.md DEVELOPMENT.md
cp "$HERE/RELEASE.md" README.md
rm -f RELEASE.md
cp app/assets/licenses/gambatte-GPLv2.txt LICENSE
# No CLAUDE.md on GitHub, ever (the user, Dec 16: "There should be no claude.md in github ever"): Claude's notes at
# any depth and in any case (CLAUDE.md, CLAUDE.local.md, any claude*.md, a .claude folder) are left out, and the zip
# is checked for them again at the end. (Source zips made before Dec 16 still hold wl2-dual/CLAUDE.md.)
cl=$(find . \( -iname 'claude*.md' -o -iname '.claude' \) -print)
if [ -n "$cl" ]; then
  printf '%s\n' "$cl" | sed 's/^/left out: /'
  printf '%s\n' "$cl" | while IFS= read -r f; do rm -rf -- "$f"; done
fi

bad=$(find . -type f \( -iname '*.keystore*' -o -iname '*.jks*' -o -iname '*.p12' -o -iname '*.pfx' -o -iname '*.pass' \
  -o -iname '*.keypass' -o -iname '*.gb' -o -iname '*.gbc' -o -iname '*.sgb' -o -iname '*.srm' -o -iname '*.sav' \
  -o -iname '*.st' -o -iname '*.state*' -o -iname '*.bin' -o -iname '*.wav' -o -iname '*.apk' -o -iname '*.idsig' \
  -o -iname '*.so' -o -iname '*.a' -o -iname '*.gif' -o -iname '*.mp4' -o -iname '*.jpg' \) )
[ -z "$bad" ] || { echo "refusing, these shouldn't be public:"; echo "$bad"; exit 1; }
left=$(find . -path ./app/res -prune -o -path ./linkapp/res -prune -o -path ./tests/standin.png -prune -o -type f -iname '*.png' -print)
# (tests/standin.png: a plain purple gradient, the menu tests' save-slot thumbnail)
[ -z "$left" ] || { echo "refusing, pictures outside the icons (game art?):"; echo "$left"; exit 1; }
mine=$(grep -rIl --exclude=make_public_tree.sh -e 'C:\\\\Users' -e 'C:/Users' -e '/mnt/c/Users' -e '/home/nihilspire' . || true)
[ -z "$mine" ] || { echo "refusing, paths on this machine in:"; echo "$mine"; exit 1; }

P=$(mktemp -d); ln -s "$OUT" "$P/wl2-dual"
(cd "$P" && zip -qr -X "$OUT.zip" wl2-dual/ -x 'wl2-dual/.git/*')
rm -rf "$P"
z=$(unzip -Z1 "$OUT.zip" | grep -iE '(^|/)(claude[^/]*\.md|\.claude)(/|$)' || true)
[ -z "$z" ] || { echo "refusing, Claude's notes in the zip:"; echo "$z"; rm -f "$OUT.zip"; exit 1; }
echo "$OUT: $(find . -type f | wc -l) files; $OUT.zip $(( $(stat -c %s "$OUT.zip") / 1024 )) KB"
