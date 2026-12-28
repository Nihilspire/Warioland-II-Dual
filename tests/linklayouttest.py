"""0.23's Link page layout and the launcher's SIGNED CARDS page, checked by where every word lands.

The page logs each text it draws (window._textLog). For all 51 stages x MAP / STAGE / ROUTES, OPTIONS (slots used and empty,
armed, back button, Link's settings row) and the report card, at six page shapes and LINK BUTTONS 100 / 150 / 200: no word
over another, none outside the page, none past its button, STAGE's parts fit (over 0). Then the cards' way from the Link page
to the launcher (old w2.cards moved into the app once, a new one added), and SIGNED CARDS at five screens.
Pictures (game art) go to $WL2_WORK/layout.

    python3 tests/linklayouttest.py"""
import base64, json, os, sys
from concurrent.futures import ProcessPoolExecutor
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + '/tests')
OUT = WORK + '/layout'; os.makedirs(OUT, exist_ok=True)
SHAPES = {'duo': (640, 480), 'thor': (620, 540), 'wide': (854, 480), 'square': (480, 480), 'tall': (480, 854), 'strip': (1280, 400)}

CHECK = r"""
window.__look = function (what) {
  window._textLog = []; window._redraw(); var T = window._textLog, s = window._linkState(), bad = []; window._textLog = null;
  T = T.filter(function (t) { return t[0].trim(); });
  T.forEach(function (t, i) {
    if (t[1] < 0 || t[2] < 0 || t[1] + t[3] > s.W + 0.5 || t[2] + t[4] > s.H) bad.push('outside: ' + t[0]);
    for (var j = 0; j < i; j++) { var u = T[j];
      if (t[1] < u[1] + u[3] && u[1] < t[1] + t[3] && t[2] < u[2] + u[4] && u[2] < t[2] + t[4]) bad.push('over: ' + t[0] + ' / ' + u[0]); }
    s.buttons.forEach(function (b) { if (b[0] === 'map' || b[0] === 'sign' || b[0] === 'cardsmall') return;
      var cx = t[1] + t[3] / 2, cy = t[2] + t[4] / 2, inside = cx > b[1] && cx < b[1] + b[3] && cy > b[2] && cy < b[2] + b[4];
      if (inside ? t[1] < b[1] || t[1] + t[3] > b[1] + b[3] : t[1] < b[1] + b[3] - 1 && b[1] + 1 < t[1] + t[3] && t[2] < b[2] + b[4] - 3 && b[2] + 3 < t[2] + t[4]) bad.push('button ' + b[0] + ': ' + t[0]); });
  });
  if (s.over) bad.push('too tall by ' + s.over);
  return bad.map(function (b) { return what + ' ' + b; });
};
"""


def mock(buttons, notes=False, ra=False, panel=False, thumb='', store=None):
    import linkfont
    rom = open(WORK + '/wl2.gbc', 'rb').read(); d = open(WORK + '/corpus/s01_04.bin', 'rb').read()
    font = base64.b64encode(linkfont.build(open(WORK + '/extract/card.bin', 'rb').read())).decode()
    return """
var romBin = atob('%s'), D = atob('%s'), mem = new Uint8Array(D.length); for (var i = 0; i < D.length; i++) mem[i] = D.charCodeAt(i);
window.mem = mem; window.__opt = %s; window.__cards = __opt.store; window.__empty = false;
window.Native = { dual: function () { return !__opt.ra; }, running: function () { return true; }, version: function () { return '0.23'; },
  mem: function (spec) { var out = ''; spec.split(',').forEach(function (p) { var q = p.split(':'), k = '', b = 0;
      if (/^[wvs][0-7]$/.test(q[0])) { k = q[0][0]; b = +q[0][1]; q = q.slice(1); }
      var ad = parseInt(q[0], 16), n = q[1] ? +q[1] : 1;
      for (var j = 0; j < n; j++) { var a = (ad + j) & 0xFFFF; out += ('0' + ((k === 'w' ? mem[0x10000 + b * 0x1000 + (a & 0xFFF)] : mem[a]) | 0).toString(16)).slice(-2); } }); return out; },
  level: function () { return ''; }, video: function () { return ''; }, title: function () { return ''; }, font: function () { return '%s'; },
  rom: function (o, n) { return o + n <= romBin.length ? btoa(romBin.substr(o, n)) : ''; },
  slots: function () { var t = Date.now(); return JSON.stringify([1, 2, 3, 4].map(function (n) { return { n: n, time: __empty ? 0 : [0, t, t - 864e5, new Date(2026, 8, 28, 22, 48).getTime(), t][n] }; })); },
  thumb: function () { return '%s'; }, overlay: function () { return false; }, panelOn: function () { return __opt.panel; }, panel: function () {}, panelCompact: function () {},
  buttons: function () { return __opt.buttons; }, routeNotes: function () { return __opt.notes; }, setRouteNotes: function () {}, setButtons: function () {}, devUsed: function () { return true; },
  ff: function () { return false; }, menu: function () {}, close: function () {} };
if (__opt.ra) Native.ra = {}, Native.raStatus = function () { return {}; };
else if (__opt.store !== null) { Native.cards = function () { return __cards; }; Native.saveCards = function (j) { __cards = j; }; }
""" % (base64.b64encode(rom).decode(), base64.b64encode(d[:0x1C080]).decode(),
       json.dumps(dict(buttons=buttons, notes=notes, ra=ra, panel=panel, store=store)), font, thumb) + CHECK


