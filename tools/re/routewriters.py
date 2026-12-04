"""Every write of $C6A7 (how the stage ends: 1 exit, 2 secret route or ending) with the value written when it is a
constant, to find the events (not exit blocks) that send a stage down its secret route.
  python3 tools/re/routewriters.py
"""
import os
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
for p in range(2, len(rom) - 2):
    if rom[p] == 0xEA and rom[p + 1] == 0xA7 and rom[p + 2] == 0xC6:
        bank, a = p // 0x4000, p % 0x4000 + (0x4000 if p >= 0x4000 else 0)
        val = '%d' % rom[p - 1] if rom[p - 2] == 0x3E else '0 (xor a)' if rom[p - 1] == 0xAF else '?'
        print('%02X:%04X  value %s' % (bank, a, val))
