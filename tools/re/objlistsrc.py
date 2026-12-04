"""Where a room's object list ($C100, 8 words) comes from: compares each sweep dump's $C100 list with bank $3E's bytes to
find its start, then lists every sweep state (stage, room) whose list is the one holding a given address.
  python3 tools/re/objlistsrc.py ADDR_HEX ...      (e.g. 5E14 69EE: lists that name type $41's record)
"""
import os, sys, glob
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
B = rom[0x3E * 0x4000: 0x3F * 0x4000]
want = [int(a, 16) for a in sys.argv[1:]]
starts = {}
for f in sorted(glob.glob(WORK + '/sweep/s*_i*.bin')):
    d = open(f, 'rb').read(0xC110)
    lst = d[0xC104:0xC108]                    # ids 2-3: the room's own part (ids 0-1 are the same everywhere)
    i = B.find(lst)
    if i < 0: continue
    a = 0x4000 + i - 4
    starts.setdefault(a, []).append(os.path.basename(f)[:-4])
for a in sorted(starts):
    hit = [w for w in want if a <= w < a + 16]
    if hit: print('list 3E:%04X (holds %s): %s' % (a, ' '.join('%04X' % w for w in hit), ' '.join(starts[a])))
print(len(starts), 'distinct lists seen in the sweep')
for w in want:
    if not any(a <= w < a + 16 for a in starts): print('3E:%04X: in no list the sweep loaded' % w)
