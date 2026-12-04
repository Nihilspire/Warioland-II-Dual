"""Every `ld (nnnn),a` (EA lo hi) to the given addresses, with a few bytes before it. python3 tools/re/link_findw.py C6A1 C6A2 ..."""
import os, sys
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
for t in sys.argv[1:]:
    a = int(t, 16)
    for p in range(3, len(rom) - 2):
        if rom[p] == 0xEA and rom[p + 1] == a & 255 and rom[p + 2] == a >> 8:
            bank = p // 0x4000
            print('%04X  %02X:%04X  before: %s' % (a, bank, p % 0x4000 + (0x4000 if bank else 0), rom[p - 8:p].hex(' ')))
