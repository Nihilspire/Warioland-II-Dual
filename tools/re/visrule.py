"""The game's 'on screen' flag (object flags bit 1) against the stored screen position (+0E sy, +0F sx), over the corpus:
for each sy (and sx) value, how often bit 1 is set. Drawable objects only (bit 0 set)."""
import sys, glob, collections
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import dumpfile, WORK

ys = collections.defaultdict(lambda: [0, 0]); xs = collections.defaultdict(lambda: [0, 0])
for p in sorted(glob.glob(WORK + '/corpus/s*.bin')):
    cpu = dumpfile(p)['cpu']
    if cpu[0xC6F1] != 3:
        continue
    for i in range(8):
        o = 0xC000 + 32 * i
        f = cpu[o]
        if not f & 1:
            continue
        on = 1 if f & 2 else 0
        ys[cpu[o + 0xE]][on] += 1
        xs[cpu[o + 0xF]][on] += 1


def ranges(d):
    on = sorted(k for k, v in d.items() if v[1] and not v[0])
    off = sorted(k for k, v in d.items() if v[0] and not v[1])
    both = sorted(k for k, v in d.items() if v[0] and v[1])
    return on, off, both


for name, d in (('sy', ys), ('sx', xs)):
    on, off, both = ranges(d)
    print(name, 'only on:', on[:3], '..', on[-3:], len(on))
    print(name, 'only off:', off)
    print(name, 'both:', both)
