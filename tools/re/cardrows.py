"""Raw layout of the first stage cards' text: positions of CHAPTER and STORY in the stream, and each block's bytes."""
import sys
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import ROM

rom = open(ROM, 'rb').read()
base = 0x089E2C
chap = bytes([0x5F, 0x48, 0x5D, 0x50, 0x54, 0x45, 0x52])          # CHAPTER
story = bytes([0x53, 0x54, 0x4F, 0x52, 0x59])                     # STORY
p = []
i = base - 4
while len(p) < 12:
    i = rom.find(chap, i + 1)
    p.append(i)
print('CHAPTER at', [hex(x) for x in p])
print('gaps', [p[k + 1] - p[k] for k in range(len(p) - 1)])
for k in range(4):
    a = p[k] - 2
    b = rom[a:p[k + 1] - 2]
    s = rom.find(story, a)
    print('block', k, 'len', len(b), 'STORY at +%d' % (s - a))
    print('   ', b.hex(' '))
