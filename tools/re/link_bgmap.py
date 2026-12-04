"""Wario Land 2 Link: can the page see blocks change (coins taken, blocks broken) in the BG map RetroArch reaches?
Over the corpus in play: for each block fully on screen (above the window), the 4 tile numbers at BG map
((ty & 31) * 32 + (tx & 31)) for world tile (tx, ty) against the level map's block's tiles ($C400), and whether exactly one
block has those 4 tiles. Also: is there a copy of the OBJ palettes beside the BG copy at $C780?
  python3 tools/re/link_bgmap.py [EVERY]"""
import glob, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK

every = int(sys.argv[1]) if len(sys.argv) > 1 else 3
c = collections.Counter()
for p in sorted(glob.glob(WORK + '/corpus/s*.bin'))[::every]:
    d = dumpfile(p); cpu, vram, sram, obj = d['cpu'], d['vram'], d['sram'], d['objpal']
    if cpu[0xC6F1] != 3 or (cpu[0xC6F2] & 15) != 1:
        continue
    c['dumps'] += 1
    c['objpal C7C0'] += cpu[0xC7C0:0xC800] == obj
    tab = cpu[0xC400:0xC600]
    keys = collections.defaultdict(list)
    for b in range(128):
        keys[bytes(tab[b * 4:b * 4 + 4])].append(b)
    camy = cpu[0xFFAD] << 8 | cpu[0xFFAE]; camx = cpu[0xFFAF] << 8 | cpu[0xFFB0]
    base = 0x1C00 if cpu[0xFF40] & 8 else 0x1800
    wy = cpu[0xFF4A] if cpu[0xFF40] & 0x20 else 144
    for r in range((camy + 15) >> 4, (camy + min(wy, 144)) >> 4):
        for col in range((camx + 15) >> 4, (camx + 160) >> 4):
            if r >= 96 or col >= 160:
                continue
            blk = sram[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + col] & 0x7F
            got = bytes(vram[base + ((2 * r + q // 2) & 31) * 32 + ((2 * col + q % 2) & 31)] for q in range(4))
            if got == bytes(tab[blk * 4:blk * 4 + 4]):
                c['match'] += 1
            else:
                c['differ'] += 1
                m = keys.get(got, [])
                c['differ, unique other block' if len(m) == 1 else 'differ, %d blocks' % min(len(m), 2)] += 1
            n = len(keys.get(bytes(tab[blk * 4:blk * 4 + 4]), []))
            if n > 1: c['block shares its tiles with another'] += 1
print(dict(c))
