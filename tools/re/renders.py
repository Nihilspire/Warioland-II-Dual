"""WIDE VIEW renders for the user: a few seconds into a corpus state of every chapter, 16:9 (256 x 144) and the real picture
(160 x 144) for each, at 3x, into the project's Renders folder (game art: never in chat)."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, WORK
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'Renders', 'Wide view 0.1')  # the project's Renders
os.makedirs(OUT, exist_ok=True)
PICKS = [('s00_04', '1-1'), ('s02_08', '1-3'), ('s06_04', '2-2'), ('s08_12', '2-4'), ('s0C_08', '3-3'), ('s0F_04', '4-1 train'),
         ('s10_08', '4-2'), ('s13_04', '4-5'), ('s15_08', '5-2'), ('s1A_04', 'H1-2'), ('s20_08', 'H2-3 train'), ('s23_04', 'H3-1'),
         ('s29_08', 'H5-2'), ('s2E_04', 'H4-2'), ('s30_04', 'H4-4'), ('s32_04', 'time attack')]
lines = ['oc 1']
for st, name in PICKS:
    tag = name.replace(' ', '_')
    lines += ['view 160', f'load {WORK}/corpus/{st}.st', 'run 20 R', f'shot {OUT}/{tag}_real.ppm',
              'view 256', f'load {WORK}/corpus/{st}.st', 'run 20 R', f'shot {OUT}/{tag}_wide.ppm']
print(run(lines)[-300:])
for st, name in PICKS:
    tag = name.replace(' ', '_')
    for k in ('real', 'wide'):
        p = f'{OUT}/{tag}_{k}.ppm'
        if os.path.exists(p):
            im = Image.open(p); im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(p[:-4] + '.png'); os.remove(p)
print('renders in', OUT)
