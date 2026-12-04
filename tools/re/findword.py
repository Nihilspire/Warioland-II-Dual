"""Every place a 16-bit value appears in the ROM (little-endian), with the byte before it (the opcode, if it is one).
  python3 tools/re/findword.py 403A 4029 ...
"""
import os, sys
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
for a in sys.argv[1:]:
    v = int(a, 16); lo, hi = v & 255, v >> 8
    for i in range(1, len(rom) - 1):
        if rom[i] == lo and rom[i + 1] == hi:
            b = i // 0x4000; pc = i if b == 0 else 0x4000 + i % 0x4000
            ctx = rom[max(0, i - 4):i + 4].hex(' ')
            if rom[i - 1] in (0x21, 0xCD, 0xC3, 0x11, 0x01): print('%s  %02X:%04X  op %02X  [%s]' % (a, b, pc - 1, rom[i - 1], ctx))
