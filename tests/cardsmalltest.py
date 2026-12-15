"""0.21: the signed report card, small, in SINGLE SCREEN (the user: "after signing in single screen mode, only the
signature and time and date are shown, leaving the majority of the game screen visible").

The Link page in headless Chromium as MainActivity's slide-in panel: a mock Native with panelOn() true that records
panelCompact(on), and the page's size set to the panel's as DualLayout sets it (PanelGeom: full 4:3 at the screen's
height; small 4:3 at 30% of it). Signs and SAVEs the card, then checks: the page asks for the small box; the small box
holds no buttons but one tap (back to the full card); the full card comes back; shutting the panel shuts the card; the
same with no panel (a second screen) stays full size. Then a picture of the whole screen per size, the game's picture
(a corpus frame, 160 x 144 scaled to the height as the credits are) with the box at the right edge, to see how much of
the game stays in view. Pictures (game art) go to $WL2_WORK/cardsmall.

    python3 tests/cardsmalltest.py [DUMP]"""
import base64, json, os, subprocess, sys
from playwright.sync_api import sync_playwright
from PIL import Image

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import linkfont
OUT = WORK + '/cardsmall'
os.makedirs(OUT, exist_ok=True)
DUMP = sys.argv[1] if len(sys.argv) > 1 else WORK + '/corpus/s00_02.bin'
rom = open(WORK + '/wl2.gbc', 'rb').read()
dump = open(DUMP, 'rb').read()
FONT = base64.b64encode(linkfont.build(open(WORK + '/extract/card.bin', 'rb').read())).decode()
ok = bad = 0


def check(what, c):
    global ok, bad
    ok += c; bad += not c
    print(('ok   ' if c else 'FAIL ') + what)


