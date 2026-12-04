"""Object records in bank $3E (10 bytes each from 3E:427D, as the spawner reads them) of the given types, and every place in
the ROM that names one (a room's object list).
  python3 tools/re/objrecs.py TYPE_HEX ...
"""
import os, sys
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
B = 0x3E * 0x4000
want = [int(t, 16) for t in sys.argv[1:]]
for a in range(0x427D, 0x4700, 10):
    rec = rom[B + a - 0x4000: B + a - 0x4000 + 10]
    if rec[0] in want:
        lo, hi = a & 255, a >> 8; refs = []
        i = rom.find(bytes([lo, hi]))
        while i >= 0:
            refs.append('%02X:%04X' % (i // 0x4000, i % 0x4000 + (0x4000 if i >= 0x4000 else 0))); i = rom.find(bytes([lo, hi]), i + 1)
        print('3E:%04X type %02X  %s   named at %s' % (a, rec[0], ' '.join('%02X' % b for b in rec), ' '.join([r for r in refs if r.startswith('3E:')] or ['(none in bank 3E)'])))
