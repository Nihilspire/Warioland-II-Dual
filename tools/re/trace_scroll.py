"""Trace writes to the LCD registers (FF40-FF4B) for a few frames of a state: who writes SCX/SCY/LCDC/WY/WX, on which line."""
import sys, os, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK

st = sys.argv[1]
p = st if st.endswith('.st') else f'{WORK}/corpus/{st}.st'
T = WORK + '/smoke/trace_scroll.txt'
run(['oc 1', f'load {p}', 'run 2', f'trace FF40 FF4B 2000 {T}', 'run 3', 'untrace'])
lines = open(T).read().splitlines()
for l in lines[:80]:
    f = l.split()
    print(' '.join(f[:6]))
by = collections.Counter()
for l in lines:
    f = l.split()
    by[(f[1], [x for x in f if x.startswith('pc=')][0])] += 1
print(by)
