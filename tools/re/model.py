"""A model of how Wario Land II draws its level, checked against the hardware's BG map in a dump.

    level block map: save RAM, bank 1 + row/32, $A000 + (row%32)*$100 + column; columns 0-159 (16 px blocks)
    tiles:           WRAM $C400 + block*4 + quadrant (TL TR BL BR)
    attributes:      WRAM bank 4 $D400 + block*4 + quadrant
    camera:          HRAM FFAD:FFAE (y, big-endian), FFAF:FFB0 (x)

python3 model.py DUMPNAME [more...]: per dump, how many visible BG tiles the model predicts, and the misses.
"""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import dumpfile, WORK


def level(d):
    cpu, wram, sram = d['cpu'], d['wram'], d['sram']

    def block(r, c):
        if r < 0 or c < 0 or c >= 160 or r >= 96:
            return None
        return sram[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c]

    def tile(tx, ty):
        b = block(ty >> 1, tx >> 1)
        if b is None:
            return None
        q = (ty & 1) * 2 + (tx & 1)
        return b, cpu[0xC400 + b * 4 + q], wram[4 * 0x1000 + 0x400 + b * 4 + q]
    return block, tile


def check(name, verbose=True):
    p = name if os.path.exists(name) else f'{WORK}/smoke/{name}.bin'
    d = dumpfile(p)
    cpu, vram = d['cpu'], d['vram']
    block, tile = level(d)
    camy = cpu[0xFFAD] << 8 | cpu[0xFFAE]
    camx = cpu[0xFFAF] << 8 | cpu[0xFFB0]
    scy, scx, lcdc = cpu[0xFF42], cpu[0xFF43], cpu[0xFF40]
    base = 0x1C00 if lcdc & 8 else 0x1800
    ok = bad = 0
    misses = []
    for sy in range(18):
        for sx in range(20):
            wx, wy = camx + sx * 8, camy + sy * 8
            tx, ty = wx >> 3, wy >> 3
            off = base + ((scy + sy * 8) >> 3 & 31) * 32 + ((scx + sx * 8) >> 3 & 31)
            hw = (vram[off], vram[0x2000 + off])
            m = tile(tx, ty)
            if m and (m[1], m[2]) == hw:
                ok += 1
            else:
                bad += 1
                misses.append((sx, sy, m, hw))
    print(f'{name}: cam {camx},{camy} scroll {scx},{scy} lcdc {lcdc:02X}: {ok} match, {bad} miss')
    if verbose:
        for m in misses[:30]:
            print('  ', m)
    return ok, bad


if __name__ == '__main__':
    for n in sys.argv[1:]:
        check(n)
