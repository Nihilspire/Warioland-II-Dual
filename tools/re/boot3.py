"""From boot_c.st, run on until the first level is in play (C6F1 = 03), with shots."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, sheet, WORK

S = WORK + '/smoke/boot3'
os.makedirs(S, exist_ok=True)
lines = ['oc 1', f'load {WORK}/st/boot_c.st']
shots = []
for i in range(30):
    lines += ['run 120', f'shot {S}/d{i:02d}.ppm', 'peek C6F1 3', 'peek D53A 4']
    shots.append(f'{S}/d{i:02d}.ppm')
lines += [f'save {WORK}/st/boot_d.st']
print(run(lines))
sheet(shots, S + '/sheet.png', cols=6)
