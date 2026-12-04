"""Run the level model over the whole corpus: match rate per stage and what the misses are."""
import sys, os, glob, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import dumpfile, WORK

C = WORK + '/corpus'


def model_tile(d, tx, ty, hyp):
    cpu, wram, sram = d['cpu'], d['wram'], d['sram']
    r, c = ty >> 1, tx >> 1
    if r < 0 or c < 0 or c >= 160 or r >= 96:
        return None
    b = sram[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c]
    q = (ty & 1) * 2 + (tx & 1)
    tb = b & 0x7F if hyp == 'mask' else b
    return b, cpu[(0xC400 + tb * 4 + q) & 0xFFFF], wram[4 * 0x1000 + 0x400 + tb * 4 + q]


stats = collections.Counter()
missk = collections.Counter()
per = collections.defaultdict(lambda: [0, 0])
worst = []
hyp = sys.argv[1] if len(sys.argv) > 1 else 'mask'
for p in sorted(glob.glob(C + '/s*.bin')):
    d = dumpfile(p)
    cpu, vram = d['cpu'], d['vram']
    if cpu[0xC6F1] != 3 or cpu[0xC6F2] not in (0x11, 0x21, 0x31, 0x41):
        continue
    camy = cpu[0xFFAD] << 8 | cpu[0xFFAE]
    camx = cpu[0xFFAF] << 8 | cpu[0xFFB0]
    scy, scx, lcdc = cpu[0xFF42], cpu[0xFF43], cpu[0xFF40]
    # world origin of the picture: the camera's page, the hardware's scroll
    wx0 = camx + ((scx - camx + 128) & 255) - 128
    wy0 = camy + ((scy - camy + 128) & 255) - 128
    base = 0x1C00 if lcdc & 8 else 0x1800
    ok = bad = 0
    for sy in range(18):
        for sx in range(21):
            wx, wy = (wx0 & ~7) + sx * 8, (wy0 & ~7) + sy * 8
            off = base + (((wy & 255) >> 3) * 32) + ((wx & 255) >> 3)
            hw = (vram[off], vram[0x2000 + off])
            m = model_tile(d, wx >> 3, wy >> 3, hyp)
            if m and (m[1], m[2]) == hw:
                ok += 1
            else:
                bad += 1
                missk[(m[0] if m else None, hw)] += 1
    name = os.path.basename(p)
    per[name[:3]][0] += ok
    per[name[:3]][1] += bad
    worst.append((bad, name, camx, camy, scx, scy, cpu[0xC6F2]))
tot = sum(v[0] for v in per.values()), sum(v[1] for v in per.values())
print('hyp', hyp, 'total match', tot[0], 'miss', tot[1])
for k in sorted(per):
    print(k, per[k])
print('misses by (block, hw):')
for k, v in missk.most_common(40):
    print('  ', k, v)
worst.sort(reverse=True)
print('worst dumps:')
for w in worst[:25]:
    print('  ', w)
