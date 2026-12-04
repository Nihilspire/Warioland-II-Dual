"""One-time identity renames after the fork (playbook 02, step 1): package, library, JNI prefix, log tag, names.
Run once from WSL: python3 tools/rename_fork.py"""
import os, re, shutil, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
old = os.path.join(R, 'app/src/com/jack/shantaedual')
new = os.path.join(R, 'app/src/com/jack/wl2dual')
if os.path.isdir(old):
    shutil.move(old, new)
for f in os.listdir(new):
    p = os.path.join(new, f)
    s = open(p, encoding='utf-8').read()
    s = s.replace('package com.jack.shantaedual;', 'package com.jack.wl2dual;')
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


def sub(path, pairs):
    p = os.path.join(R, path)
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        if a not in s:
            print('  (not found in %s: %r)' % (path, a))
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('edited', path)


sub('app/AndroidManifest.xml', [('package="com.jack.shantaedual"', 'package="com.jack.wl2dual"'),
                                ('android:versionCode="60"', 'android:versionCode="1"'),
                                ('android:versionName="0.60"', 'android:versionName="0.1"')])
sub('app/src/com/jack/wl2dual/Native.java', [('System.loadLibrary("shantaedual")', 'System.loadLibrary("wl2dual")'),
                                             ('libshantaedual.so', 'libwl2dual.so')])
sub('native/gbjni.c', [('Java_com_jack_shantaedual_Native_', 'Java_com_jack_wl2dual_Native_'),
                       ('"ShantaeDual"', '"WL2Dual"'),
                       ('JNI bridge for Shantae Dual (com.jack.shantaedual.Native)', 'JNI bridge for Wario Land 2 Dual (com.jack.wl2dual.Native)')])
sub('native/Makefile', [('libshantaedual.so', 'libwl2dual.so')])
sub('tools/build_apk.sh', [('shantaedual', 'wl2dual'), ('Shantae Dual', 'Wario Land 2 Dual'),
                           ('GAMBATTE=${GAMBATTE:-$HOME/src/gambatte}', 'GAMBATTE=${GAMBATTE:-$HOME/src/gambatte-wl2}')])
os.makedirs(os.path.join(R, 'app/res/values'), exist_ok=True)
open(os.path.join(R, 'app/res/values/strings.xml'), 'w', newline='\n').write(
    '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <string name="app_name">Wario Land 2 Dual</string>\n</resources>\n')
print('done')
