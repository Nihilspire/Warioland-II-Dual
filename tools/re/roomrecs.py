"""Each stage's room records as the room loader reads them (00:1528): 00:2C98 + 2*stage -> a table in bank $0A,
+ 2*room -> the room's record; record byte +4 picks the room's object list (3E:420E on a GBC: 3E:4DB3 / 3E:6179).
Prints every stage and room whose list names a record of the given types (tools/re/roomlists.py).
  python3 tools/re/roomrecs.py TYPE_HEX ...      (no types: every room's list index)
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import roomlists as RL
rom = RL.rom
rd = lambda bank, a: rom[bank * 0x4000 + a - 0x4000] if a >= 0x4000 else rom[a]
rw = lambda bank, a: rd(bank, a) | rd(bank, a + 1) << 8
want = [int(t, 16) for t in sys.argv[1:]]
gbc = {}
for name, i, p, recs in RL.lists():
    if name.startswith('D1'):
        gbc[i | (0x80 if '>=' in name else 0)] = [RL.rd(r) if 0x427D <= r < 0x4700 else None for r in recs]
for s in range(0x33):
    t = rw(0, 0x2C98 + 2 * s); seen = set()
    first = 0x8000
    for room in range(64):
        if t + 2 * room >= first: break
        r = rw(0x0A, t + 2 * room)
        if not t < r < 0x8000: continue                    # not a record pointer (some entries are other words)
        first = min(first, r)
        idx = rd(0x0A, r + 4); types = gbc.get(idx, [])
        if not want:
            seen.add(idx); continue
        hit = [x for x in types if x in want]
        if hit: print('stage %02X room %2d record 0A:%04X list %02X types %s' % (s, room, r, idx, ' '.join('%02X' % x if x is not None else '--' for x in types)))
    if not want: print('stage %02X lists %s' % (s, ' '.join('%02X' % x for x in sorted(seen))))
