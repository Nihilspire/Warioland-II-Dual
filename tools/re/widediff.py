"""Where does the middle differ from the level model? widediff.py STATE FRAMES -> smoke/diff_STATE.png:
the real picture (left), the model under it (middle), differences in red (right). Game art: work folder only."""
import sys, os
sys.path.insert(0, '/home/claude/wl2-dual/tools/re')
from drv import run, dumpfile, WORK
from PIL import Image

st, frames = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
p = st if st.endswith('.st') else f'{WORK}/corpus/{st}.st'
S = f'{WORK}/smoke'
o = run(['oc 1', 'view 160', f'load {p}', f'run {frames} R', f'shot {S}/dn.ppm', f'dump {S}/dn.bin', 'peek FF40 12'])
print(o)
d = dumpfile(f'{S}/dn.bin')
cpu, wram, vram, sram = d['cpu'], d['wram'], d['vram'], d['sram']
nat = Image.open(f'{S}/dn.ppm').convert('RGB')


def pal(raw):
    out = []
    for i in range(32):
        v = raw[i * 2] | raw[i * 2 + 1] << 8
        out.append(((v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31))
    return out


bgp = pal(d['bgpal'])
lcdc, scy, scx = cpu[0xFF40], cpu[0xFF42], cpu[0xFF43]
camy = cpu[0xFFAD] << 8 | cpu[0xFFAE]
camx = cpu[0xFFAF] << 8 | cpu[0xFFB0]
wx0 = camx + ((scx - camx + 128) & 255) - 128
wy0 = camy + ((scy - camy + 128) & 255) - 128
model = Image.new('RGB', (160, 144))
diff = Image.new('RGB', (160, 144))
mp, dp, np_ = model.load(), diff.load(), nat.load()
for y in range(144):
    for x in range(160):
        wx, wy = wx0 + x, wy0 + y
        r, c = wy >> 4, wx >> 4
        b = sram[(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c] & 0x7F
        q = ((wy >> 3) & 1) * 2 + ((wx >> 3) & 1)
        t, a = cpu[0xC400 + b * 4 + q], wram[0x4400 + b * 4 + q]
        base = (t * 16) if lcdc & 0x10 else (0x1000 + ((t ^ 0x80) - 0x80) * 16)
        base += 0x2000 if a & 8 else 0
        yy = 7 - (wy & 7) if a & 0x40 else (wy & 7)
        bit = (wx & 7) if a & 0x20 else 7 - (wx & 7)
        pix = ((vram[base + yy * 2] >> bit) & 1) | ((vram[base + yy * 2 + 1] >> bit) & 1) * 2
        col = bgp[(a & 7) * 4 + pix]
        mp[x, y] = col
        n = np_[x, y]
        same = all(abs(n[i] - col[i]) <= 8 for i in range(3))
        dp[x, y] = n if same else (255, 0, 0)
out = Image.new('RGB', (160 * 3 + 4, 144))
out.paste(nat, (0, 0)); out.paste(model, (162, 0)); out.paste(diff, (324, 0))
out = out.resize((out.width * 2, out.height * 2), Image.NEAREST)
out.save(f'{S}/diff_{os.path.basename(st)}.png')
print(f'{S}/diff_{os.path.basename(st)}.png', 'cam', camx, camy, 'scroll', scx, scy)
