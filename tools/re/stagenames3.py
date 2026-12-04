"""Stage cards as fixed 86-byte blocks from 0x089E30 (bank $22 $5E30): header 14, chapter name 3 x 10, story header 12,
story name 3 x 10. Prints every stage's card the way the Link page reads it (WL2-RAM.md "Stage names")."""
import sys
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import ROM

rom = open(ROM, 'rb').read()


def ch(b):
    if b == 0x20: return ' '
    if 0xE0 <= b <= 0xF9: return chr(97 + b - 0xE0)
    if 0xC0 <= b <= 0xD9: return chr(65 + b - 0xC0)
    if b in (0x5D, 0x5E, 0x5F): return 'ABC'[b - 0x5D]
    if 0x44 <= b <= 0x5A: return chr(b)
    if 0x3A <= b <= 0x43: return '1122334455'[b - 0x3A]
    return {0x21: '!', 0x5B: "'", 0x5C: "'", 0x2D: '-', 0xFA: '?'}.get(b, '{%02X}' % b)


def text(a, n, w):
    return ' / '.join(''.join(ch(x) for x in rom[a + w * k: a + w * k + w]).strip() for k in range(n))


for s in range(0x33):
    a = 0x089E30 + 86 * s
    print('%02X [%s] [%s] [%s] [%s]' % (s, text(a, 1, 14), text(a + 14, 3, 10), text(a + 44, 1, 12), text(a + 56, 3, 10)))
