"""One room of the sweep: the Link MAP's picture at the camera beside the real picture and their difference, plus the
most common colours of each (to tell a colour conversion from a wrong picture). Game art: work folder only.
  python3 tests/mapdiff.py STAGE_HEX NAME           (e.g. 00 i05; needs tests/roomlink.py run with SAVECUR=1)
"""
import collections, os, sys
import numpy as np
from PIL import Image

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
SW = WORK + '/sweep'
s, n = int(sys.argv[1], 16), sys.argv[2]
base = '%s/s%02X_%s' % (SW, s, n)
d = open(base + '.bin', 'rb').read()
im = np.asarray(Image.open(base + '_map.png').convert('RGB')).astype(int)
rl = np.asarray(Image.open(base + '_real.ppm').convert('RGB')).astype(int)
rx, ry = [int(v) for v in open(base + '_map.txt').read().split()]
cy = d[0xFFAD] << 8 | d[0xFFAE]; cx = d[0xFFAF] << 8 | d[0xFFB0]
print('camera', hex(cx), hex(cy), 'SCX/SCY', hex(d[0xFF43]), hex(d[0xFF42]), 'rect', rx, ry, 'map', im.shape)
crop = im[cy - ry:cy - ry + 144, cx - rx:cx - rx + 160]
print('real colours', collections.Counter(map(tuple, rl.reshape(-1, 3))).most_common(6))
print('map colours ', collections.Counter(map(tuple, crop.reshape(-1, 3))).most_common(6))
out = np.zeros((144, 160 * 3 + 4, 3), np.uint8)
out[:crop.shape[0], :crop.shape[1]] = crop; out[:, 162:322] = rl
dd = np.abs(crop[:144, :160] - rl[:crop.shape[0]]).max(axis=2) > 24 if crop.shape[:2] == (144, 160) else np.ones((144, 160), bool)
out[:, 324:484] = (dd[:, :, None] * 255).astype(np.uint8)
Image.fromarray(out).resize((out.shape[1] * 2, 288), Image.NEAREST).save(base + '_diff.png')
print('wrote', base + '_diff.png')
