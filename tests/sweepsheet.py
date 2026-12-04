"""Contact sheets of tests/roomsweep.py's wide pictures, one per room (its first landing), labelled, 24 to a sheet, for
looking over WIDE VIEW's sides. Game art: $WL2_WORK/sweep/sheets only.
  python3 tests/sweepsheet.py [PER_SHEET]
"""
import os, re, sys
from PIL import Image, ImageDraw

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
SW = WORK + '/sweep'
per = int(sys.argv[1]) if len(sys.argv) > 1 else 24
os.makedirs(SW + '/sheets', exist_ok=True)
seen, items = set(), []
for l in open(SW + '/rooms.txt').read().splitlines():
    m = re.match(r's(..) (\S+)\s+room (\S+ x \S+)', l)
    if m and (m.group(1), m.group(3)) not in seen:
        seen.add((m.group(1), m.group(3))); items.append(('s%s_%s' % (m.group(1), m.group(2)), 's%s %s' % (m.group(1), m.group(3))))
cols = 4
for k in range(0, len(items), per):
    chunk = items[k:k + per]; rows = (len(chunk) + cols - 1) // cols
    sh = Image.new('RGB', (cols * 260, rows * 158), (30, 30, 30)); dr = ImageDraw.Draw(sh)
    for j, (f, lab) in enumerate(chunk):
        im = Image.open('%s/%s_wide.ppm' % (SW, f))
        x, y = (j % cols) * 260, (j // cols) * 158
        sh.paste(im, (x, y)); dr.text((x + 2, y + 145), lab, fill=(255, 255, 0))
    sh.save('%s/sheets/wide_%02d.png' % (SW, k // per))
print(len(items), 'rooms,', (len(items) + per - 1) // per, 'sheets')
