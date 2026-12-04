"""A sweep room's wide picture above its real Game Boy picture (placed where the middle sits), scaled up, to look at a
room's sides. Game art: $WL2_WORK/sweep/pairs only.
  python3 tests/sweeppair.py s14_i15 [s10_i08 ...]
"""
import os, sys
from PIL import Image

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
SW = WORK + '/sweep'
os.makedirs(SW + '/pairs', exist_ok=True)
for n in sys.argv[1:]:
    w = Image.open('%s/%s_wide.ppm' % (SW, n)); r = Image.open('%s/%s_real.ppm' % (SW, n))
    out = Image.new('RGB', (w.width, w.height * 2 + 4), (40, 40, 40))
    out.paste(w, (0, 0)); out.paste(r, ((w.width - 160) // 2, w.height + 4))
    out.resize((out.width * 2, out.height * 2), Image.NEAREST).save('%s/pairs/%s.png' % (SW, n))
print('ok')
