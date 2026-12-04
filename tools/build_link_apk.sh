#!/bin/bash
# Builds "Wario Land 2 Link X.Y.apk": the Link page on its own, reading Wario Land II in RetroArch (linkapp/), as Shantae
# Link's tools/build_link_apk.sh. The page is app/assets/link (shared with the Dual) plus linkapp/ra.js, loaded first.
# No native code. The version is VERSION in linkapp/src/com/jack/wl2link/MainActivity.java (bump it on every build).
# Needs: aapt zipalign apksigner dalvik-exchange openjdk-17, android.jar (API 33) at $ANDROID_JAR.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
ANDROID_JAR=${ANDROID_JAR:-$HOME/src/platforms/android-33/android.jar}
VER=$(grep -o 'VERSION = "[^"]*"' "$ROOT/linkapp/src/com/jack/wl2link/MainActivity.java" | cut -d'"' -f2)
MAJ=${VER%%.*}; MIN=${VER#*.}; CODE=$((MAJ * 1000 + MIN))
B=$ROOT/out/linkapk; rm -rf "$B"; mkdir -p "$B/gen" "$B/classes" "$B/assets/link" "$B/res"
sed -i "s/android:versionName=\"[^\"]*\"/android:versionName=\"$VER\"/; s/android:versionCode=\"[^\"]*\"/android:versionCode=\"$CODE\"/" "$ROOT/linkapp/AndroidManifest.xml"
# resources: the Link's own (the coin icon with LINK: ICON_WORD=LINK tools/make_icon.py coin linkapp/res, and its name)
cp -r "$ROOT/linkapp/res/." "$B/res/"
# assets: the shared Link page with ra.js in front of every other script
cp "$ROOT/app/assets/link/"* "$B/assets/link/"
cp "$ROOT/linkapp/ra.js" "$B/assets/link/"
# and the launcher's island scene (drawn from scratch, no game art) for the setup screen (0.2)
cp "$ROOT/app/assets/menu/scene.js" "$B/assets/link/"
sed -i 's|<script src="gbgfx.js"></script>|<script src="ra.js"></script>\n<script src="scene.js"></script>\n<script src="gbgfx.js"></script>|' "$B/assets/link/index.html"
grep -q 'src="ra.js"' "$B/assets/link/index.html" || { echo "ra.js not added to index.html"; exit 1; }
grep -q 'src="scene.js"' "$B/assets/link/index.html" || { echo "scene.js not added to index.html"; exit 1; }
aapt package -f -m -J "$B/gen" -M "$ROOT/linkapp/AndroidManifest.xml" -S "$B/res" -A "$B/assets" -I "$ANDROID_JAR" -F "$B/res.apk"
if ! javac -nowarn --release 8 -encoding UTF-8 -cp "$ANDROID_JAR" -d "$B/classes" $(find "$B/gen" "$ROOT/linkapp/src" -name '*.java') > "$B/javac.log" 2>&1; then
  grep -v "^Note:" "$B/javac.log"; echo "javac failed"; exit 1
fi
dalvik-exchange --dex --min-sdk-version=23 --output="$B/classes.dex" "$B/classes"
cp "$B/res.apk" "$B/unsigned.apk"
(cd "$B" && aapt add unsigned.apk classes.dex >/dev/null)
zipalign -f -p 4 "$B/unsigned.apk" "$B/aligned.apk"
# Signing key and its password stay out of git and zips (tools/*.keystore*): the password is the one line of $KS.pass.
# The first build makes the key with a random password; keep both, an update needs the same key.
KS=$ROOT/tools/wl2link.keystore
if [ ! -f "$KS" ]; then
  [ -f "$KS.pass" ] || { head -c 18 /dev/urandom | base64 | tr -d '/+=' > "$KS.pass"; chmod 600 "$KS.pass"; }
  P=$(cat "$KS.pass")
  keytool -genkeypair -keystore "$KS" -storepass "$P" -keypass "$P" -alias wl2link \
    -keyalg RSA -keysize 2048 -validity 20000 -dname "CN=Wario Land 2 Link, O=Jack" >/dev/null 2>&1
fi
[ -f "$KS.pass" ] || { echo "missing $KS.pass (the keystore's password, one line)"; exit 1; }
OUT="$ROOT/out/Wario Land 2 Link $VER.apk"
apksigner sign --ks "$KS" --ks-pass "file:$KS.pass" --ks-key-alias wl2link --out "$OUT" "$B/aligned.apk"
apksigner verify "$OUT" && ls -la "$OUT"
# nothing from the game in the APK: no ROM-sized files, no captures
unzip -l "$OUT" | awk '{print $4}' | grep -Eiq '\.(gbc|gb|bin|srm|st|wav)$' && { echo "game data in the APK"; exit 1; } || true
