"""Render the whole level map of a dump with that moment's VRAM tiles and palettes (game art: work folder only).

    python3 levelpic.py DUMP OUT.png [rows]
Blocks >= 0x80 are outlined in red, the camera's view in yellow.
"""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import dumpfile, WORK
from PIL import Image, ImageDraw


def pal(raw):
    cols = []
    for i in range(32):
        v = raw[i * 2] | raw[i * 2 + 1] << 8
        r, g, b = v & 31, v >> 5 & 31, v >> 10 & 31
        cols.append((r * 255 // 31, g * 255 // 31, b * 255 // 31))
    return cols


def render(d, rows=48, cols=160):
    cpu, wram, vram, sram = d['cpu'], d['wram'], d['vram'], d['sram']
    bgp = pal(d['bgpal'])
    lcdc = cpu[0xFF40]
    im = Image.new('RGB', (cols * 16, rows * 16))
    px = im.load()
    cache = {}
    for r in range(rows):
        for c in range(cols):
            b = sram[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c]
            for q in range(4):
                t = cpu[0xC400 + (b & 0xFF) * 4 + q] if b < 0x80 else 0
                a = wram[4 * 0x1000 + 0x400 + b * 4 + q]
                key = (t, a)
                if key not in cache:
                    base = (t * 16) if lcdc & 0x10 else (0x1000 + ((t ^ 0x80) - 0x80) * 16)
                    base += 0x2000 if a & 8 else 0
                    tl = []
                    for y in range(8):
                        yy = 7 - y if a & 0x40 else y
                        lo, hi = vram[base + yy * 2], vram[base + yy * 2 + 1]
                        row = []
                        for x in range(8):
                            bit = x if a & 0x20 else 7 - x
                            row.append(bgp[(a & 7) * 4 + ((lo >> bit) & 1) + ((hi >> bit) & 1) * 2])
                        tl.append(row)
                    cache[key] = tl
                tl = cache[key]
                ox, oy = c * 16 + (q & 1) * 8, r * 16 + (q >> 1) * 8
                for y in range(8):
                    for x in range(8):
                        px[ox + x, oy + y] = tl[y][x]
    dr = ImageDraw.Draw(im)
    for r in range(rows):
        for c in range(cols):
            b = sram[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c]
            if b >= 0x80:
                dr.rectangle([c * 16, r * 16, c * 16 + 15, r * 16 + 15], outline=(255, 0, 0))
    camy = cpu[0xFFAD] << 8 | cpu[0xFFAE]
    camx = cpu[0xFFAF] << 8 | cpu[0xFFB0]
    dr.rectangle([camx, camy, camx + 159, camy + 143], outline=(255, 255, 0))
    return im


if __name__ == '__main__':
    p = sys.argv[1] if os.path.exists(sys.argv[1]) else f'{WORK}/smoke/{sys.argv[1]}.bin'
    rows = int(sys.argv[3]) if len(sys.argv) > 3 else 48
    render(dumpfile(p), rows).save(sys.argv[2])
    print(sys.argv[2])
