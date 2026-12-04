"""One-time edit of ~/src/gambatte-wl2: count VRAM writes, note the count each line starts with, and copy VRAM as line 0
starts. Wario Land II updates animated tiles (waterfalls, electric blocks) partway down the frame, so VRAM at the frame's
end is a step ahead of the picture's top lines; WIDE VIEW draws each line's sides from the VRAM that line saw.
Then regenerate native/gambatte-dual.patch with tools/make_patch.sh."""
import os, sys
src = os.path.expanduser('~/src/gambatte-wl2/libgambatte/src/')
p = src + 'video/ppu.cpp'
s = open(p).read()
if 'gbx_vramgen' not in s:
    a = 'extern "C" { video_pixel_t gbx_linepal[144][64]; }\n'
    assert s.count(a) == 1
    s = s.replace(a, a + '''/* Dual (WIDE VIEW): VRAM writes so far (gambatte-memory.cpp), the count each line started with, VRAM as line 0 started. */
extern "C" { unsigned gbx_vramgen = 0; unsigned gbx_linegen[144]; unsigned char gbx_vram0[0x4000]; }
''')
    b = '\t\t\t\tstd::memcpy(gbx_linepal[ly] + 32, p.spPalette, sizeof p.spPalette);\n'
    assert s.count(b) == 1
    s = s.replace(b, b + '''\t\t\t\tgbx_linegen[ly] = gbx_vramgen;
\t\t\t\tif (ly == 0) std::memcpy(gbx_vram0, p.vram, sizeof gbx_vram0);
''')
    open(p, 'w').write(s)
    print('patched', p)
m = src + 'gambatte-memory.cpp'
s = open(m).read()
if 'gbx_vramgen' not in s:
    a = '\t\t\t\tlcd_.vramChange(cc);\n\t\t\t\tcart_.vrambankptr()[p] = data;\n'
    assert s.count(a) == 1
    s = s.replace(a, '\t\t\t\tlcd_.vramChange(cc);\n\t\t\t\t++gbx_vramgen;\n\t\t\t\tcart_.vrambankptr()[p] = data;\n')
    b = 'void Memory::nontrivial_write(unsigned const p, unsigned const data, unsigned long const cc) {\n'
    assert s.count(b) == 1
    s = s.replace(b, 'extern "C" unsigned gbx_vramgen;   /* Dual (WIDE VIEW): video/ppu.cpp */\n' + b)
    open(m, 'w').write(s)
    print('patched', m)
