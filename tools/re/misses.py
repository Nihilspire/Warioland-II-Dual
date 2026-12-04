"""List individual model misses in the corpus for given block values (or 'none'), with context."""
import sys, os, glob, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import dumpfile, WORK

C = WORK + '/corpus'
want = set(sys.argv[1].split(','))      # e.g. 88,32,none or 'all'
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 40
shown = 0
for p in sorted(glob.glob(C + '/s*.bin')):
    if shown >= limit:
        break
    d = dumpfile(p)
    cpu, vram, wram, sram = d['cpu'], d['vram'], d['wram'], d['sram']
    if cpu[0xC6F1] != 3 or cpu[0xC6F2] not in (0x11, 0x21, 0x31, 0x41):
        continue
    if os.path.basename(p)[:3] in ('s0F', 's20'):
        continue
    camy = cpu[0xFFAD] << 8 | cpu[0xFFAE]
    camx = cpu[0xFFAF] << 8 | cpu[0xFFB0]
    scy, scx, lcdc = cpu[0xFF42], cpu[0xFF43], cpu[0xFF40]
    wx0 = camx + ((scx - camx + 128) & 255) - 128
    wy0 = camy + ((scy - camy + 128) & 255) - 128
    base = 0x1C00 if lcdc & 8 else 0x1800
    for sy in range(18):
        for sx in range(21):
            wx, wy = (wx0 & ~7) + sx * 8, (wy0 & ~7) + sy * 8
            off = base + (((wy & 255) >> 3) * 32) + ((wx & 255) >> 3)
            hw = (vram[off], vram[0x2000 + off])
            tx, ty = wx >> 3, wy >> 3
            r, c = ty >> 1, tx >> 1
            if r < 0 or c < 0 or c >= 160 or r >= 96:
                b = None
                m = None
            else:
                b = sram[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c]
                q = (ty & 1) * 2 + (tx & 1)
                m = (cpu[0xC400 + (b & 0x7F) * 4 + q], wram[0x4400 + b * 4 + q])
            if m == hw:
                continue
            key = 'none' if b is None else str(b)
            if 'all' not in want and key not in want:
                continue
            print(os.path.basename(p), 'cam', camx, camy, 'w', wx, wy, 'row', r, 'col', c, 'block', b, 'model', m, 'hw', hw,
                  'C6F2 %02X' % cpu[0xC6F2], 'pages x', cpu[0xC676], cpu[0xC677], 'y', cpu[0xC675], cpu[0xC674])
            shown += 1
            if shown >= limit:
                break
        if shown >= limit:
            break
