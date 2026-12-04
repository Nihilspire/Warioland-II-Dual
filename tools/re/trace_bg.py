"""Trace writes to the BG maps (9800-9FFF) while Wario walks right in 1-1: who streams the level's columns?"""
import sys, os, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK

T = WORK + '/smoke/trace_bg.txt'
out = run(['oc 1', f'load {WORK}/st/l11_start.st', 'run 200 R', 'peek D53A 5', f'trace 9800 9FFF 4000 {T}', 'run 120 R', 'untrace',
           'peek FF42 2', 'peek D53A 5'])
print(out)
lines = open(T).read().splitlines()
print(len(lines), 'writes')
by = collections.Counter()
for l in lines:
    f = l.split()
    pc = [x for x in f if x.startswith('pc=')][0]
    by[pc] += 1
print(by.most_common(20))
for l in lines[:40]:
    print(l)