def link(job):
    from playwright.sync_api import sync_playwright
    shape, buttons = job; w, h = SHAPES[shape]; bad = []; n = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        for notes in (False, True):
            pg = b.new_page(viewport={'width': w, 'height': h}); pg.on('pageerror', lambda e: bad.append('page error ' + str(e)))
            pg.add_init_script(mock(buttons, notes, store='')); pg.goto(f'file://{ROOT}/app/assets/link/index.html'); pg.wait_for_timeout(500)
            r = pg.evaluate("""async (notes) => { var bad = [], n = 0, wait = ms => new Promise(r => setTimeout(r, ms));
              for (var s = 0; s <= 0x32; s++) { mem[0xD510] = s; mem[0xD50B] = 9; mem[0xD50C] = mem[0xD50D] = 0x99; mem[0xD50E] = 9; mem[0xD50F] = 0x99; await wait(230);
                for (var t of ['map', 'stage', 'options']) { _tab(t); bad = bad.concat(__look(s + ' ' + t)); n++; }
                if (notes && s < 50) { _tab('stage'); _stageView('routes'); bad = bad.concat(__look(s + ' routes')); n++; _stageView('main'); } }
              return [bad, n]; }""", notes)
            bad += [f'notes {notes}: ' + x for x in r[0]]; n += r[1]
            for s, t in ((1, 'map'), (4, 'stage'), (1, 'options')):
                pg.evaluate(f"mem[0xD510] = {s}; _tab('{t}')"); pg.wait_for_timeout(250); pg.screenshot(path=f'{OUT}/{shape}_{buttons}_{t}{"_notes" if notes else ""}.png')
            pg.evaluate("mem[0xD510] = 4; _tab('stage'); _stageView('routes')"); pg.wait_for_timeout(250)
            if notes: pg.screenshot(path=f'{OUT}/{shape}_{buttons}_routes.png')
            pg.evaluate("_stageView('main'); mem[0xD510] = 0x32"); pg.wait_for_timeout(250)
            pg.screenshot(path=f'{OUT}/{shape}_{buttons}_ta.png')
            for e in (0x18, 0x1D, 0x27, 0x2C, 0x31):
                pg.evaluate(f'_openCard({e})'); bad += pg.evaluate(f"__look('card {e}')"); n += 1
            pg.screenshot(path=f'{OUT}/{shape}_{buttons}_card.png'); pg.close()
        for ra, panel, empty in ((False, True, False), (False, False, True), (True, False, False), (True, False, True)):
            pg = b.new_page(viewport={'width': w, 'height': h}); pg.on('pageerror', lambda e: bad.append('page error ' + str(e)))
            pg.add_init_script(mock(buttons, True, ra, panel)); pg.goto(f'file://{ROOT}/app/assets/link/index.html'); pg.wait_for_timeout(500)
            name = f'options ra {ra} panel {panel} empty {empty}'
            pg.evaluate(f"__empty = {str(empty).lower()}; mem[0xD510] = 1; _tab('options')"); pg.wait_for_timeout(1300)
            bad += pg.evaluate('n => __look(n)', name); n += 1
            pg.screenshot(path=f'{OUT}/{shape}_{buttons}_options_ra{int(ra)}_panel{int(panel)}_empty{int(empty)}.png')
            if not empty:                                   # LOAD armed: the button and the warning
                ls = pg.evaluate('_linkState()'); bx = {q[0]: q[1:] for q in ls['buttons']}['load3']
                pg.mouse.click((bx[0] + bx[2] / 2) * w / ls['W'], (bx[1] + bx[3] / 2) * h / ls['H']); pg.wait_for_timeout(100)
                if pg.evaluate("_linkState().buttons.some(function (b) { return b[0] === 'pause'; })"): bad.append(name + ': LOAD did not arm')
                bad += pg.evaluate('n => __look(n)', name + ' armed'); n += 1
                pg.screenshot(path=f'{OUT}/{shape}_{buttons}_armed_ra{int(ra)}.png')
            pg.close()
        b.close()
    return shape, buttons, n, bad


