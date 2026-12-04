"""The 8 object slots ($C000 + 32*i) of dumps, raw, to find where an object keeps its code pointer.
  python3 tools/re/slots.py DUMP...
"""
import sys
for f in sys.argv[1:]:
    d = open(f, 'rb').read(0x10000)
    print(f.split('/')[-1], 'C602=%02X' % d[0xC602])
    for i in range(8):
        s = d[0xC000 + 32 * i: 0xC020 + 32 * i]
        if s[0] & 0x80: print('  %d' % i, ' '.join('%02X' % b for b in s))
