"""Small helpers around the desktop driver for reverse engineering (WSL, python3).

    from drv import run, png
    out = run(['run 600', 'shot /home/claude/wl2-work/smoke/a.ppm'])
    png('/home/claude/wl2-work/smoke/a.ppm')            # -> a.png beside it

Paths: DRIVE (the driver), WL2_ROM (the ROM), WL2_WORK (test material). Pictures hold game art: keep them in the work
folder or the project's Renders folder, never in chat.
"""
import os, subprocess
from PIL import Image

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROM = os.environ.get('WL2_ROM', WORK + '/wl2.gbc')
DRIVE = os.environ.get('DRIVE', os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive'))


def run(lines, rom=ROM, env=None, timeout=900):
    """Runs the driver with these script lines; returns its stdout (stderr is printed if it failed)."""
    p = subprocess.run([DRIVE, rom, '-'], input='\n'.join(lines) + '\n', capture_output=True, text=True,
                       env=dict(os.environ, **(env or {})), timeout=timeout, cwd=WORK)
    if p.returncode:
        print(p.stderr)
    return p.stdout


def png(ppm, out=None, scale=1):
    im = Image.open(ppm)
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    out = out or ppm[:-4] + '.png'
    im.save(out)
    return out


def sheet(ppms, out, cols=4, scale=1):
    """Several shots on one picture, in reading order."""
    ims = [Image.open(p) for p in ppms]
    w = max(i.width for i in ims); h = max(i.height for i in ims)
    rows = (len(ims) + cols - 1) // cols
    s = Image.new('RGB', (cols * w + (cols - 1) * 2, rows * h + (rows - 1) * 2), (40, 40, 40))
    for k, im in enumerate(ims):
        s.paste(im, ((k % cols) * (w + 2), (k // cols) * (h + 2)))
    if scale != 1:
        s = s.resize((s.width * scale, s.height * scale), Image.NEAREST)
    s.save(out)
    return out


def dumpfile(path):
    """A driver dump: CPU view $0000-$FFFF | WRAM banks 0-7 | VRAM banks 0-1 | BG pal 64 | OBJ pal 64 | SRAM."""
    d = open(path, 'rb').read()
    return {'cpu': d[:0x10000], 'wram': d[0x10000:0x18000], 'vram': d[0x18000:0x1C000],
            'bgpal': d[0x1C000:0x1C040], 'objpal': d[0x1C040:0x1C080], 'sram': d[0x1C080:]}
