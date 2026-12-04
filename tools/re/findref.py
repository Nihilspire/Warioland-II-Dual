"""Every place in the ROM that names an address as an operand (ld a,(nn) / ld (nn),a / ld hl,nn / ld de,nn / ld bc,nn).
  python3 tools/re/findref.py D521 D522 ...
"""
import os, sys
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
OPS = {0xFA: 'ld a,(nn)', 0xEA: 'ld (nn),a', 0x21: 'ld hl,nn', 0x11: 'ld de,nn', 0x01: 'ld bc,nn'}
for a in sys.argv[1:]:
    v = int(a, 16); lo, hi = v & 255, v >> 8
    for i in range(len(rom) - 2):
        if rom[i + 1] == lo and rom[i + 2] == hi and rom[i] in OPS:
            b = i // 0x4000; pc = i if b == 0 else 0x4000 + i % 0x4000
            print('%s  %02X:%04X  %s' % (a, b, pc, OPS[rom[i]]))
