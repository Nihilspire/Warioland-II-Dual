"""A sheet of chosen frames from a transition.py folder (game art: keep it local).
  python3 tools/re/pick.py DIR OUT.png [--cols 3] [--scale 2] F1 F2 ...
"""
import argparse
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('dir'); ap.add_argument('out'); ap.add_argument('frames', nargs='+', type=int)
ap.add_argument('--cols', type=int, default=3); ap.add_argument('--scale', type=int, default=2)
a = ap.parse_args()
ims = [Image.open('%s/f%04d.png' % (a.dir, f)).convert('RGB') for f in a.frames]
w = max(i.width for i in ims); h = max(i.height for i in ims)
rows = (len(ims) + a.cols - 1) // a.cols
s = Image.new('RGB', (a.cols * (w + 2) - 2, rows * (h + 2) - 2), (255, 0, 255))
for k, im in enumerate(ims):
    s.paste(im, ((k % a.cols) * (w + 2) + (w - im.width) // 2, (k // a.cols) * (h + 2)))
s.resize((s.width * a.scale, s.height * a.scale), Image.NEAREST).save(a.out)
