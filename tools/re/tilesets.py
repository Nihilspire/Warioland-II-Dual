"""Does a stage keep one tile set? Over the corpus dumps of each stage (in play), compare the block tables ($C400 and bank 4
$D400) and the BG tile data the blocks use, and the sections ($C674-$C677) the dumps were in. For the Link page's map:
if a stage keeps one set, every section can be drawn from the VRAM of any moment in it.
  python3 tools/re/tilesets.py
"""
import glob, os, sys, hashlib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK

by_stage = collections.defaultdict(list)
for p in sorted(glob.glob(WORK + '/corpus/s*.bin')):
    by_stage[os.path.basename(p)[1:3]].append(p)
multi = 0
for s, paths in sorted(by_stage.items()):
    sets, secs = collections.Counter(), collections.Counter()
    for p in paths:
        d = dumpfile(p)
        cpu, wram, vram = d['cpu'], d['wram'], d['vram']
        if cpu[0xC6F1] != 3 or (cpu[0xC6F2] & 15) != 1:
            continue
        tab = bytes(cpu[0xC400:0xC600]) + bytes(wram[0x4000 + 0x400:0x4000 + 0x600])
        lcdc = cpu[0xFF40]
        tiles = bytearray()
        for b in range(128):
            for q in range(4):
                t, a = tab[b * 4 + q], tab[512 + b * 4 + q]
                off = (t * 16 if lcdc & 16 else 0x1000 + ((t ^ 0x80) - 0x80) * 16) + (0x2000 if a & 8 else 0)
                tiles += vram[off:off + 16]
        sets[(hashlib.md5(tab).hexdigest()[:8], hashlib.md5(bytes(tiles)).hexdigest()[:8])] += 1
        secs[tuple(cpu[0xC674:0xC678])] += 1
    tabs = len(set(k[0] for k in sets))
    multi += tabs > 1
    print('stage %s: %d dumps, %d block tables, %d tile data versions, %d sections' % (s, sum(sets.values()), tabs, len(sets), len(secs)))
print('stages with more than one block table:', multi)
