"""Wario Land 2 Link: the level map and block tables rebuilt from the ROM alone, checked against the corpus.
Stage record (0A:40CB-418C): pointer at 0A:4195 + 2*stage (CGB; 0A:41FD on a DMG) to: [0] $C642 ($FF none), [1] width
($C641), [2] level bank, [3-4] level pointer (lo hi), [5-6] object map (bank $0F), [7-8], [9-11] bank lo hi, [12-14] bank lo hi,
[15-16] block tiles (bank $06, -> $C400), [17-18] block attributes (bank $3C, -> bank 4 $D400; CGB only), [19] $C64B.
Level map (00:2249): from save RAM bank 1 $A000, rows $100 apart, `width` bytes each, banks following at $C000. Codes: 0 end;
n < $80: the next byte n times; n >= $80: n & $7F literal bytes.
Object map (00:22A1): from $A0B0, `width/2` columns ($B0 .. $B0 + width/2 - 1), same codes; not needed by the page.
  python3 tools/re/link_levelrom.py"""
import glob, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK, ROM

rom = open(ROM, 'rb').read()
def at(bank, a): return bank * 0x4000 + (a - 0x4000) if a >= 0x4000 else a
def w(bank, a): p = at(bank, a); return rom[p] | rom[p + 1] << 8

def record(stage):
    p = at(0x0A, w(0x0A, 0x4195 + stage * 2))
    return rom[p:p + 20]

def level(stage):
    r = record(stage)
    width, bank, ptr = r[1], r[2], r[3] | r[4] << 8
    out = bytearray(96 * 160)
    src = at(bank, ptr); row = 0; col = 0
    def put(v):
        nonlocal row, col
        if row < 96 and col < 160: out[row * 160 + col] = v
        col += 1
        if col == width: col = 0; row += 1
    while True:
        n = rom[src]; src += 1
        if n == 0: break
        if n & 0x80:
            for _ in range(n & 0x7F): put(rom[src]); src += 1
        else:
            v = rom[src]; src += 1
            for _ in range(n): put(v)
    return out, width, row

def tables(stage):
    r = record(stage)
    t, a = at(6, r[15] | r[16] << 8), at(0x3C, r[17] | r[18] << 8)
    return rom[t:t + 512], rom[a:a + 512]

firsts = {}
for p in sorted(glob.glob(WORK + '/corpus/s*.bin')):
    s = int(os.path.basename(p)[1:3], 16)
    firsts.setdefault(s, []).append(p)
tot = collections.Counter()
for s, paths in sorted(firsts.items()):
    lv, width, rows = level(s)
    tt, aa = tables(s)
    bad_cells, cells, tab_ok, n = 0, 0, 0, 0
    for pth in paths[:3]:
        d = dumpfile(pth); cpu, wram, sram = d['cpu'], d['wram'], d['sram']
        if cpu[0xC6F1] != 3 or (cpu[0xC6F2] & 15) != 1 or cpu[0xD510] != s:
            continue
        n += 1
        tab_ok += (bytes(cpu[0xC400:0xC600]) == tt) + (bytes(wram[0x4400:0x4600]) == aa)
        for r in range(min(rows, 96)):
            live = sram[(1 + r // 32) * 0x2000 + (r % 32) * 0x100:][:160]
            for c in range(min(width, 160)):
                cells += 1
                if (live[c] & 0x7F) != (lv[r * 160 + c] & 0x7F): bad_cells += 1
    tot['cells'] += cells; tot['bad'] += bad_cells; tot['tab'] += tab_ok; tot['tabn'] += 2 * n
    print('stage %02X width %3d rows %3d  dumps %d  cells differing %5d of %6d  tables ok %d/%d' % (s, width, rows, n, bad_cells, cells, tab_ok, 2 * n))
print('TOTAL cells differing %d of %d; tables ok %d of %d' % (tot['bad'], tot['cells'], tot['tab'], tot['tabn']))
