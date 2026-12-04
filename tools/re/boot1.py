"""First boot: power on with a blank save and watch what the game shows, a shot every 120 frames, then START."""
import sys
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, png, sheet, WORK

S = WORK + '/smoke/boot'
import os
os.makedirs(S, exist_ok=True)
lines = ['oc 1']
shots = []
for i in range(12):
    lines += ['run 120', f'shot {S}/a{i:02d}.ppm', 'peek C6F1 3', 'peek D510 1']
    shots.append(f'{S}/a{i:02d}.ppm')
lines += ['tap T', 'run 120', f'shot {S}/b0.ppm', 'peek C6F1 3', 'tap T', 'run 120', f'shot {S}/b1.ppm', 'peek C6F1 3',
          'tap A', 'run 240', f'shot {S}/b2.ppm', 'peek C6F1 3', f'save {WORK}/st/boot_b2.st']
shots += [f'{S}/b0.ppm', f'{S}/b1.ppm', f'{S}/b2.ppm']
print(run(lines))
sheet(shots, S + '/sheet.png', cols=5, scale=1)
print('sheet', S + '/sheet.png')
