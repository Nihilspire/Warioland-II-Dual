#!/bin/bash
# tests/audio (0.18): AudioOut.bufferBytes on the PC's JVM (the app's own AudioOut.java, against android.jar's stubs:
# only the pure size calculation runs).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
ANDROID_JAR=${ANDROID_JAR:-$HOME/src/platforms/android-33/android.jar}
W=${WL2_WORK:-$HOME/wl2-work}/audio
rm -rf "$W"; mkdir -p "$W"
javac -nowarn -cp "$ANDROID_JAR" -d "$W" "$ROOT/app/src/com/jack/wl2dual/AudioOut.java" "$HERE/BufferTest.java"
java -cp "$W:$ANDROID_JAR" com.jack.wl2dual.BufferTest
