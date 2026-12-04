"""Watch the title screen: C6F1/C6F2 and the sound level every second for a minute and a half after power-on, no input."""
import sys, os, struct
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK

lines = []
for i in range(100):
    lines += [f'wav {WORK}/smoke/tw{i:02d}.wav 60', 'peek C6F1 2']
out = run(lines)
st = [l.split()[1:] for l in out.splitlines() if l.startswith('C6F1')]
for i in range(100):
    d = open(f'{WORK}/smoke/tw{i:02d}.wav', 'rb').read()[44:]
    s = struct.unpack('<%dh' % (len(d) // 2), d)
    lvl = max(abs(x) for x in s) if s else 0
    os.remove(f'{WORK}/smoke/tw{i:02d}.wav')
    print(f'{i:3d}s {st[i]} level {lvl}')
