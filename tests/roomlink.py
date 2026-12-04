"""The Link page in every room of tests/roomsweep.py's sweep (headless Chromium, mock Native as tests/linktest.py).

  python3 tests/roomlink.py [STAGE_HEX ...]

Per stage one page, the default settings (MAP at x1/2); the game moves room to room (a dump each, the first landing in
each room). In each room: page errors, the page's state (in play, the stage, its names, the MAP's section = the game's
page limits), and the MAP's own picture of the section (window._linkCur) against the real Game Boy picture at the camera
(best of +-8 px, pixels within 24 per channel). At the end: ALL lists every room visited; the STAGE tab. Pictures of the
page (game art) in $WL2_WORK/sweep/link. Writes sweep/link.txt.
"""
import base64, io, json, os, re, sys, glob
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SW = WORK + '/sweep'
os.makedirs(SW + '/link', exist_ok=True)
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
title = open(WORK + '/extract/title.bin', 'rb').read()
card = open(WORK + '/extract/card.bin', 'rb').read()


def put(out, c, v, t):
    off = 0x0800 + (t - 0x80) * 16 if t >= 0x80 else 0x1000 + t * 16
    for y in range(8):
        lo, hi = v[off + y * 2], v[off + y * 2 + 1]; nlo = nhi = 0
        for x in range(8):
            p = ((lo >> (7 - x)) & 1) | ((hi >> (7 - x)) & 1) << 1
            q = 1 if p == 3 else 2 if p == 2 else 0
            nlo |= (q & 1) << (7 - x); nhi |= (q >> 1) << (7 - x)
        out[c * 16 + y * 2] = nlo; out[c * 16 + y * 2 + 1] = nhi


def font(v):
    out = bytearray(128 * 16)
    for c in range(0x30, 0x3A): put(out, c, v, c)
    for c in range(ord('D'), ord('Z') + 1): put(out, c, v, c); put(out, c + 0x20, v, c)
    for i, t in enumerate((0x5D, 0x5E, 0x5F)): put(out, ord('A') + i, v, t); put(out, ord('a') + i, v, t)
    put(out, ord('!'), v, 0x21); put(out, ord('-'), v, 0x2D); put(out, ord("'"), v, 0x5B)
    return bytes(out)


