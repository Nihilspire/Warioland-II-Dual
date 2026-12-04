"""Try a warp from the stage select (user_t6.st): poke the stage id D510, press A, watch what loads."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, sheet, WORK

stage = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x05
S = WORK + f'/smoke/warp{stage:02X}'
os.makedirs(S, exist_ok=True)
lines = ['oc 1', f'load {WORK}/st/user_t6.st', f'poke D510 {stage:02X}', 'tap A']
shots = []
for i in range(12):
    lines += ['run 60', f'shot {S}/w{i:02d}.ppm', 'peek C6F1 3', 'peek D510 1']
    shots.append(f'{S}/w{i:02d}.ppm')
    if i in (6, 8):
        lines += ['tap A']
lines += [f'save {WORK}/st/warp{stage:02X}.st']
print(run(lines))
sheet(shots, S + '/sheet.png', cols=6)
