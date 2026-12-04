"""From the Chapter 1 card (boot_d.st): start the level, then walk right a while, with shots and positions."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, sheet, WORK

S = WORK + '/smoke/boot4'
os.makedirs(S, exist_ok=True)
lines = ['oc 1', f'load {WORK}/st/boot_d.st', 'tap A', 'run 200']
shots = []
for i in range(6):
    lines += ['run 60', f'shot {S}/e{i:02d}.ppm', 'peek C6F1 3', 'peek D53A 5', 'peek FF42 2', 'peek FF40 1', 'peek FF4A 2']
    shots.append(f'{S}/e{i:02d}.ppm')
lines += [f'save {WORK}/st/l11_start.st']
for i in range(18):
    lines += ['run 30 R', f'shot {S}/f{i:02d}.ppm', 'peek C6F1 3', 'peek D53A 5', 'peek FF42 2']
    shots.append(f'{S}/f{i:02d}.ppm')
lines += [f'save {WORK}/st/l11_walk.st']
print(run(lines))
sheet(shots, S + '/sheet.png', cols=6)
