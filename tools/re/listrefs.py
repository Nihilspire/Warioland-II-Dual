"""Who points at a bank-$3E object list: for an address inside a list, every 16-byte window holding it whose start is
named somewhere in the ROM (as a little-endian word), with the places that name it.
  python3 tools/re/listrefs.py ADDR_HEX ...
"""
import os, sys
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()


def where(i):
    return '%02X:%04X' % (i // 0x4000, i % 0x4000 + (0x4000 if i >= 0x4000 else 0))


for w in [int(a, 16) for a in sys.argv[1:]]:
    for s in range(w - 14, w + 1, 1):
        pat = bytes([s & 255, s >> 8]); refs = []; i = rom.find(pat)
        while i >= 0:
            refs.append(where(i)); i = rom.find(pat, i + 1)
        refs = [r for r in refs if not r.startswith('3E:')] + [r for r in refs if r.startswith('3E:')]
        if refs and len(refs) < 12:
            print('3E:%04X holds 3E:%04X (id %d)  named at %s' % (s, w, (w - s) // 2, ' '.join(refs)))
