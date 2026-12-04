"""The pictures tests/menutest.py wrote ($WL2_WORK/menu), on one sheet (game art: keep it in the work folder).
  python3 tests/menusheet.py [OUT.png]
"""
import os, sys
from PIL import Image

D = os.environ.get('WL2_WORK', '/home/claude/wl2-work') + '/menu'
names = ['launcher', 'pause', 'states', 'display', 'dev', 'warp']
ims = [Image.open('%s/%s.png' % (D, n)).convert('RGB') for n in names if os.path.exists('%s/%s.png' % (D, n))]
w = max(i.width for i in ims); h = max(i.height for i in ims)
s = Image.new('RGB', (3 * w + 8, 2 * h + 4), (255, 0, 255))
for k, im in enumerate(ims):
    s.paste(im, ((k % 3) * (w + 4), (k // 3) * (h + 4)))
out = sys.argv[1] if len(sys.argv) > 1 else D + '/sheet.png'
s.save(out)
print(out, [n for n in names if os.path.exists('%s/%s.png' % (D, n))])
