"""The stage-name parse the Link page uses (link.js readNames), in Python to check all 51 cards.
Stream of cards from 0x089E2C (bank $22). A card: [FINAL] CHAPTER [n] <chapter name> [FINAL] STORY [n] <story name>.
A name is the text between headers. The card breaks names into lines of 10 starting right after the header: where a line
ends in a letter and the next starts with one, the card shows a break the text has no space for, so a space goes there."""
import sys, re
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import ROM

rom = open(ROM, 'rb').read()
BASE, LEN = 0x089E2C, 0x1200


def ch(b):
    if b == 0x20: return ' '
    if 0xE0 <= b <= 0xF9: return chr(97 + b - 0xE0)
    if 0xC0 <= b <= 0xD9: return chr(65 + b - 0xC0)
    if b in (0x5D, 0x5E, 0x5F): return 'ABC'[b - 0x5D]
    if 0x44 <= b <= 0x5A: return chr(b)
    if 0x3A <= b <= 0x43: return '#'                          # a digit tile (two per digit)
    return {0x21: '!', 0x5B: "'", 0x5C: "'", 0x2D: '-', 0xFA: '?'}.get(b, '~')


s = ''.join(ch(x) for x in rom[BASE:BASE + LEN])
hdr = re.compile(r'(?:THE REALLY\s+)?(?:FINAL\s+)?(CHAPTER|STORY)(?: ##)?')
heads = [(m.start(), m.end(), m.group(1)) for m in hdr.finditer(s)]


def name(a, b):
    raw = s[a:b]
    lead = len(raw) - len(raw.lstrip(' '))
    out = ''
    for i, c in enumerate(raw):
        if i > 0 and (i - lead) % 10 == 0 and i - lead > 0 and raw[i - 1].isalpha() and c.isalpha() and False:
            out += ' '
        out += c
    # the 10-column grid starts at the header's end (a + its own padding is part of the name field)
    out = ''
    for i, c in enumerate(raw):
        if i % 10 == 0 and i > 0 and raw[i - 1] not in ' ' and c not in ' !?' and raw[i - 1] not in '-\'':
            out += ' '
        out += c
    return ' '.join(out.split())


names = []
for k in range(len(heads) - 1):
    a, b, kind = heads[k]
    if kind != 'CHAPTER':
        continue
    st = heads[k + 1]
    nxt = heads[k + 2] if k + 2 < len(heads) else (len(s), len(s), '')
    # after a numbered header ("CHAPTER 1", "STORY 2") two spaces of padding; after FINAL ones the name field starts at once
    pad_a = b + (2 if s[b - 2:b] == '##' and s[b:b + 2] == '  ' else 0)
    pad_s = st[1] + (2 if s[st[1] - 2:st[1]] == '##' and s[st[1]:st[1] + 2] == '  ' else 0)
    # the next card's header starts with its own spaces: the story name ends where they begin
    end = nxt[0]
    while end > pad_s and s[end - 1] == ' ':
        end -= 1
    names.append((name(pad_a, st[0]), name(pad_s, end)))
for i, n in enumerate(names[:0x33]):
    print('%02X %-32s %s' % (i, n[0], n[1]))
print(len(names), 'cards')
