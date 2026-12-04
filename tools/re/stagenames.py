"""Every stage's card text from the ROM: block s at 0x089E2C + s * 0x56 (WL2-RAM.md "Stage names"). Prints the chapter
and story names, collapsed, to check the layout holds for all 51."""
import sys, re
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import ROM
from cardtext import ch

rom = open(ROM, 'rb').read()
for s in range(0x34):
    b = rom[0x089E2C + s * 0x56: 0x089E2C + (s + 1) * 0x56]
    t = ''.join(ch(x) for x in b)
    m = re.match(r'\s*CHAPTER\s*(\S+)\s*(.*?)\s*STORY\s*(\S+)\s*(.*)$', t)
    if not m:
        print('%02X ??? %r' % (s, t)); continue
    print('%02X ch %-3s %-24s story %-3s %s' % (s, m.group(1), ' '.join(m.group(2).split()), m.group(3), ' '.join(m.group(4).split())))