# PanelGeom, as the app sizes the panel
def full(W, H): return min(round(H * 4 / 3), W * 3 // 4 if W > H else W * 7 // 8), H
def small(W, H):
    ch = min(round(H * 0.3), round(W / 3 * 3 / 4)); return round(ch * 4 / 3), ch


def mock(panel):
    return """
var romBin = atob('%s'), D = atob('%s'), mem = new Uint8Array(D.length);
for (var i = 0; i < D.length; i++) mem[i] = D.charCodeAt(i);
window.__calls = [];
window.Native = { dual: function () { return true; }, running: function () { return true; }, version: function () { return '0.21'; },
  mem: function (spec) { var out = ''; spec.split(',').forEach(function (p) { var q = p.split(':'), k = '', bank = 0;
      if (/^[wvs][0-7]$/.test(q[0])) { k = q[0][0]; bank = +q[0][1]; q = q.slice(1); }
      var ad = parseInt(q[0], 16), n = q[1] ? +q[1] : 1;
      for (var j = 0; j < n; j++) { var a = (ad + j) & 0xFFFF, v;
        if (k === 'w') v = mem[0x10000 + bank * 0x1000 + (a & 0xFFF)];
        else if (k === 'v') v = mem[0x18000 + bank * 0x2000 + (a - 0x8000)];
        else if (k === 's') v = mem[0x1C080 + bank * 0x2000 + ((a - 0xA000) & 0x1FFF)];
        else v = mem[a];
        out += ('0' + (v | 0).toString(16)).slice(-2); } }); return out; },
  level: function () { return ''; }, video: function () { return ''; }, title: function () { return ''; },
  font: function () { return '%s'; }, rom: function (off, len) { return off + len <= romBin.length ? btoa(romBin.substr(off, len)) : ''; },
  slots: function () { return '[]'; }, thumb: function () { return ''; },
  overlay: function () { return false; }, panelOn: function () { return %s; }, panel: function (o) { __calls.push('panel ' + o); },
  panelCompact: function (o) { __calls.push('compact ' + o); },
  buttons: function () { return 100; }, routeNotes: function () { return false; }, devUsed: function () { return false; },
  ff: function () { return false; }, menu: function () {}, close: function () {} };
""" % (base64.b64encode(rom).decode(), base64.b64encode(dump[:0x1C080 + 0x8000]).decode(), FONT, 'true' if panel else 'false')


def state(pg): return pg.evaluate('window._linkState()')


def buttons(pg):
    ls = state(pg); return {b[0]: b[1:] for b in ls['buttons']}, ls


def click(pg, vw, vh, name):
    bx, ls = buttons(pg)
    x, y, w, h = bx[name]; pg.mouse.click((x + w / 2) * vw / ls['W'], (y + h / 2) * vh / ls['H']); pg.wait_for_timeout(250)


def sign_and_save(pg, vw, vh):
    pg.evaluate('_openCard(24)'); pg.wait_for_timeout(300)
    bx, ls = buttons(pg); sx, sy = vw / ls['W'], vh / ls['H']
    x, y, w, h = bx['sign']
    pts = [(x + w * (0.12 + 0.05 * k), y + h * (0.5 + 0.32 * ((-1) ** k) * (0.5 if k % 3 else 1))) for k in range(16)]
    pg.mouse.move(pts[0][0] * sx, pts[0][1] * sy); pg.mouse.down()
    for (px, py) in pts[1:]: pg.mouse.move(px * sx, py * sy, steps=4)
    pg.mouse.up(); pg.wait_for_timeout(150)
    click(pg, vw, vh, 'cardsave')


def game_picture():
    """The corpus state's frame from the driver, 160 x 144 (the credits stay 160 wide)."""
    st = DUMP[:-4] + '.st'
    shot = OUT + '/game.png'
    if os.path.exists(st):
        drv = os.path.expanduser('~/.cache/wl2-dual-build/out/host/drive')
        subprocess.run([drv, WORK + '/wl2.gbc', '-'], input=('load %s\nrun 2\nshot %s\n' % (st, shot)).encode(), capture_output=True)
    return Image.open(shot).convert('RGB') if os.path.exists(shot) else Image.new('RGB', (160, 144), (90, 90, 90))


with sync_playwright() as p:
    b = p.chromium.launch()
    game = game_picture()
    for SW, SH, name in ((1920, 1080, '16x9'), (960, 640, '3x2_one35'), (1280, 960, '4x3')):
        fw, fh = full(SW, SH); cw, ch = small(SW, SH)
        k = 0.5                                                 # the browser's viewport at half the device's pixels
        pg = b.new_page(viewport={'width': round(fw * k), 'height': round(fh * k)}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script(mock(True))
        pg.goto(f'file://{ROOT}/app/assets/link/index.html'); pg.wait_for_timeout(700)
        sign_and_save(pg, round(fw * k), round(fh * k))
        calls = pg.evaluate('__calls'); ls = state(pg)
        check('%s: SAVE asks for the small box (%s)' % (name, calls), calls[-1:] == ['compact true'] and ls['compact'] and ls['cards'] == 1)
        pg.set_viewport_size({'width': round(cw * k), 'height': round(ch * k)}); pg.wait_for_timeout(300)   # DualLayout's new size
        bx, ls = buttons(pg)
        check('%s: small box %dx%d px: the page is %dx%d, one tap and nothing else (%s)' % (name, cw, ch, ls['W'], ls['H'], list(bx)),
              list(bx) == ['cardsmall'])
        pg.screenshot(path=f'{OUT}/{name}_small.png')
        # the whole screen: the game's picture scaled to the height (as the credits are), the box at the right edge
        scr = Image.new('RGB', (SW, SH), (46, 29, 34))
        gw = round(SH * 160 / 144); scr.paste(game.resize((gw, SH), Image.NEAREST), ((SW - gw) // 2, 0))
        box = Image.open(f'{OUT}/{name}_small.png').resize((cw, ch), Image.NEAREST)
        scr.paste(box, (SW - cw, (SH - ch) // 2))
        over = max(0, (SW - cw) - (SW - gw) // 2 - gw) * -1
        covered = max(0, ((SW - gw) // 2 + gw) - (SW - cw)) * ch / (gw * SH)
        scr.save(f'{OUT}/{name}_screen.png')
        check('%s: the box covers %.1f%% of the game\'s picture (full panel: %.0f%%)' % (name, covered * 100,
              max(0, ((SW - gw) // 2 + gw) - (SW - fw)) * 100 / gw), covered < 0.15)
        click(pg, round(cw * k), round(ch * k), 'cardsmall')
        calls = pg.evaluate('__calls')
        check('%s: a tap on the box asks for the full card again' % name, calls[-1:] == ['compact false'] and not state(pg)['compact'])
        pg.set_viewport_size({'width': round(fw * k), 'height': round(fh * k)}); pg.wait_for_timeout(300)
        bx, ls = buttons(pg)
        check('%s: the full card is back, saved, with CLOSE (%s)' % (name, list(bx)), ls['card'] and 'cardclose' in bx and 'cardsave' not in bx)
        pg.screenshot(path=f'{OUT}/{name}_full_again.png')
        check('%s: no page errors %s' % (name, errs), not errs)
        pg.close()

    # shutting the panel while the card is small shuts the card
    pg = b.new_page(viewport={'width': 720, 'height': 540}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script(mock(True))
    pg.goto(f'file://{ROOT}/app/assets/link/index.html'); pg.wait_for_timeout(700)
    sign_and_save(pg, 720, 540)
    pg.evaluate('onPanelShut()'); pg.wait_for_timeout(200)
    ls = state(pg)
    check('the panel shut while small: the card is shut, the page back to normal', not ls['card'] and not ls['compact'])
    pg.close()
    # a second screen (no panel): SAVE keeps the full card
    pg = b.new_page(viewport={'width': 640, 'height': 480}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script(mock(False))
    pg.goto(f'file://{ROOT}/app/assets/link/index.html'); pg.wait_for_timeout(700)
    sign_and_save(pg, 640, 480)
    ls = state(pg); calls = pg.evaluate('__calls')
    check('second screen: SAVE keeps the full card (%s)' % calls, ls['card'] and not ls['compact'] and 'compact true' not in calls)
    check('second screen: no page errors %s' % errs, not errs)
    b.close()
print('%d ok, %d failed; pictures in %s' % (ok, bad, OUT))
sys.exit(1 if bad else 0)
