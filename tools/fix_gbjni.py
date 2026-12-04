"""Repairs gbjni.c after a mangled command-line edit, then removes Shantae's Native.warp from Native.java."""
p = '/home/claude/wl2-dual/native/gbjni.c'
s = open(p).read()
a = 'static const char *names[] = { title.wav };/* Reads memory'
assert s.count(a) == 1
s = s.replace(a, '/* Reads memory')
b = '  static const char *names[] = { "title.wav" };'
assert s.count(b) == 1
s = s.replace(b, '  static const char *names[] = { "title.wav", "title.bin", "card.bin" };')
assert 'J(warp)' not in s
open(p, 'w', newline='\n').write(s)
q = '/home/claude/wl2-dual/app/src/com/jack/wl2dual/Native.java'
t = open(q).read().replace('\r\n', '\n')
c = ('    /** Dev room warp: start the scene the game loads for map id 0x00-0x43 (between frames, on the emu thread). */\n'
     '    public static native int warp(int map);\n')
assert t.count(c) == 1
t = t.replace(c, '')
open(q, 'w', newline='\n').write(t)
print('fixed')
