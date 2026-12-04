"""Peek around: HRAM, the scroll and level variables, at a few states."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK

for st in sys.argv[1:] or ['l11_start', 'l11_walk2', 'l11_walk']:
    print('==', st)
    print(run(['oc 1', f'load {WORK}/st/{st}.st', 'peek FF80 64', 'peek FF40 12', 'peek C630 96', 'peek C690 32',
               'peek C740 32', 'peek D530 32', 'peek FF70 1', 'peek C320 3', 'peek C389 1']))
