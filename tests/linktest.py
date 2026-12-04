"""Renders the Wario Land 2 Link page in headless Chromium with a mock Native fed from a driver dump
(dump layout: CPU $0000-$FFFF | WRAM banks 0-7 | VRAM 0x4000 | BG pal 64 | OBJ pal 64 | SRAM 0x8000).

  python3 tests/linktest.py DUMP OUTPREFIX [--size 640x480] [--tabs map,stage,options] [--tap x,y] [--eval JS] [--buttons 100]
                            [--quiet]   (the quiet screen: the dump's mode set to the title's)
                            [--zoom 1|2|0]   (the map at x1, x1/2 or ALL)   [--then DUMP2 ...]   (the game moves on)

Needs the first-start capture in $WL2_WORK/extract (title.bin, card.bin: drive 'extract DIR'). Pictures hold game art (the
font, the title, the map's colours): keep them in the work folder. Prints page errors and window._linkState()."""
import base64, sys, json, argparse, os
from playwright.sync_api import sync_playwright

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('dump'); ap.add_argument('out'); ap.add_argument('--size', default='640x480')
ap.add_argument('--tabs', default='map,stage,options'); ap.add_argument('--tap', action='append', default=[])
ap.add_argument('--eval', action='append', default=[]); ap.add_argument('--buttons', default='100')
ap.add_argument('--overlay', action='store_true'); ap.add_argument('--wait', type=int, default=900)
ap.add_argument('--quiet', action='store_true', help='mode $C6F1 = 0 (title): the quiet screen with the logo')
ap.add_argument('--zoom', type=int, default=None, help='the map\'s size: 1 x1, 2 x1/2, 0 ALL')
ap.add_argument('--then', action='append', default=[], help='after the wait, the game moves on to this dump (and waits again)')
ap.add_argument('--font-late', action='store_true', help='Native.font() is empty for the first second, as on a first start')
ap.add_argument('--reveal', action='store_true', help="the MAP's ? on for every stage (treasure door and secret exit shown)")
ap.add_argument('--pre', action='append', default=[], help='JS run after the wait, before the picture (e.g. _openCard(24))')
ap.add_argument('--notes', action='store_true', help='SETTINGS > GAMEPLAY > ALT ROUTE NOTES on (N.routeNotes())')
ap.add_argument('--sign', action='store_true', help='on the report card: write a signature with the pointer, then SAVE')
a = ap.parse_args()
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
dump = bytearray(open(a.dump, 'rb').read())
if a.quiet:
    dump[0xC6F1] = 0
dump = bytes(dump)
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
    """RomGfx.buildFont, with the marks the app draws in (. ? / and the rest), as the device has it (tests/linkfont.py)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import linkfont
    return linkfont.build(v)


def video(d):
    """Native.video(): VRAM 0x4000 | BG pal | OBJ pal | OAM | LCDC SCY SCX WY WX | 64 colours RGB888 (plain, no LCD look)."""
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


lvl = levelmap(dump)
W, H = map(int, a.size.split('x'))
mock = """
var romBin = atob('%s'), D = atob('%s'), mem = new Uint8Array(D.length);
for (var i = 0; i < D.length; i++) mem[i] = D.charCodeAt(i);
var V = '%s', LEVEL = '%s', FONT = '%s', TITLE = '%s', OVERLAY = %s, FONTLATE = %s, T0 = Date.now();
window.__ff = false; window.__calls = [];
window.__poke = function (a, v) { mem[a] = v; };
window.__swap = function (d, v, l) { var s = atob(d); mem = new Uint8Array(s.length); for (var i = 0; i < s.length; i++) mem[i] = s.charCodeAt(i); V = v; LEVEL = l; };
window.Native = { dual: function () { return true; }, running: function () { return true; }, version: function () { return '0.1'; },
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
  font: function () { return FONTLATE && Date.now() - T0 < 1000 ? '' : FONT; },
  rom: function (off, len) { return off + len <= romBin.length ? btoa(romBin.substr(off, len)) : ''; },
  slots: function () { return JSON.stringify([{n:1,time:Date.now()},{n:2,time:0},{n:3,time:Date.now()-5e6},{n:4,time:0}]); },
  thumb: function () { return ''; }, saveSlot: function (n) { __calls.push('save' + n); return true; }, loadSlot: function (n) { __calls.push('load' + n); return true; },
  overlay: function () { return OVERLAY; }, panelOn: function () { return false; }, panel: function (o) { __calls.push('panel' + o); },
  buttons: function () { return %s; }, routeNotes: function () { return %s; },
  ff: function (m) { if (m === 0) __ff = false; else if (m === 1) __ff = true; else if (m === 2) __ff = !__ff; return __ff; },
  menu: function () { __calls.push('menu'); }, close: function () { __calls.push('close'); } };
