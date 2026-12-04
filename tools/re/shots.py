"""Shots of corpus states: shots.py STATE [frames between] [count] [buttons] -> smoke/shots_STATE/sheet.png, with
camera, scroll and window registers printed per shot."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, sheet, WORK

st = sys.argv[1]
gap = int(sys.argv[2]) if len(sys.argv) > 2 else 30
n = int(sys.argv[3]) if len(sys.argv) > 3 else 8
btn = sys.argv[4] if len(sys.argv) > 4 else ''
S = f'{WORK}/smoke/shots_{os.path.basename(st)}'
os.makedirs(S, exist_ok=True)
p = st if st.endswith('.st') else f'{WORK}/corpus/{st}.st'
lines = ['oc 1', f'load {p}']
shots = []
for i in range(n):
    lines += [f'run {gap} {btn}', f'shot {S}/{i:02d}.ppm', 'peek FFAD 4', 'peek FF40 4', 'peek FF4A 2', 'peek C6F1 3']
    shots.append(f'{S}/{i:02d}.ppm')
print(run(lines))
sheet(shots, S + '/sheet.png', cols=4)
print(S + '/sheet.png')
