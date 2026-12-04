"""One-time edit of ~/src/gambatte-wl2 (the WL2 copy of the core): record the LCD registers each line used, for WIDE VIEW.
Run once, then regenerate native/gambatte-dual.patch with tools/make_patch.sh."""
import os, sys
p = os.path.expanduser('~/src/gambatte-wl2/libgambatte/src/video/ppu.cpp')
s = open(p).read()
if 'gbx_lineregs' in s:
    print('already patched'); sys.exit(0)
a = 'extern "C" { int gbx_nolimit = 0; }\n'
assert s.count(a) == 1
s = s.replace(a, a + '''/* Dual (WIDE VIEW): the LCD registers each line was drawn with, taken as its mode 3 starts: LCDC SCX SCY WX, the window on
 * that line (0/1), the window's own line, WY, and 1 once written. Games change them mid-frame (a band of track under a train);
 * the registers at the frame's end only say what the last band used. Reader: native/wide.c. */
extern "C" { unsigned char gbx_lineregs[144][8]; }
''')
b = '\t\t\tif (gbx_nolimit) gbxRecordLine(p, ly);\n'
assert s.count(b) == 1
s = s.replace(b, b + '''\t\t\tif (ly < 144) {
\t\t\t\tunsigned char *const r = gbx_lineregs[ly];
\t\t\t\tr[0] = p.lcdc; r[1] = p.scx; r[2] = p.scy; r[3] = p.wx;
\t\t\t\tr[4] = (p.lcdc & 0x20) && p.weMaster && p.wx < 167; r[5] = p.winYPos; r[6] = p.wy; r[7] = 1;
\t\t\t}
''')
open(p, 'w').write(s)
print('patched', p)
