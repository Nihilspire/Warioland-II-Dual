"""Every state of the Link page from one dump, on one sheet (game art: the work folder only): the map at x1, x1/2 and ALL,
STAGE, OPTIONS and the quiet screen, at the Retroid Pocket Duo's lower screen (640 x 480 page pixels).
  python3 tests/linksheet.py DUMP OUT.png [--size 640x480]
"""
import argparse, os, subprocess, sys, tempfile
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('dump'); ap.add_argument('out'); ap.add_argument('--size', default='640x480')
ap.add_argument('--then', action='append', default=[], help='the game moves on to this dump (another room) before the picture')
a = ap.parse_args()
thens = sum((['--then', d] for d in a.then), [])
tmp = tempfile.mkdtemp(dir=os.environ.get('WL2_WORK', '/home/claude/wl2-work'))
runs = [('x1', ['--tabs', 'map', '--zoom', '1']), ('x12', ['--tabs', 'map', '--zoom', '2']), ('all', ['--tabs', 'map', '--zoom', '0']),
        ('stage', ['--tabs', 'stage']), ('options', ['--tabs', 'options']), ('quiet', ['--tabs', 'map', '--quiet'])]
pics = []
for name, args in runs:
    out = os.path.join(tmp, name)
    p = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'linktest.py'), a.dump, out, '--size', a.size, '--wait', '1600'] + args
                       + (thens if name != 'quiet' else []), capture_output=True, text=True)
    print(name, (p.stdout.strip().splitlines() or ['?'])[-1], p.stderr.strip()[-300:])
    t = args[1]
    pics.append(Image.open('%s_%s.png' % (out, t)).convert('RGB'))
w, h = pics[0].size
sheet = Image.new('RGB', (3 * w + 8, 2 * h + 4), (255, 0, 255))
for i, im in enumerate(pics):
    sheet.paste(im, ((i % 3) * (w + 4), (i // 3) * (h + 4)))
sheet.save(a.out)
print('sheet', a.out)
