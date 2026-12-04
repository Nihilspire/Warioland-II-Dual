"""Frames whose self-check finds more than 1000 wrong pixels: state file, frame, game state, numbers. badframes.py PATTERN"""
import sys, os, glob, subprocess
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import DRIVE, ROM, WORK

pat = sys.argv[1] if len(sys.argv) > 1 else 's00_*.st'
for st in sorted(glob.glob(WORK + '/corpus/' + pat)):
    lines = ['oc 1', 'view 256', f'load {st}']
    for i in range(240):
        b = 'RA' if i % 40 >= 30 else 'R'
        lines += [f'run 1 {b}', 'peek C6F1 2', 'peek FF40 1', 'wideinfo']
    out = subprocess.run([DRIVE, ROM, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True, cwd=WORK).stdout.splitlines()
    k, s, l = 0, '', ''
    for line in out:
        if line.startswith('C6F1:'): s = line[6:]
        elif line.startswith('FF40:'): l = line[6:]
        elif line.startswith('wide '):
            f = line.split()
            if int(f[7]) > 1000: print(os.path.basename(st), 'frame', k, 'state', s, 'lcdc', l, line)
            k += 1
