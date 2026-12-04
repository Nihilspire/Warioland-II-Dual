"""Block handlers (bank $20) that reach the exit / secret exit code (20:4F3A-4F9F) by a jump or call, per stage, with the
block numbers that use them: finds secret exits that are not the plain 20:4F60 handler.
  python3 tools/re/handlerjumps.py [STAGE_HEX ...]
"""
import os, sys
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
def rb(a): return rom[0x20 * 0x4000 + a - 0x4000]
def rw(a): return rb(a) | rb(a + 1) << 8
LO, HI = 0x4F3A, 0x4FA0


def reaches(h, depth=0, seen=None):
    """follow straight-line code from h for up to 64 bytes and one level of jumps; return the targets in LO-HI"""
    seen = seen or set(); hits = set(); a = h
    if h in seen or depth > 3: return hits
    seen.add(h)
    for _ in range(64):
        o = rb(a)
        if LO <= a < HI: hits.add(a); return hits
        if o in (0xC3, 0xCD, 0xC2, 0xCA, 0xD2, 0xDA, 0xC4, 0xCC, 0xD4, 0xDC):
            t = rw(a + 1)
            if LO <= t < HI: hits.add(t)
            elif 0x4000 <= t < 0x8000: hits |= reaches(t, depth + 1, seen)
            if o == 0xC3: return hits
            a += 3; continue
        if o in (0x18, 0x20, 0x28, 0x30, 0x38):
            t = a + 2 + (rb(a + 1) - 256 if rb(a + 1) > 127 else rb(a + 1))
            if LO <= t < HI: hits.add(t)
            elif t > a: hits |= reaches(t, depth + 1, seen)
            if o == 0x18: return hits
            a += 2; continue
        if o in (0xC9, 0xD9): return hits
        # instruction length (enough for this scan)
        if o == 0xCB: a += 2
        elif o in (0x01, 0x11, 0x21, 0x31, 0xEA, 0xFA, 0x08): a += 3
        elif o in (0x06, 0x0E, 0x16, 0x1E, 0x26, 0x2E, 0x36, 0x3E, 0xC6, 0xCE, 0xD6, 0xDE, 0xE6, 0xEE, 0xF6, 0xFE, 0xE0, 0xF0, 0xE8, 0xF8): a += 2
        else: a += 1
    return hits


stages = [int(s, 16) for s in sys.argv[1:]] or range(0x33)
for s in stages:
    p = rw(0x5700 + 2 * s)
    tab = p + 2                                    # ld a,(de); rst $28; then 128 words
    out = {}
    for b in range(128):
        h = rw(tab + 2 * b)
        r = reaches(h)
        if r: out.setdefault((h, tuple(sorted(r))), []).append(b)
    print('%02X' % s, '; '.join('%04X->%s blocks %s' % (h, ','.join('%04X' % t for t in r), ','.join('%02X' % b for b in bs)) for (h, r), bs in sorted(out.items())))