SIG = """(function () { var c = document.createElement('canvas'); c.width = %d; c.height = %d; var x = c.getContext('2d'); x.strokeStyle = '#301828'; x.beginPath();
  for (var i = 0; i < 30; i++) x.lineTo(i * c.width / 30, c.height * (0.5 + 0.45 * Math.sin(i * 1.3))); x.stroke(); return c.toDataURL('image/png'); })()"""


def menu():
    """The launcher's page: none, one and three cards (one of them old: no story name), pad and taps."""
    from playwright.sync_api import sync_playwright
    import linkfont
    font = base64.b64encode(linkfont.build(open(WORK + '/extract/card.bin', 'rb').read())).decode(); bad = []; n = 0
    def ck(c, m):
        nonlocal n
        n += 1
        if not c: bad.append(m)
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); s1, s2 = pg.evaluate(SIG % (250, 80)), pg.evaluate(SIG % (120, 40)); pg.close()
        base = dict(clock='21:07', stages=50, treasures=50, pieces=50, endings=5, bank=99999, done=100, dev=False)
        C3 = [dict(base, date='2026-12-01', ending=None, sig=s2, dev=True), dict(base, date='2026-12-02', ending=0x18, sig=s2), dict(base, date='2026-12-22', ending=0x31, sig=s1, story='The Really Final Syrup Castle Story')]
        for (w, h) in ((1920, 1080), (960, 640), (1240, 1080), (1080, 1920), (1080, 1080)):
            for cards in ([], C3[:1], C3):
                pg = b.new_page(viewport={'width': w, 'height': h}); pg.on('pageerror', lambda e: bad.append('menu page error ' + str(e))); nm = f'menu {w}x{h} {len(cards)}'
                pg.add_init_script("window.Host = { info: function () { return JSON.stringify({ version: '0.23', mode: 'launcher', rom: { present: true, ok: true }, auto: true, settings: { music: false }, slots: [], screens: {}, ra: { on: false } }); }, font: function () { return '%s'; }, binds: function () { return '[]'; }, set: function () {}, cards: function () { return __c; }, deleteCard: function (i, s) { var a = JSON.parse(__c); if (!a[i] || a[i].sig !== s) return false; a.splice(i, 1); __c = JSON.stringify(a); return true; } }; window.__c = %s;" % (font, json.dumps(json.dumps(cards) if cards else '')))
                pg.goto(f'file://{ROOT}/app/assets/menu/index.html'); pg.wait_for_timeout(300)
                for _ in range(10):
                    if pg.evaluate('_menuRows()')['rows'][pg.evaluate('_menuRows()')['sel']] == 'SETTINGS': break
                    pg.evaluate("pad('down')")
                pg.evaluate("pad('ok')"); R = pg.evaluate('_menuRows()'); ck('SIGNED CARDS' in R['rows'], nm + ' no row')
                if len(cards) == 3: pg.screenshot(path=f'{OUT}/menu_{w}x{h}_settings.png')
                for _ in range(R['rows'].index('SIGNED CARDS')): pg.evaluate("pad('down')")
                pg.evaluate("pad('ok')"); pg.wait_for_timeout(300); S = pg.evaluate('_menuState()'); ids = [q[0] for q in S['buttons']]
                ck(S['page'] == 'cards' and S['cards'] == len(cards), nm + ' page ' + str(S)[:90])
                ck(('older' in ids) == (len(cards) > 1) and 'back' in ids, nm + ' buttons ' + str(ids))
                ck(all(q[1] >= 0 and q[2] >= 0 and q[1] + q[3] <= S['W'] and q[2] + q[4] <= S['H'] for q in S['buttons']), nm + ' button outside')
                pg.screenshot(path=f'{OUT}/menu_{w}x{h}_{len(cards)}.png')
                if len(cards) == 3:
                    pg.evaluate("pad('right')"); ck(pg.evaluate('_menuState().card') == 1, nm + ' right'); pg.wait_for_timeout(200); pg.screenshot(path=f'{OUT}/menu_{w}x{h}_old.png')
                    pg.evaluate("pad('left')"); pg.evaluate("pad('left')"); ck(pg.evaluate('_menuState().card') == 2, nm + ' left wraps')
                    q = [q for q in S['buttons'] if q[0] == 'older'][0]; box = pg.evaluate("(function () { var r = document.getElementById('c').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
                    pg.mouse.click(box[0] + (q[1] + q[3] / 2) * box[2] / S['W'], box[1] + (q[2] + q[4] / 2) * box[3] / S['H']); ck(pg.evaluate('_menuState().card') == 0, nm + ' tap')
                if len(cards) == 3:                         # DELETE: a double tap and a held button don't answer SURE?, B only disarms
                    st = lambda: pg.evaluate('_menuState()')
                    left = lambda: [c['date'] for c in json.loads(pg.evaluate('__c'))]
                    pg.evaluate("pad('right'); pad('down'); pad('ok')"); ck(st()['sure'], nm + ' DELETE asks'); pg.wait_for_timeout(120); pg.screenshot(path=f'{OUT}/menu_{w}x{h}_sure.png')
                    pg.evaluate("pad('ok')"); ck(st()['cards'] == 3 and st()['sure'], nm + ' double tap deleted')
                    for _ in range(8): pg.wait_for_timeout(80); pg.evaluate("pad('ok')")
                    ck(st()['cards'] == 3, nm + ' held button deleted'); pg.evaluate("pad('back')"); ck(st()['page'] == 'cards' and not st()['sure'], nm + ' B disarms')
                    pg.wait_for_timeout(450); pg.evaluate("pad('ok')"); pg.wait_for_timeout(450); pg.evaluate("pad('ok')")
                    ck(left() == ['2026-12-01', '2026-12-22'] and st()['cards'] == 2, nm + ' deleted the wrong one: ' + str(left()))
                    for _ in range(2):
                        q = [q for q in st()['buttons'] if q[0] == 'delete'][0]
                        for _ in range(2): pg.wait_for_timeout(450); pg.mouse.click(box[0] + (q[1] + q[3] / 2) * box[2] / S['W'], box[1] + (q[2] + q[4] / 2) * box[3] / S['H'])
                    ck(left() == [] and 'delete' not in [q[0] for q in st()['buttons']], nm + ' all deleted by touch ' + str(left()))
                pg.evaluate("pad('back')"); ck(pg.evaluate('_menuState().page') == 'settings', nm + ' back'); pg.close()
        # the way there: cards kept in the page before 0.23 go to the app once; one signed now is added; an empty list stays empty
        old = [dict(base, date='2026-12-02', ending=0x18, sig=s2)]
        for store, want0 in (('', 1), ('[]', 0), (json.dumps(old * 2), 2)):
            pg = b.new_page(viewport={'width': 640, 'height': 480}); pg.add_init_script(mock(100, store=store)); pg.add_init_script("localStorage.setItem('w2.cards', %s)" % json.dumps(json.dumps(old)))
            pg.goto(f'file://{ROOT}/app/assets/link/index.html'); pg.wait_for_timeout(500); got = json.loads(pg.evaluate('__cards') or '[]'); ck(len(got) == want0, f'moved {len(got)} want {want0}')
            pg.evaluate('_openCard(0x18)'); pg.wait_for_timeout(100); x, y, w, h = {q[0]: q[1:] for q in pg.evaluate('_linkState().buttons')}['sign']
            pg.mouse.move((x + 40) * 2, (y + 20) * 2); pg.mouse.down(); pg.mouse.move((x + 90) * 2, (y + 50) * 2, steps=5); pg.mouse.up()
            x, y, w, h = {q[0]: q[1:] for q in pg.evaluate('_linkState().buttons')}['cardsave']; pg.mouse.click((x + w / 2) * 2, (y + h / 2) * 2); pg.wait_for_timeout(100)
            got = json.loads(pg.evaluate('__cards')); ck(len(got) == want0 + 1 and got[-1]['sig'].startswith('data:image/png') and bool(got[-1].get('story')), f'signed: {len(got)}')
            ck('report' not in [q[0] for q in pg.evaluate("_closeCard(), _tab('stage'), _linkState().buttons")], 'STAGE still has REPORT CARD'); pg.close()
        b.close()
    return 'menu', '', n, bad


if __name__ == '__main__':
    with ProcessPoolExecutor(7) as ex:
        fs = [ex.submit(menu)] + [ex.submit(link, (s, b)) for s in SHAPES for b in (100, 150, 200)]
        tot = nb = 0
        for f in fs:
            s, b, n, bad = f.result(); tot += n; nb += len(bad)
            print(s, b, n, 'looked at,', len(bad), 'bad'); [print('   ', x) for x in bad[:6]]
    print(f'{tot} pages, {nb} bad; pictures in {OUT}'); sys.exit(1 if nb else 0)