""" % (base64.b64encode(rom).decode(), base64.b64encode(dump[:0x1C080 + 0x8000]).decode(), video(dump),
       base64.b64encode(lvl).decode(), base64.b64encode(font(card)).decode(), base64.b64encode(title).decode(),
       'true' if a.overlay else 'false', 'true' if a.font_late else 'false', int(a.buttons), 'true' if a.notes else 'false')
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': W, 'height': H}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    pg.add_init_script(mock)
    if a.zoom is not None:
        pg.add_init_script("try { localStorage.setItem('w2.mapZoom', '%d'); } catch (e) {}" % a.zoom)
    if a.reveal:
        pg.add_init_script("try { localStorage.setItem('w2.reveal', JSON.stringify(%s)); } catch (e) {}" % json.dumps({str(i): 1 for i in range(51)}))
    for t in a.tabs.split(','):
        pg.add_init_script("try { localStorage.setItem('w2.tab', JSON.stringify(%s)); } catch (e) {}" % json.dumps(t))
        pg.goto(f'file://{ROOT}/app/assets/link/index.html'); pg.wait_for_timeout(a.wait)
        for nd in a.then:                            # the game moves on: another dump (another room, say)
            d2 = open(nd, 'rb').read()
            pg.evaluate('([d, v, l]) => __swap(d, v, l)', [base64.b64encode(d2[:0x1C080 + 0x8000]).decode(), video(d2),
                                                          base64.b64encode(levelmap(d2)).decode()])
            pg.wait_for_timeout(a.wait)
        for js in a.pre:
            pg.evaluate(js); pg.wait_for_timeout(300)
        if a.sign:                                     # a pointer signature in the card's box, then SAVE
            ls = pg.evaluate('window._linkState()'); sx = W / ls['W']; sy = H / ls['H']
            bx = {b[0]: b[1:] for b in ls['buttons']}
            if 'sign' in bx:
                x, y, w, h = bx['sign']
                pts = [(x + w * f, y + h * (0.5 + 0.3 * ((-1) ** i) * (0.5 if i % 3 else 1))) for i, f in enumerate([0.1 + 0.05 * k for k in range(15)])]
                pg.mouse.move(pts[0][0] * sx, pts[0][1] * sy); pg.mouse.down()
                for (px, py) in pts[1:]:
                    pg.mouse.move(px * sx, py * sy, steps=4)
                pg.mouse.up(); pg.wait_for_timeout(200)
                pg.screenshot(path=f'{a.out}_{t}_signed.png')
                ls = pg.evaluate('window._linkState()'); bx = {b[0]: b[1:] for b in ls['buttons']}
                if 'cardsave' in bx:
                    x, y, w, h = bx['cardsave']; pg.mouse.click((x + w / 2) * sx, (y + h / 2) * sy); pg.wait_for_timeout(300)
                print('sign: saved cards', pg.evaluate('window._linkState().cards'))
        pg.screenshot(path=f'{a.out}_{t}.png')
        for xy in a.tap:
            x, y = map(int, xy.split(',')); pg.mouse.click(x, y); pg.wait_for_timeout(250)
        if a.tap:
            pg.screenshot(path=f'{a.out}_{t}_tapped.png')
            print('calls', pg.evaluate('window.__calls'))
        print(t, json.dumps(pg.evaluate('window._linkState()'))[:400])
    for js in a.eval:
        print('eval', js, '->', pg.evaluate(js))
    print('errors', errs)
    b.close()
