"""One-time edit of ~/src/gambatte-wl2 (after patch_vramgen.py): log every VRAM write from line 0's start (offset 0-3FFF
and value), so WIDE VIEW can rebuild the VRAM each line saw exactly, even while the game copies tiles across many lines.
gbx_vramgen counts the writes since line 0 started; gbx_linegen[y] is the count line y started with.
Then regenerate native/gambatte-dual.patch with tools/make_patch.sh."""
import os
src = os.path.expanduser('~/src/gambatte-wl2/libgambatte/src/')
p = src + 'video/ppu.cpp'
s = open(p).read()
if 'gbx_vramlog' not in s:
    a = 'extern "C" { unsigned gbx_vramgen = 0; unsigned gbx_linegen[144]; unsigned char gbx_vram0[0x4000]; }\n'
    assert s.count(a) == 1
    s = s.replace(a, '''/* Dual (WIDE VIEW): VRAM writes since line 0 started (gambatte-memory.cpp logs the first 16384: offset and value), the
 * count each line started with, VRAM as line 0 started. */
extern "C" { unsigned gbx_vramgen = 0; unsigned gbx_linegen[144]; unsigned char gbx_vram0[0x4000];
             unsigned short gbx_vramlog[16384]; unsigned char gbx_vramlogv[16384]; }
''')
    b = '\t\t\t\tgbx_linegen[ly] = gbx_vramgen;\n\t\t\t\tif (ly == 0) std::memcpy(gbx_vram0, p.vram, sizeof gbx_vram0);\n'
    assert s.count(b) == 1
    s = s.replace(b, '\t\t\t\tif (ly == 0) { std::memcpy(gbx_vram0, p.vram, sizeof gbx_vram0); gbx_vramgen = 0; }\n\t\t\t\tgbx_linegen[ly] = gbx_vramgen;\n')
    open(p, 'w').write(s)
    print('patched', p)
m = src + 'gambatte-memory.cpp'
s = open(m).read()
if 'gbx_vramlog' not in s:
    a = 'extern "C" unsigned gbx_vramgen;   /* Dual (WIDE VIEW): video/ppu.cpp */\n'
    assert s.count(a) == 1
    s = s.replace(a, 'extern "C" unsigned gbx_vramgen;   /* Dual (WIDE VIEW): video/ppu.cpp */\n'
                     'extern "C" unsigned short gbx_vramlog[16384];\nextern "C" unsigned char gbx_vramlogv[16384];\n')
    b = '\t\t\t\t++gbx_vramgen;\n'
    assert s.count(b) == 1
    s = s.replace(b, '''\t\t\t\tif (gbx_vramgen < 16384) {
\t\t\t\t\tgbx_vramlog[gbx_vramgen] = (unsigned short)(cart_.vrambankptr() + p - cart_.vramdata());
\t\t\t\t\tgbx_vramlogv[gbx_vramgen] = (unsigned char)data;
\t\t\t\t}
\t\t\t\t++gbx_vramgen;
''')
    open(m, 'w').write(s)
    print('patched', m)
