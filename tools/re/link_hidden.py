"""For Wario Land 2 Link (RetroArch): where can the page find what gambatte's memory map hides? Over the corpus dumps in
play: (1) the BG palettes (palette RAM) in WRAM banks RetroArch reaches (0-3, 6-7) or HRAM; (2) the block attribute table
(WRAM bank 4 $D400, 512 bytes) and the tile table ($C400) stored raw in the ROM; (3) level map rows (save RAM banks 1-3)
stored raw in the ROM.
  python3 tools/re/link_hidden.py [EVERY]
"""
import glob, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK, ROM

every = int(sys.argv[1]) if len(sys.argv) > 1 else 5
rom = open(ROM, 'rb').read()
paths = sorted(glob.glob(WORK + '/corpus/s*.bin'))[::every]
palhits, palpart, attr_rom, tile_rom, nplay = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), 0
rows_found, rows_tried = 0, 0
REACH = [(0, 0xC000), (1, 0xD000), (2, 0x10000), (3, 0x11000), (6, 0x14000), (7, 0x15000)]
for p in paths:
    d = dumpfile(p)
    cpu, wram, bg, sram = d['cpu'], d['wram'], d['bgpal'], d['sram']
    if cpu[0xC6F1] != 3 or (cpu[0xC6F2] & 15) != 1:
        continue
    nplay += 1
    hits = []
    for bank, base in REACH:
        blk = wram[bank * 0x1000:(bank + 1) * 0x1000]
        i = blk.find(bg)
        if i >= 0:
            hits.append('w%d:%04X' % (bank, (0xC000 if bank == 0 else 0xD000) + i))
        # palettes 0-6 only (the 7th is often the window's)
        j = blk.find(bg[:56])
        if j >= 0:
            palpart['w%d:%04X' % (bank, (0xC000 if bank == 0 else 0xD000) + j)] += 1
    k = cpu[0xFF80:0x10000].find(bg[:32])
    if k >= 0:
        hits.append('hram:%04X' % (0xFF80 + k))
    for h in hits:
        palhits[h] += 1
    attr = wram[0x4000 + 0x400:0x4000 + 0x600]
    tiles = cpu[0xC400:0xC600]
    a = rom.find(attr[:128]); t = rom.find(tiles[:128])
    attr_rom['found' if a >= 0 else 'no'] += 1
    tile_rom['found' if t >= 0 else 'no'] += 1
    for r in (2, 10, 20):
        row = sram[(1 + r // 32) * 0x2000 + (r % 32) * 0x100:][:160]
        if len(set(row)) > 4:
            rows_tried += 1
            if rom.find(row[:48]) >= 0:
                rows_found += 1
print('dumps in play:', nplay)
print('whole BG palettes found at:', palhits.most_common(8))
print('palettes 0-6 found at:', palpart.most_common(8))
print('attribute table raw in ROM:', dict(attr_rom), ' tile table raw in ROM:', dict(tile_rom))
print('level rows raw in ROM: %d of %d' % (rows_found, rows_tried))
