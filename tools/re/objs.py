"""Object slots at C000 + 32*i: check world position vs the stored screen position across the corpus.
Hypothesis: +3/+4 Y (LE), +5/+6 X (LE), +0E screen Y (= Y - scrollY + 16), +0F screen X (= X - scrollX + 8),
+10 frame, +11 attribute xor, +12/+13 frame table pointer; scroll = the shadow FFA0 (SCY) / FFA2 (SCX) with the camera page."""
import sys, os, glob, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import dumpfile, WORK

C = WORK + '/corpus'
flags = collections.Counter()
ok = bad = 0
badl = []
nslots = int(sys.argv[1]) if len(sys.argv) > 1 else 8
for p in sorted(glob.glob(C + '/s*.bin')):
    d = dumpfile(p)
    cpu = d['cpu']
    if cpu[0xC6F1] != 3:
        continue
    camy = cpu[0xFFAD] << 8 | cpu[0xFFAE]
    camx = cpu[0xFFAF] << 8 | cpu[0xFFB0]
    sy = camy + ((cpu[0xFFA0] - camy + 128) & 255) - 128
    sx = camx + ((cpu[0xFFA2] - camx + 128) & 255) - 128
    for i in range(nslots):
        o = 0xC000 + 32 * i
        f = cpu[o]
        if not f:
            continue
        flags[f] += 1
        y = cpu[o + 3] | cpu[o + 4] << 8
        x = cpu[o + 5] | cpu[o + 6] << 8
        ey, ex = (y - sy + 16) & 255, (x - sx + 8) & 255
        if (ey, ex) == (cpu[o + 0xE], cpu[o + 0xF]):
            ok += 1
        else:
            bad += 1
            badl.append((os.path.basename(p), i, '%02X' % f, x, y, sx, sy, (ex, ey), (cpu[o + 0xF], cpu[o + 0xE])))
print('ok', ok, 'bad', bad)
print('flags', sorted(flags.items()))
for b in badl[:20]:
    print(b)
