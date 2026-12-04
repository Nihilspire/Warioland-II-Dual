"""Stage names from the cards' text (bank $22, from 0x089E2C): for each card, the header (optional FINAL / THE REALLY FINAL,
CHAPTER, a digit pair), three 10-character lines of chapter name, the story header (optional FINAL, STORY, a digit pair),
three 10-character lines of story name. Lines are trimmed and joined with spaces, as the card breaks them."""
import sys
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import ROM

rom = open(ROM, 'rb').read()
CH = bytes([0x5F, 0x48, 0x5D, 0x50, 0x54, 0x45, 0x52])
ST = bytes([0x53, 0x54, 0x4F, 0x52, 0x59])


def ch(b):
    if b == 0x20: return ' '
    if 0xE0 <= b <= 0xF9: return chr(97 + b - 0xE0)
    if 0xC0 <= b <= 0xD9: return chr(65 + b - 0xC0)
    if b in (0x5D, 0x5E, 0x5F): return 'ABC'[b - 0x5D]
    if 0x44 <= b <= 0x5A: return chr(b)
    return {0x21: '!', 0x5B: "'", 0x5C: "'", 0x2D: '-', 0xFA: '?', 0x2E: '.'}.get(b, '?')


def lines(p):
    return ' '.join(''.join(ch(x) for x in rom[p + 10 * k: p + 10 * k + 10]).strip() for k in range(3)).strip()


def header_end(p, word):
    """After CHAPTER / STORY: a space and a digit pair (3A-43) then two spaces, or (FINAL ones) the spaces up to the name."""
    q = p + len(word)
    if rom[q] == 0x20 and 0x3A <= rom[q + 1] <= 0x43:
        return q + 5, (rom[q + 1] - 0x3A) // 2 + 1
    return q + (2 if rom[q + 1] == 0x20 else 1), 0


p = 0x089E2C
for s in range(0x33):
    c = rom.find(CH, p)
    a, chap = header_end(c, CH)
    t = rom.find(ST, a + 30)
    b, story = header_end(t, ST)
    final_ch = rom[c - 7:c - 2] == bytes([0x46, 0x49, 0x4E, 0x5D, 0x4C]) or rom[c - 6:c - 1] == bytes([0x46, 0x49, 0x4E, 0x5D, 0x4C])
    print('%02X chapter %s %-30s story %s %s' % (s, chap or 'F', lines(a), story or 'F', lines(b)))
    p = b + 30
