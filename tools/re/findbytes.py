"""Byte patterns in one bank, e.g. where $41 is stored to HRAM $FF87 (3E 41 E0 87).
  python3 tools/re/findbytes.py BANK_HEX "3E 41 E0 87" ["..."]
"""
import os, sys
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
bank = int(sys.argv[1], 16); base = bank * 0x4000; data = rom[base: base + 0x4000]
for p in sys.argv[2:]:
    pat = bytes(int(v, 16) for v in p.split()); i = data.find(pat)
    while i >= 0:
        print('%s  at %02X:%04X' % (p, bank, i + (0x4000 if bank else 0))); i = data.find(pat, i + 1)
