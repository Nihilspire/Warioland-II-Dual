"""Decode the stage cards' text blocks in the ROM (found at 089E2C by findtext.py): print blocks as text in the card's
encoding (script A-Z C0-D9, a-z E0-F9, bold CHAPTER/STORY letters at ASCII, digit pairs 3A-43)."""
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
    if b == 0x21: return '!'
    if b == 0x5B: return "'"
    return '{%02X}' % b


start = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x089E00
n = int(sys.argv[2]) if len(sys.argv) > 2 else 0x200
row = ''
for i in range(n):
    row += ch(rom[start + i])
print(row)
