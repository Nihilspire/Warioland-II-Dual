"""Who fills the column buffer at C38C (and around it) while Wario walks right in 1-1?"""
import sys, os, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK

T = WORK + '/smoke/trace_col.txt'
P = WORK + '/smoke/pc_col.txt'
out = run(['oc 1', f'load {WORK}/st/l11_start.st', 'run 200 R', f'trace C300 C4FF 3000 {T}', 'run 40 R', 'untrace',
           f'save {WORK}/st/l11_walk2.st'])
print(out)
lines = open(T).read().splitlines()
print(len(lines), 'writes')
by = collections.Counter()
for l in lines:
    f = l.split()
    by[(f[1][:3], [x for x in f if x.startswith('pc=')][0])] += 1
for k, v in sorted(by.items()):
    print(k, v)
for l in lines[:60]:
    print(l)
