#!/bin/bash
# Builds "Wario Land 2 Dual X.Y.apk" into out/. Run from WSL: bash /home/claude/wl2-dual/tools/build_apk.sh
# Native code builds in ~/.cache/wl2-dual-build (native/ and tools/ link back here; the sysroot lives there because its
# headers differ only by case, and make can't take this folder's spaces). First time: tools/setup_work.sh.
# Needs: aapt zipalign apksigner dalvik-exchange openjdk-17, android.jar (API 33) at $ANDROID_JAR.
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
N=$HOME/.cache/wl2-dual-build
GAMBATTE=${GAMBATTE:-$HOME/src/gambatte-wl2}
ANDROID_JAR=${ANDROID_JAR:-$HOME/src/platforms/android-33/android.jar}
VER=$(grep -o 'VERSION = "[^"]*"' "$ROOT/app/src/com/jack/wl2dual/MainActivity.java" | cut -d'"' -f2)
B=$N/out/apk; rm -rf "$B"; mkdir -p "$B/gen" "$B/classes" "$B/lib/arm64-v8a" "$ROOT/out/android"
sed -i "s/android:versionName=\"[^\"]*\"/android:versionName=\"$VER\"/" "$ROOT/app/AndroidManifest.xml"
# versionCode: major*1000 + minor (0.1 -> 1, 1.12 -> 1012)
CODE=$(echo "$VER" | awk -F. '{ printf "%d", $1 * 1000 + $2 }')
sed -i "s/android:versionCode=\"[^\"]*\"/android:versionCode=\"$CODE\"/" "$ROOT/app/AndroidManifest.xml"
# native
SO=$N/out/android/libwl2dual.so
if [ ! -f "$SO" ] || [ -n "$REBUILD_NATIVE" ] || [ -n "$(find -L "$N/native" -newer "$SO" -type f)" ]; then
  make -C "$N/native" ROOT="$N" TARGET=android GAMBATTE="$GAMBATTE" -j8 android
fi
cp "$SO" "$ROOT/out/android/libwl2dual.so"
cp "$SO" "$B/lib/arm64-v8a/"
# resources + java
aapt package -f -m -J "$B/gen" -M "$ROOT/app/AndroidManifest.xml" -S "$ROOT/app/res" -A "$ROOT/app/assets" -I "$ANDROID_JAR" -F "$B/res.apk"
find "$B/gen" "$ROOT/app/src" -name '*.java' | sed 's/.*/"&"/' > "$B/sources.txt"
if ! javac -nowarn --release 8 -encoding UTF-8 -cp "$ANDROID_JAR" -d "$B/classes" @"$B/sources.txt" > "$B/javac.log" 2>&1; then
  grep -v "^Note:" "$B/javac.log"; echo "javac failed"; exit 1
fi
dalvik-exchange --dex --min-sdk-version=23 --output="$B/classes.dex" "$B/classes"
cp "$B/res.apk" "$B/unsigned.apk"
(cd "$B" && aapt add unsigned.apk classes.dex >/dev/null && aapt add -0 so unsigned.apk lib/arm64-v8a/libwl2dual.so >/dev/null)
zipalign -f -p 16 "$B/unsigned.apk" "$B/aligned.apk"
# Signing key and its password stay out of git and source zips (tools/*.keystore*): the password is the one line of $KS.pass.
# A fresh checkout gets a new key with a random password (it can't update an APK signed with the old key).
KS=$ROOT/tools/wl2dual.keystore
if [ ! -f "$KS" ]; then
  [ -f "$KS.pass" ] || { head -c 18 /dev/urandom | base64 | tr -d '/+=' > "$KS.pass"; chmod 600 "$KS.pass"; }
  P=$(cat "$KS.pass")
  keytool -genkeypair -keystore "$KS" -storepass "$P" -keypass "$P" -alias wl2dual \
    -keyalg RSA -keysize 2048 -validity 20000 -dname "CN=Wario Land 2 Dual, O=Jack" >/dev/null 2>&1
fi
[ -f "$KS.pass" ] || { echo "missing $KS.pass (the keystore's password, one line)"; exit 1; }
OUT="$ROOT/out/Wario Land 2 Dual $VER.apk"
apksigner sign --ks "$KS" --ks-pass "file:$KS.pass" --ks-key-alias wl2dual --out "$OUT" "$B/aligned.apk"
apksigner verify "$OUT" && ls -la "$OUT"
