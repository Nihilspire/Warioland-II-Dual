"""What each stage's clear does, from the ROM: 27:4AF7 (at the clear) takes the next stage, or with $C6A7 = 2 (a secret exit or
an ending) jumps through 27:4B1A's table by stage: `ld a,NN` then 4B9A (the stage to unlock), or 4BA9-4BBD (an ending:
$C723 = 1-6, and 1-5 also set bit $C723 - 1 of $D521 through 00:07D7 -> 26:4029), or 4B13 (`jp $015A`, nothing special).
  python3 tools/re/clearroutes.py
"""
import os
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
def rb(a): return rom[0x27 * 0x4000 + a - 0x4000]
def rw(a): return rb(a) | rb(a + 1) << 8
END = {0x4BA9: 1, 0x4BAD: 2, 0x4BB1: 3, 0x4BB5: 4, 0x4BB9: 5, 0x4BBD: 6}
def name(s):
    if s < 0x19: return '%d-%d' % (s // 5 + 1, s % 5 + 1)
    if s < 0x32: return '?%d-%d' % ((s - 0x19) // 5 + 1, (s - 0x19) % 5 + 1)
    return {0x32: 'TA', 0x33: 'FLAG'}.get(s, '%02X' % s)
for s in range(0x34):
    e = rw(0x4B1A + 2 * s)
    if e == 0x4B13: continue
    if e in END: what = 'ENDING %d (C723=%d%s)' % (END[e], END[e], ', D521 bit %d' % (END[e] - 1) if END[e] < 6 else ', no D521 bit')
    elif rb(e) == 0x3E: what = 'secret route -> %s' % name(rb(e + 1))
    else: what = '-> %04X' % e
    print('%-5s (%02X): %s' % (name(s), s, what))
