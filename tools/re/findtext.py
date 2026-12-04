"""Find the card's text in the ROM, in the card's tile encoding: script capitals C0-D9, lowercase E0-F9, space 20,
bold capitals at their ASCII codes (A B C at 5D 5E 5F), digits as big two-tile pairs. Prints hits and the bytes around."""
import sys
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import ROM

rom = open(ROM, 'rb').read()


def script(s):
    out = []
    for ch in s:
        if ch == ' ': out.append(0x20)
        elif 'a' <= ch <= 'z': out.append(0xE0 + ord(ch) - 97)
        elif 'A' <= ch <= 'Z': out.append(0xC0 + ord(ch) - 65)
        else: out.append(None)
    return out


def find(pat):
    hits = []
    for i in range(len(rom) - len(pat)):
        if all(p is None or rom[i + k] == p for k, p in enumerate(pat)):
            hits.append(i)
            if len(hits) > 5: break
    return hits


for s in ['Turn off the', 'One Noisy', 'the alarm', 'Return the hen']:
    h = find(script(s))
    print(repr(s), ['%06X' % x for x in h])
    for x in h[:2]:
        print('   ', rom[x - 32:x + 48].hex(' '))
