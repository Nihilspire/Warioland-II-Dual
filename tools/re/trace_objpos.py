"""Who writes the objects' screen positions (slot +0E/+0F) and the draw list (C140-C17F)? One frame of a level."""
import sys, os, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK

st = sys.argv[1] if len(sys.argv) > 1 else 's06_04'
p = st if st.endswith('.st') else f'{WORK}/corpus/{st}.st'
T = WORK + '/smoke/trace_objpos.txt'
run(['oc 1', f'load {p}', 'run 2', f'trace C000 C17F 5000 {T}', 'run 1', 'untrace'])
lines = open(T).read().splitlines()
by = collections.Counter()
for l in lines:
    f = l.split()
    a = int(f[1], 16)
    field = ('slot+%02X' % ((a - 0xC000) & 31)) if a < 0xC100 else ('list+%X' % ((a - 0xC140) & 7) if a >= 0xC140 else f[1])
    by[(field, [x for x in f if x.startswith('pc=')][0])] += 1
for k, v in sorted(by.items()):
    print(k, v)
