"""The object lists as the room loader (3E:419x-427x) reads them: four tables of 128 entries in bank $3E (index < $80 or
>= $80, D zero or not), each entry -> header words, a byte for $C69F, then up to 8 record pointers ($7D42 = none).
Prints every (table, index) whose list names a record of the given types.
  python3 tools/re/roomlists.py TYPE_HEX ...
"""
import os, sys
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
B = 0x3E * 0x4000
rd = lambda a: rom[B + a - 0x4000]
rw = lambda a: rd(a) | rd(a + 1) << 8
TABLES = [('D0 <80', 0x638D, 2), ('D0 >=80', 0x6B13, 1), ('D1 <80', 0x4DB3, 2), ('D1 >=80', 0x6179, 1)]


def lists():
    for name, t, words in TABLES:
        for i in range(128):
            p = rw(t + 2 * i)
            if not 0x4000 <= p < 0x8000: break
            a = p + 2 * words + 1; recs = []
            for k in range(8):
                r = rw(a + 2 * k)
                recs.append(r)
            yield name, i, p, recs


if __name__ == '__main__':
    want = [int(t, 16) for t in sys.argv[1:]]
    for name, i, p, recs in lists():
        types = [rd(r) if 0x427D <= r < 0x4700 else None for r in recs]
        if any(t in want for t in types if t is not None):
            print('%-8s idx %02X (%s) entry 3E:%04X  list %s' % (name, i, '%02X' % (i | (0x80 if '>=' in name else 0)), p,
                  ' '.join('%02X' % t if t is not None else '--' for t in types)))
