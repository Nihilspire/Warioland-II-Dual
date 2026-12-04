"""The Link MAP's picture of the section (cur.png, from window._linkCur via tests/ra_bridge.py's /ra/put) against
RetroArch's own screenshot (SCREENSHOT, paused). python3 ra_compare.py CUR.png RECT_X RECT_Y RA_SHOT.png [CAMX CAMY]

The screenshot is scaled down to 160x144 if needed; the top 136 lines (above the coin window) are searched for over the
section, best place within 24 per channel; with CAMX CAMY only near where the camera says. Prints the best place, the
share of matching pixels, and where the screen sits in world pixels."""
import sys
from PIL import Image
import numpy as np

cur = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int)
rx, ry = int(sys.argv[2]), int(sys.argv[3])
shot = Image.open(sys.argv[4]).convert('RGB')
if shot.size != (160, 144): shot = shot.resize((160, 144), Image.NEAREST)
s = np.asarray(shot).astype(int)[:136]
H, W = cur.shape[:2]
best = (0, 0, 0)
cands = [(x, y) for y in range(0, H - 136 + 1) for x in range(0, W - 160 + 1)]
if len(sys.argv) > 6:
    cx, cy = int(sys.argv[5]) - rx, int(sys.argv[6]) - ry
    cands = [(x, y) for x, y in cands if abs(x - cx) <= 120 and abs(y - cy) <= 120]
for x, y in cands:
    win = cur[y:y + 136, x:x + 160]
    ok = (np.abs(win - s).max(axis=2) <= 24).mean()
    if ok > best[0]: best = (ok, x, y)
ok, x, y = best
print('best %.4f at section %d,%d = world %d,%d' % (ok, x, y, rx + x, ry + y))
# colours aside (RetroArch's own colour correction may differ): where the picture changes from one pixel to the next
edge = lambda a: np.concatenate([(np.abs(a[:, 1:] - a[:, :-1]).sum(axis=2) > 0)[:-1], (np.abs(a[1:] - a[:-1]).sum(axis=2) > 0)[:, :-1]], axis=1)
se = edge(s); eb = (0, 0, 0)
for x2, y2 in cands:
    m = (edge(cur[y2:y2 + 136, x2:x2 + 160]) == se).mean()
    if m > eb[0]: eb = (m, x2, y2)
print('edges %.4f at section %d,%d = world %d,%d' % (eb[0], eb[1], eb[2], rx + eb[1], ry + eb[2]))
x, y = eb[1], eb[2]; win = cur[y:y + 136, x:x + 160]
pairs = {}
for a, b in zip(win.reshape(-1, 3), s.reshape(-1, 3)): pairs.setdefault(tuple(a), {}).setdefault(tuple(b), 0); pairs[tuple(a)][tuple(b)] += 1
cons = sum(max(v.values()) for v in pairs.values()) / (136 * 160)
print('colour map consistency %.4f (each MAP colour to one screen colour)' % cons)
for a, v in sorted(pairs.items(), key=lambda kv: -sum(kv[1].values()))[:8]:
    b = max(v, key=v.get); print('   map %02x%02x%02x -> screen %02x%02x%02x (%d of %d)' % (a + b + (v[b], sum(v.values()))))
ok = max(ok, eb[0])
sys.exit(0 if ok > 0.9 else 1)
