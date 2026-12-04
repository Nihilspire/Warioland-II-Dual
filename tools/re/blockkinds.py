"""Block handlers per stage (bank $20): each stage's dispatcher (pointer table at 20:5700 by stage) is `ld a,(de); rst $28`
followed by 128 handler addresses, one per block number (bit 7 dropped). This lists each distinct handler that writes the
door kind ($C672) or the treasure-door flag ($C6CE) with the values it writes, and per stage the block numbers that use
them. Used to find treasure doors and the doors' kinds for the Link page's MAP.
  python3 tools/re/blockkinds.py
"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smdis import dis

rom = open(os.environ.get('WL2_ROM', '/home/claude/wl2-work/wl2.gbc'), 'rb').read()
B = 0x20 * 0x4000
def rb(a): return rom[B + a - 0x4000]
def rw(a): return rb(a) | rb(a + 1) << 8

disp = [rw(0x5700 + s * 2) for s in range(0x33)]
uses = collections.defaultdict(lambda: collections.defaultdict(list))   # handler -> stage -> blocks
for s, d in enumerate(disp):
    for b in range(128):
        uses[rw(d + 2 + b * 2)][s].append(b)


def effects(h, depth=0):
    """Writes to C672 / C6CE / C697 along the handler's straight-line code (follows jp/jr to 30 instructions)."""
    out, a, pc, seen = [], None, h, 0
    while seen < 30:
        seen += 1
        op = rb(pc)
        if op == 0x3E: a = rb(pc + 1); pc += 2; continue                    # ld a,n
        if op == 0xAF: a = 0; pc += 1; continue                             # xor a
        if op == 0xEA:                                                      # ld (nn),a
            t = rw(pc + 1)
            if t in (0xC672, 0xC6CE, 0xC697, 0xC6E8): out.append('%04X=%s' % (t, '%02X' % a if a is not None else '?'))
            pc += 3; continue
        if op == 0xC3:                                                      # jp nn
            t = rw(pc + 1)
            if t in (0x47AB, 0x47BC): break
            pc = t; continue
        if op == 0xC9: break
        if op in (0xFA,): a = None; pc += 3; continue                       # ld a,(nn)
        if op in (0xCA, 0xC2, 0xD2, 0xDA, 0xCD, 0x21, 0x11, 0x01): pc += 3; continue
        if op in (0x28, 0x20, 0x30, 0x38, 0x18, 0xE6, 0xFE, 0xCB, 0x06, 0x0E, 0x16, 0x1E, 0xC6, 0xD6, 0xF0, 0xE0): pc += 2; continue
        pc += 1
    return out


for h in sorted(uses):
    e = effects(h)
    if not any(x.startswith('C672') or x.startswith('C6CE') for x in e): continue
    st = ', '.join('%02X:%s' % (s, ','.join('%02X' % b for b in bl)) for s, bl in sorted(uses[h].items()))
    print('handler 20:%04X  %s\n    stages: %s' % (h, ' '.join(e), st[:900]))
