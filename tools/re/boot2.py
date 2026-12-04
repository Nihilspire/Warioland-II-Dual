"""From the first boot's state, run on (pressing A now and then) until the game is in a level, with shots."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, sheet, WORK

S = WORK + '/smoke/boot2'
os.makedirs(S, exist_ok=True)
lines = ['oc 1', f'load {WORK}/st/boot_b2.st']
shots = []
for i in range(24):
    lines += ['run 90', 'tap A' if i % 3 == 2 else 'run 1', f'shot {S}/c{i:02d}.ppm', 'peek C6F1 3', 'peek D53A 4', 'peek FF42 2']
    shots.append(f'{S}/c{i:02d}.ppm')
lines += [f'save {WORK}/st/boot_c.st']
print(run(lines))
sheet(shots, S + '/sheet.png', cols=6)
