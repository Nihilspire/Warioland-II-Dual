"""Play a corpus state with WIDE VIEW on; save the self-check mask (wrong pixels red) of the first frames that have any.
maskrun.py STATE [FRAMES] [MAX] -> smoke/mask_STATE_NNN.ppm + a sheet."""
import sys, os, subprocess
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, sheet, WORK

st = sys.argv[1]
frames = int(sys.argv[2]) if len(sys.argv) > 2 else 240
mx = int(sys.argv[3]) if len(sys.argv) > 3 else 8
p = st if st.endswith('.st') else f'{WORK}/corpus/{st}.st'
S = f'{WORK}/smoke/mask_{os.path.basename(st)}'
os.makedirs(S, exist_ok=True)
lines = ['oc 1', 'view 256', f'load {p}']
for i in range(frames):
    b = 'RA' if i % 40 >= 30 else 'R'
    lines += [f'run 1 {b}', 'wideinfo', f'widemask {S}/m{i:03d}.ppm']
out = run(lines)
bad = []
i = 0
for l in out.splitlines():
    if l.startswith('wide '):
        f = l.split()
        if int(f[7]):
            bad.append((i, int(f[6]), int(f[7])))
        i += 1
print(len(bad), 'frames with wrong pixels; first:', bad[:12])
pics = [f'{S}/m{k:03d}.ppm' for k, n, b in bad[:mx]]
if pics:
    sheet(pics, S + '/sheet.png', cols=4, scale=2)
    print(S + '/sheet.png')
for k in range(frames):
    if k not in [b[0] for b in bad[:mx]]:
        try: os.remove(f'{S}/m{k:03d}.ppm')
        except OSError: pass
