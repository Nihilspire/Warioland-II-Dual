"""WIDE VIEW shots of corpus states: wideshot.py OUTNAME WIDTH STATE [STATE...] (each: run 2 frames, shot) -> sheet.
Game art: the pictures stay in the work folder."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, sheet, WORK

name, width = sys.argv[1], int(sys.argv[2])
S = f'{WORK}/smoke/wide_{name}'
os.makedirs(S, exist_ok=True)
shots = []
lines = ['oc 1', f'view {width}']
for st in sys.argv[3:]:
    p = st if st.endswith('.st') else f'{WORK}/corpus/{st}.st'
    b = os.path.basename(st).replace('.st', '')
    lines += [f'load {p}', 'run 3', f'shot {S}/{b}.ppm', 'wideinfo']
    shots.append(f'{S}/{b}.ppm')
print(run(lines))
sheet(shots, S + '/sheet.png', cols=2)
print(S + '/sheet.png')
