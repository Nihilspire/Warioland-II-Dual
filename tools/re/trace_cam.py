"""Trace writes to the camera (FFAD-FFB0) while walking, and print the code around the writers."""
import sys, os, collections, subprocess
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK

T = WORK + '/smoke/trace_cam.txt'
run(['oc 1', f'load {WORK}/st/l11_start.st', 'run 200 R', f'trace FFAD FFB0 400 {T}', 'run 100 R', 'untrace'])
lines = open(T).read().splitlines()
by = collections.Counter()
for l in lines:
    f = l.split()
    by[(f[1], [x for x in f if x.startswith('pc=')][0])] += 1
for k, v in sorted(by.items()):
    print(k, v)
print('\n'.join(lines[:12]))
