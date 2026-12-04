"""Who builds the shadow OAM (CC00-CC9F, the DMA source)? Trace a frame of writes in a level."""
import sys, os, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK

st = sys.argv[1] if len(sys.argv) > 1 else 's06_04'
p = st if st.endswith('.st') else f'{WORK}/corpus/{st}.st'
T = WORK + '/smoke/trace_oam.txt'
run(['oc 1', f'load {p}', 'run 2', f'trace CC00 CC9F 3000 {T}', 'run 1', 'untrace'])
lines = open(T).read().splitlines()
by = collections.Counter()
for l in lines:
    f = l.split()
    by[[x for x in f if x.startswith('pc=')][0]] += 1
print(len(lines), by.most_common(20))
for l in lines[:24]:
    print(l)