def video(d):
    pal = d[0x1C000:0x1C080]
    rgb = bytearray()
    for i in range(64):
        v = pal[i * 2] | pal[i * 2 + 1] << 8
        rgb += bytes(((v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31))
    v = d[0x18000:0x1C000] + pal + d[0xFE00:0xFEA0] + bytes([d[0xFF40], d[0xFF42], d[0xFF43], d[0xFF4A], d[0xFF4B]]) + bytes(rgb)
    return base64.b64encode(v).decode()


def levelmap(d):
    sram = d[0x1C080:0x1C080 + 0x8000]
    return b''.join(sram[(1 + r // 32) * 0x2000 + (r % 32) * 0x100:(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + 160] for r in range(96))


def args(d):
    return [base64.b64encode(d[:0x1C080 + 0x8000]).decode(), video(d), base64.b64encode(levelmap(d)).decode()]


MOCK = """
var romBin = atob('%s'), mem = new Uint8Array(0), V = '', LEVEL = '', FONT = '%s', TITLE = '%s';
window.__ff = false; window.__calls = [];
window.__swap = function (d, v, l) { var s = atob(d); mem = new Uint8Array(s.length); for (var i = 0; i < s.length; i++) mem[i] = s.charCodeAt(i); V = v; LEVEL = l; };
__swap.apply(null, %s);
window.Native = { dual: function () { return true; }, running: function () { return true; }, version: function () { return 'sweep'; },
  mem: function (spec) { var out = ''; spec.split(',').forEach(function (p) { var q = p.split(':'), k = '', bank = 0;
      if (/^[wvs][0-7]$/.test(q[0])) { k = q[0][0]; bank = +q[0][1]; q = q.slice(1); }
      var ad = parseInt(q[0], 16), n = q[1] ? +q[1] : 1;
      for (var j = 0; j < n; j++) { var a = (ad + j) & 0xFFFF, v;
        if (k === 'w') v = mem[0x10000 + bank * 0x1000 + (a & 0xFFF)];
        else if (k === 'v') v = mem[0x18000 + bank * 0x2000 + (a - 0x8000)];
        else if (k === 's') v = mem[0x1C080 + bank * 0x2000 + ((a - 0xA000) & 0x1FFF)];
        else v = mem[a];
        out += ('0' + (v | 0).toString(16)).slice(-2); } }); return out; },
  level: function () { return LEVEL; }, video: function () { return V; }, title: function () { return TITLE; },
  font: function () { return FONT; },
  rom: function (off, len) { return off + len <= romBin.length ? btoa(romBin.substr(off, len)) : ''; },
  slots: function () { return '[]'; }, thumb: function () { return ''; }, saveSlot: function () { return true; }, loadSlot: function () { return true; },
  overlay: function () { return false; }, panelOn: function () { return false; }, panel: function () {},
  buttons: function () { return 100; }, ff: function () { return false; }, menu: function () {}, close: function () {} };
"""


def compare(cur, d, real):
    """The MAP's picture at the camera against the real picture, best of +-8 px. The driver's picture has gambatte's LCD
    colour correction and the MAP plain colours, so pixels are compared by colour correspondence: for each MAP colour
    the real colour seen most often under it counts as a match (sprites and wrong tiles break it)."""
    im = np.asarray(Image.open(io.BytesIO(base64.b64decode(cur['png'].split(',', 1)[1]))).convert('RGB')).astype(int)
    rl = np.asarray(Image.open(real).convert('RGB')).astype(int)[:136]          # the coin counter's window at the bottom
    cy = d[0xFFAD] << 8 | d[0xFFAE]; cx = d[0xFFAF] << 8 | d[0xFFB0]
    r = cur['rect']; best = (0, 0, 0)
    for dy in range(-8, 9):
        for dx in range(-8, 9):
            x0, y0 = cx + dx - r['x'], cy + dy - r['y']
            if x0 < 0 or y0 < 0 or x0 + 160 > im.shape[1] or y0 + 136 > im.shape[0]: continue
            a = im[y0:y0 + 136, x0:x0 + 160]; a = (a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2]).ravel()
            q = (rl[..., 0] << 16 | rl[..., 1] << 8 | rl[..., 2]).ravel()
            pair = np.unique(a.astype(np.int64) << 24 | q, return_counts=True)
            top = {}
            for k, c in zip(*pair):
                top[k >> 24] = max(top.get(k >> 24, 0), c)
            m = sum(top.values()) / a.size
            if m > best[0]: best = (m, dx, dy)
    return best


stages = [int(s, 16) for s in sys.argv[1:]] or sorted(set(int(os.path.basename(p)[1:3], 16) for p in glob.glob(SW + '/s*_start.bin')))
txt = open(SW + '/rooms.txt').read().splitlines()
keep = []
if os.environ.get('APPEND') and os.path.exists(SW + '/link.txt'):     # APPEND=1: keep other stages' lines, redo these
    keep = [l for l in open(SW + '/link.txt').read().splitlines() if int(l[1:3], 16) not in stages]
out = open(SW + '/link.txt', 'w')
for l in keep: out.write(l + '\n')
def say(l): print(l, flush=True); out.write(l + '\n')
with sync_playwright() as p:
    for s in stages:
        b = p.chromium.launch()                             # a browser per stage: one for all 51 ran out after ~170 rooms
        firsts, seen = [], set()
        for l in txt:
            m = re.match(r's%02X (\S+)\s+room (\S+ x \S+)' % s, l)
            if m and m.group(2) not in seen: seen.add(m.group(2)); firsts.append((m.group(1), m.group(2)))
        dumps = [open('%s/s%02X_%s.bin' % (SW, s, n), 'rb').read() for n, _ in firsts]
        ctx = b.new_context(viewport={'width': 640, 'height': 480}); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        pg.add_init_script(MOCK % (base64.b64encode(rom).decode(), base64.b64encode(font(card)).decode(),
                                   base64.b64encode(title).decode(), json.dumps(args(dumps[0]))))
        pg.goto(f'file://{ROOT}/app/assets/link/index.html'); pg.wait_for_timeout(600)
        for k, ((name, box), d) in enumerate(zip(firsts, dumps)):
            if k:                                               # through a door, as the game goes: the door step, then play
                dd = bytearray(d); dd[0xC6F2] = 0x12
                pg.evaluate('([d, v, l]) => __swap(d, v, l)', args(bytes(dd))); pg.wait_for_timeout(400)
            pg.evaluate('([d, v, l]) => __swap(d, v, l)', args(d)); pg.wait_for_timeout(700)   # 0.8: the room in ~400 ms
            ls = pg.evaluate('window._linkState()'); cur = pg.evaluate('window._linkCur()')
            pg.screenshot(path='%s/link/s%02X_%s.png' % (SW, s, name))
            lim = d[0xC674:0xC678]; want = '%d,%d,%d,%d' % (lim[2], lim[1], lim[3], lim[0])
            if not cur:
                say('s%02X %-5s room %-12s MAP NONE  play %s stage %s names %s errors %s' % (s, name, box, ls['play'], ls['stage'], ls['names'], errs)); continue
            m, dx, dy = compare(cur, d, '%s/s%02X_%s_real.ppm' % (SW, s, name))
            if os.environ.get('SAVECUR'):                       # for tests/mapdiff.py
                open('%s/s%02X_%s_map.png' % (SW, s, name), 'wb').write(base64.b64decode(cur['png'].split(',', 1)[1]))
                open('%s/s%02X_%s_map.txt' % (SW, s, name), 'w').write('%d %d' % (cur['rect']['x'], cur['rect']['y']))
            say('s%02X %-5s room %-12s play %d stage %02X names %d zoom %s section %s%s  map vs game %.3f at %+d,%+d  places %d errors %d'
                % (s, name, box, ls['play'], ls['stage'] if ls['stage'] is not None else 255, ls['names'], ls['zoom'], cur['key'],
                   '' if cur['key'] == want else ' (game %s)' % want, m, dx, dy, ls['places'], len(errs)))
        pg.evaluate("localStorage.setItem('w2.mapZoom', '0')"); pg.reload(); pg.wait_for_timeout(600)
        for d in dumps:                                     # a fresh page walks the rooms again, then ALL
            dd = bytearray(d); dd[0xC6F2] = 0x12
            pg.evaluate('([d, v, l]) => __swap(d, v, l)', args(bytes(dd))); pg.wait_for_timeout(400)
            pg.evaluate('([d, v, l]) => __swap(d, v, l)', args(d)); pg.wait_for_timeout(700)
        ls = pg.evaluate('window._linkState()')
        pg.screenshot(path='%s/link/s%02X_ALL.png' % (SW, s))
        pg.evaluate("localStorage.setItem('w2.tab', JSON.stringify('stage'))"); pg.reload(); pg.wait_for_timeout(900)
        pg.screenshot(path='%s/link/s%02X_STAGE.png' % (SW, s))
        st2 = pg.evaluate('window._linkState()')
        say('s%02X ALL places %d of %d rooms  STAGE tab %s names %d  errors %s' % (s, ls['places'], len(dumps), st2['tab'], st2['names'], errs[:3]))
        ctx.close()
        b.close()
