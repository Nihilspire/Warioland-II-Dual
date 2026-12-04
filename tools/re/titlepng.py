"""The first-start title capture (title.bin, 160 x 144 RGB565) as a PNG, scaled, for reference (game art: work folder only).
  python3 tools/re/titlepng.py [OUT]
"""
import os, struct, sys
from PIL import Image
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
d = open(WORK + '/extract/title.bin', 'rb').read()
im = Image.new('RGB', (160, 144))
px = []
for i in range(160 * 144):
    v = d[i * 2] | d[i * 2 + 1] << 8
    px.append(((v >> 11) << 3, ((v >> 5) & 63) << 2, (v & 31) << 3))
im.putdata(px)
out = sys.argv[1] if len(sys.argv) > 1 else WORK + '/menu/title_ref.png'
im.resize((640, 576), Image.NEAREST).save(out)
print(out)
