"""One-time edit of ~/src/gambatte-wl2: record the colours each line was drawn with (the PPU's own converted palettes),
beside gbx_lineregs. Wario Land II swaps palettes during the visible frame in some stages (?4-4), so the palette RAM at
the frame's end isn't what the picture used. Then regenerate native/gambatte-dual.patch with tools/make_patch.sh."""
import os, sys
p = os.path.expanduser('~/src/gambatte-wl2/libgambatte/src/video/ppu.cpp')
s = open(p).read()
if 'gbx_linepal' in s:
    print('already patched'); sys.exit(0)
a = 'extern "C" { unsigned char gbx_lineregs[144][8]; }\n'
assert s.count(a) == 1
s = s.replace(a, a + '''/* Dual (WIDE VIEW): the colours each line was drawn with, BG 0-31 then OBJ 32-63, as the PPU displays them. */
extern "C" { video_pixel_t gbx_linepal[144][64]; }
''')
b = '\t\t\t\tr[4] = (p.lcdc & 0x20) && p.weMaster && p.wx < 167; r[5] = p.winYPos; r[6] = p.wy; r[7] = 1;\n'
assert s.count(b) == 1
s = s.replace(b, b + '''\t\t\t\tstd::memcpy(gbx_linepal[ly], p.bgPalette, sizeof p.bgPalette);
\t\t\t\tstd::memcpy(gbx_linepal[ly] + 32, p.spPalette, sizeof p.spPalette);
''')
open(p, 'w').write(s)
print('patched', p)
