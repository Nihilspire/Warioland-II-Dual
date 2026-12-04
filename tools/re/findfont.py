"""Find the game's font: dump VRAM on the Chapter 1 card (boot_d.st), list the BG map's tiles under the text, and search the
ROM for each tile's 16 bytes (uncompressed). Also renders VRAM's tile sheets (game art: work folder)."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, dumpfile, WORK, ROM
from PIL import Image

D = WORK + '/smoke/card.bin'
run(['oc 1', f'load {WORK}/st/boot_d.st', 'run 2', f'dump {D}', f'shot {WORK}/smoke/card.ppm'])
d = dumpfile(D)
vram, cpu = d['vram'], d['cpu']
rom = open(ROM, 'rb').read()
lcdc = cpu[0xFF40]
print('lcdc %02X' % lcdc)
# tile sheet of VRAM bank 0 and 1 (384 tiles each), grey levels
im = Image.new('L', (16 * 8 * 2 + 4, 24 * 8))
px = im.load()
for bank in range(2):
    for t in range(384):
        for y in range(8):
            lo, hi = vram[bank * 0x2000 + t * 16 + y * 2], vram[bank * 0x2000 + t * 16 + y * 2 + 1]
            for x in range(8):
                v = ((lo >> (7 - x)) & 1) | ((hi >> (7 - x)) & 1) << 1
                px[bank * (128 + 4) + (t % 16) * 8 + x, (t // 16) * 8 + y] = 255 - v * 85
im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
im.save(WORK + '/smoke/card_tiles.png')
# BG map tiles in use
base = 0x1C00 if lcdc & 8 else 0x1800
used = {}
for r in range(18):
    row = []
    for c in range(20):
        t = vram[base + r * 32 + c]; a = vram[0x2000 + base + r * 32 + c]
        row.append('%02X%s' % (t, '+' if a & 8 else ' '))
        used[(t, a & 8)] = used.get((t, a & 8), 0) + 1
    print(' '.join(row))
found = 0
for (t, b), n in sorted(used.items()):
    off = (0x2000 if b else 0) + ((t * 16) if lcdc & 0x10 else 0x1000 + ((t ^ 0x80) - 0x80) * 16)
    data = bytes(vram[off:off + 16])
    if data == bytes(16):
        continue
    hits = []
    i = rom.find(data)
    while i >= 0 and len(hits) < 3:
        hits.append(i)
        i = rom.find(data, i + 1)
    if hits:
        found += 1
        print('tile %02X bank %d -> ROM %s' % (t, b >> 3, ['%06X' % h for h in hits]))
print('tiles found uncompressed in ROM:', found, 'of', len(used))
