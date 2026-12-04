"""Wario Land 2 Link: per stage, where the block tables ($C400 tiles, bank 4 $D400 attributes) sit in the ROM, and how
many bank-1 tiles the blocks use. python3 tools/re/link_tables.py"""
import glob, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK, ROM

rom = open(ROM, 'rb').read()
def all_at(b):
    out, i = [], rom.find(b)
    while i >= 0:
        out.append(i); i = rom.find(b, i + 1)
    return out
seen = {}
for p in sorted(glob.glob(WORK + '/corpus/s*.bin')):
    s = int(os.path.basename(p)[1:3], 16)
    if s in seen:
        continue
    d = dumpfile(p)
    cpu, wram, vram = d['cpu'], d['wram'], d['vram']
    if cpu[0xC6F1] != 3 or (cpu[0xC6F2] & 15) != 1:
        continue
    t, a = cpu[0xC400:0xC600], wram[0x4400:0x4600]
    ta, aa = all_at(t), all_at(a)
    used1 = sum(1 for i in range(512) if a[i] & 8)
    seen[s] = 1
    print('stage %02X tiles at %s attrs at %s  diff %s  bank-1 quadrants %d' % (
        s, ['%06X' % x for x in ta[:3]], ['%06X' % x for x in aa[:3]],
        (aa[0] - ta[0]) if ta and aa else None, used1))
