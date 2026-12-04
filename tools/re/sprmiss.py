"""Frames where object sprites placed inside the real picture have no matching OAM entry: print the objects and the OAM.
sprmiss.py STATE [FRAMES] [MAXSHOW]"""
import sys, os, subprocess
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import DRIVE, ROM, WORK

st = sys.argv[1]
fr = int(sys.argv[2]) if len(sys.argv) > 2 else 240
mx = int(sys.argv[3]) if len(sys.argv) > 3 else 3
p = st if st.endswith('.st') else f'{WORK}/corpus/{st}.st'
lines = ['oc 1', 'view 256', f'load {p}']
for i in range(fr):
    b = 'RA' if i % 40 >= 30 else 'R'
    lines += [f'run 1 {b}', 'echo F %d' % i, 'wideinfo', 'wideobjs']
out = subprocess.run([DRIVE, ROM, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True, cwd=WORK).stdout
blocks = out.split('F ')
shown = 0
for b in blocks[1:]:
    ls = b.splitlines()
    w = [l for l in ls if l.startswith('wide ')]
    if w and int(w[0].split()[10]) > 0:
        print('frame', ls[0], w[0])
        for l in ls[1:]:
            if l.startswith('obj') or l.startswith('oam'):
                print('   ', l)
        shown += 1
        if shown >= mx:
            break
