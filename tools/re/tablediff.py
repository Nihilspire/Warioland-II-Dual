"""Do the block tables ($C400 tiles, bank 4 $D400 attributes) differ between rooms of a stage? Compares the sweep's dumps.
  python3 tools/re/tablediff.py STAGE_HEX
"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drv import dumpfile, WORK

s = int(sys.argv[1], 16)
ref = None
for p in sorted(glob.glob(WORK + '/sweep/s%02X_*.bin' % s)):
    d = dumpfile(p)
    t = d['cpu'][0xC400:0xC600] + d['wram'][0x4000 + 0x400:0x4000 + 0x600]
    if ref is None: ref = t
    nd = sum(1 for a, b in zip(ref, t) if a != b)
    blocks = sorted(set((i % 512) // 4 for i in range(1024) if ref[i] != t[i]))
    print(os.path.basename(p), 'differs in', nd, 'bytes, blocks', blocks[:20])
