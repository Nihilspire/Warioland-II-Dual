"""A stage's object list as the spawner (3E:4033) uses it: $C100 + 2*id -> a record in bank $3E whose bytes go into the
new slot (+7 the type first, then +9 +10 ...). Read from a dump (sweep or corpus).
  python3 tools/re/objlist.py DUMP [N]
"""
import os, sys
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
d = open(sys.argv[1], 'rb').read(0x10000); n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
for i in range(n):
    p = d[0xC100 + 2 * i] | d[0xC101 + 2 * i] << 8
    if not p: continue
    rec = rom[0x3E * 0x4000 + p - 0x4000: 0x3E * 0x4000 + p - 0x4000 + 10]
    print('id %d  3E:%04X  type %02X   %s' % (i, p, rec[0], ' '.join('%02X' % b for b in rec)))
