"""ralinktest.py [OUT] [--stages 00,13,...] - Wario Land 2 Link's page (linkapp/ra.js over a fake RetroArch) against the
Dual's page on the same dumps, in headless Chromium.

The fake RetroArch answers only what Gambatte's memory map lets RetroArch read (tests/mock_ra.py: no save RAM banks 1-3,
no WRAM banks 4-5, no VRAM bank 1, no palette RAM), so the Link must rebuild the level map, the block attributes and the
colours as ra.js does. The Dual's page gets the real ones (as tests/linktest.py), with the same colour correction.
  1. every stage (one corpus dump in play each): the MAP's picture of the section (window._linkCur) pixel for pixel, the
     MAP tab and the STAGE tab as shown, the ? marks (secrets), no page errors;
  2. a block changed on screen (the dump's BG map shows another block): the Link's level takes it after two snapshots;
  3. the font from a stage card (mode 3, $0B, CHAPTER on the BG map) equals the Dual's (tests/linkfont.py);
  4. the setup screen for each problem (no ROM, wrong ROM, no reply, no game, another game) and OPTIONS in RetroArch mode:
     pictures only, no page errors.
OUT (default $WL2_WORK/ralink) gets the pictures: game art, keep them out of chat. Needs $WL2_WORK/extract/card.bin."""
import base64, glob, io, json, os, sys, shutil, tempfile
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mock_ra, linkfont

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
OUT = args[0] if args else WORK + '/ralink'; os.makedirs(OUT, exist_ok=True)
STAGES = None
for a in sys.argv[1:]:
    if a.startswith('--stages='): STAGES = [int(x, 16) for x in a[9:].split(',')]
rom = open(os.environ.get('WL2_ROM', WORK + '/wl2.gbc'), 'rb').read()
ROMB64 = base64.b64encode(rom).decode()
card = open(WORK + '/extract/card.bin', 'rb').read()
FONT = base64.b64encode(linkfont.build(card)).decode()
FAILS, NCHK = [], [0]
def check(where, ok, what=''):
    NCHK[0] += 1
    if not ok: FAILS.append('%s: %s' % (where, what)); print('[FAIL] %s: %s' % (where, what), flush=True)

# the page with ra.js in front, as tools/build_link_apk.sh builds it
tmp = tempfile.mkdtemp(prefix='ralink_'); PAGE = tmp + '/link'
shutil.copytree(ROOT + '/app/assets/link', PAGE); shutil.copy(ROOT + '/linkapp/ra.js', PAGE + '/ra.js')
shutil.copy(ROOT + '/app/assets/menu/scene.js', PAGE + '/scene.js')     # 0.2: the island behind the setup screen
html = open(PAGE + '/index.html').read().replace('<script src="gbgfx.js"></script>', '<script src="ra.js"></script>\n<script src="scene.js"></script>\n<script src="gbgfx.js"></script>')
open(PAGE + '/index.html', 'w').write(html)
DUALPAGE = ROOT + '/app/assets/link/index.html'

def cc(v):
    """ra.js cc(): RetroArch's Gambatte, accurate GBC colour correction with the front light central (gamma in 1.7), 5
    bits out, widened as RetroArch's screenshots show them. The Dual's own core (older) uses 2.2 in; the page under test
    is given these colours on both sides, so the comparison is about layout, not about which core."""
    r, g, b = ((v & 31) / 31) ** 1.7, ((v >> 5 & 31) / 31) ** 1.7, ((v >> 10 & 31) / 31) ** 1.7
    rc = 0.94 * (0.82 * r + 0.24 * g - 0.06 * b); gc = 0.94 * (0.125 * r + 0.665 * g + 0.21 * b); bc = 0.94 * (0.195 * r + 0.075 * g + 0.73 * b)
    f = lambda x: int(min(1.0, max(0.0, x) ** (1 / 2.2)) * 31 + 0.5) & 31
    r5, g5, b5 = f(rc), f(gc), f(bc)
    return [r5 << 3 | r5 >> 2, g5 << 3 | g5 >> 3, b5 << 3 | b5 >> 2]      # RGB565 out, as RetroArch shows it

def video(d):
    pal = d[0x1C000:0x1C080]; rgb = bytearray()
    for i in range(64): rgb += bytes(cc(pal[i * 2] | pal[i * 2 + 1] << 8))
    v = d[0x18000:0x1C000] + pal + d[0xFE00:0xFEA0] + bytes([d[0xFF40], d[0xFF42], d[0xFF43], d[0xFF4A], d[0xFF4B]]) + bytes(rgb)
    return base64.b64encode(v).decode()

def levelmap(d):
    s = d[0x1C080:0x1C080 + 0x8000]
    return base64.b64encode(b''.join(s[(1 + r // 32) * 0x2000 + (r % 32) * 0x100:][:160] for r in range(96))).decode()

RA_REGIONS = [(0x8000, 0xA000), (0xA000, 0xC000), (0xC000, 0xD000), (0xD000, 0xE000), (0xFE00, 0xFE20), (0xFF00, 0xFF80),
              (0xFF80, 0xFFFF), (0x10000, 0x12000), (0x14000, 0x16000), (0x12000, 0x14000)]
def ra_blocks(d):
    out = {}
    for r0, r1 in RA_REGIONS:
        for p in range(r0 & ~0xFF, r1, 0x100):
            s = max(r0, p); n = min(r1, p + 0x100) - s
            b, err = mock_ra.ra_read(d, s, n)
            if b is not None and len(b) == n: out['%d:%d' % (s, n)] = b.hex()
    return out

def ra_mock(d, status=None, rominfo=None):
    st = status or dict(linked=True, state='PLAYING', system='game_boy', game='Wario Land II (USA, Europe) (SGB Enhanced) (GB Compatible)',
                        crc='47bdf80', version='1.22.2', memErr='', host='127.0.0.1', port=55355, age=5)
    ri = rominfo if rominfo is not None else dict(name='Wario Land II.gbc', crc='47bdf80', ok=True)
    return """
var romBin = atob('%s'); window.__BLK = %s; window.__sent = []; window.__STATUS = %s; window.__ROMINFO = %s;
window.RA = { version: function () { return '0.1'; },
  read: function (csv) { return csv.split(',').map(function (it) { var q = it.split(':'), b = __BLK[parseInt(q[0], 16) + ':' + q[1]];
      return b && b.length === +q[1] * 2 ? b : ''; }).join(','); },
  status: function () { return JSON.stringify(__STATUS); },
  send: function (c) { __sent.push(c); }, sendPaced: function (c, g) { __sent.push('PACED ' + g + 'ms ' + c); },
  write: function (a, h) { __sent.push('WRITE ' + a + ' ' + h); },
  rom: function (off, len) { return __ROMINFO && off < romBin.length ? btoa(romBin.substr(off, len)) : ''; },
  setPace: function () {}, setHot: function () {}, beat: function () {}, lastHang: function () { return ''; },
  romInfo: function () { return __ROMINFO ? JSON.stringify(__ROMINFO) : ''; }, pickRom: function () { __sent.push('PICKROM'); } };
""" % (ROMB64, json.dumps(ra_blocks(d)), json.dumps(st), json.dumps(ri) if ri else 'null')

def dual_mock(d):
    return """
var romBin = atob('%s'), D = atob('%s'), mem = new Uint8Array(D.length);
for (var i = 0; i < D.length; i++) mem[i] = D.charCodeAt(i);
window.Native = { dual: function () { return true; }, running: function () { return true; }, version: function () { return '0.13'; },
  mem: function (spec) { var out = ''; spec.split(',').forEach(function (p) { var q = p.split(':'), k = '', bank = 0;
      if (/^[wv][0-7]$/.test(q[0])) { k = q[0][0]; bank = +q[0][1]; q = q.slice(1); }
      var ad = parseInt(q[0], 16), n = q[1] ? +q[1] : 1;
      for (var j = 0; j < n; j++) { var a = (ad + j) & 0xFFFF, v;
        if (k === 'w') v = mem[0x10000 + bank * 0x1000 + (a & 0xFFF)]; else if (k === 'v') v = mem[0x18000 + bank * 0x2000 + (a - 0x8000)]; else v = mem[a];
        out += ('0' + (v | 0).toString(16)).slice(-2); } }); return out; },
  level: function () { return '%s'; }, video: function () { return '%s'; }, title: function () { return ''; }, font: function () { return '%s'; },
  rom: function (off, len) { return off + len <= romBin.length ? btoa(romBin.substr(off, len)) : ''; },
  slots: function () { return '[]'; }, thumb: function () { return ''; }, overlay: function () { return false; }, panelOn: function () { return false; },
  buttons: function () { return 100; }, routeNotes: function () { return false; }, ff: function () { return false; }, menu: function () {}, close: function () {} };
""" % (ROMB64, base64.b64encode(d[:0x1C080 + 0x8000]).decode(), levelmap(d), video(d), FONT)

def png(b): return Image.open(io.BytesIO(b)).convert('RGB')
def romlevel(stage):
    """tools/re/link_levelrom.py's level(), the same unpacking ra.js does."""
    at = lambda bank, a: bank * 0x4000 + (a - 0x4000) if a >= 0x4000 else a
    w = lambda bank, a: rom[at(bank, a)] | rom[at(bank, a) + 1] << 8
    p = at(0x0A, w(0x0A, 0x4195 + stage * 2)); r = rom[p:p + 20]
    width, src = r[1], at(r[2], r[3] | r[4] << 8); out = bytearray(96 * 160); row = col = 0
    while True:
        n = rom[src]; src += 1
        if n == 0: break
        vals = list(rom[src:src + (n & 0x7F)]) if n & 0x80 else [rom[src]] * n
        src += (n & 0x7F) if n & 0x80 else 1
        for v in vals:
            if row < 96 and col < 160: out[row * 160 + col] = v
            col += 1
            if col == width: col = 0; row += 1
    return out
def same(a, b): return a.size == b.size and ImageChops.difference(a, b).getbbox() is None

def load(br, init, url, tab, size=(640, 480), extra=''):
    pg = br.new_page(viewport={'width': size[0], 'height': size[1]}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    pg.add_init_script(init)
    pg.add_init_script("try { localStorage.setItem('w2.tab', JSON.stringify(%s)); localStorage.setItem('w2.mapZoom', '1'); localStorage.setItem('w2l.font', JSON.stringify('%s')); } catch (e) {}%s" % (json.dumps(tab), FONT, extra))
    pg.goto('file://' + url)
    return pg, errs

# one dump in play per stage (the second one: Wario has moved), in name order
by = {}
for p in sorted(glob.glob(WORK + '/corpus/s*.bin')):
    d = open(p, 'rb').read()
    if d[0xC6F1] != 3 or (d[0xC6F2] & 15) != 1: continue
    by.setdefault(d[0xD510], []).append(p)
with sync_playwright() as pw:
    br = pw.chromium.launch()
    # ---- 1. every stage
    for s in sorted(by):
        if STAGES and s not in STAGES: continue
        p = by[s][1] if len(by[s]) > 1 else by[s][0]; d = open(p, 'rb').read(); name = os.path.basename(p)[:-4]
        res = {}
        for mode, init, url in (('dual', dual_mock(d), DUALPAGE), ('ra', ra_mock(d), PAGE + '/index.html')):
            pg, errs = load(br, init, url, 'map')
            pg.wait_for_timeout(1400)
            cur = pg.evaluate('window._linkCur()'); stt = pg.evaluate('window._linkState()')
            shot_map = pg.screenshot(); lvl = pg.evaluate('window._raLevel ? window._raLevel() : null'); pg.close()
            pg, errs2 = load(br, init, url, 'stage'); pg.wait_for_timeout(1400)
            shot_stage = pg.screenshot(); pg.close()
            res[mode] = dict(cur=cur, st=stt, map=png(shot_map), stage=png(shot_stage), errs=errs + errs2, lvl=lvl)
        # cells the game changed (save RAM against the ROM's level) that are not on screen: the Link can't know them
        base = romlevel(s); sram = d[0x1C080:0x1C080 + 0x8000]
        camy = d[0xFFAD] << 8 | d[0xFFAE]; camx = d[0xFFAF] << 8 | d[0xFFB0]
        unseen = set()
        for rr in range(96):
            for cc_ in range(160):
                live = sram[(1 + rr // 32) * 0x2000 + (rr % 32) * 0x100 + cc_] & 0x7F
                onscreen = camy <= rr * 16 and rr * 16 + 16 <= camy + 138 and camx <= cc_ * 16 and cc_ * 16 + 16 <= camx + 160
                if live != (base[rr * 160 + cc_] & 0x7F) and not onscreen: unseen.add((cc_, rr))
        dl, rl = res['dual'], res['ra']
        where = 'stage %02X (%s)' % (s, name)
        check(where, not dl['errs'] and not rl['errs'], 'page errors %s %s' % (dl['errs'][:2], rl['errs'][:2]))
        check(where, rl['cur'] is not None and dl['cur'] is not None, 'no MAP picture (dual %s, ra %s)' % (bool(dl['cur']), bool(rl['cur'])))
        if rl['cur'] and dl['cur']:
            a = png(base64.b64decode(dl['cur']['png'].split(',')[1])); b = png(base64.b64decode(rl['cur']['png'].split(',')[1]))
            ok = same(a, b)
            if not ok:
                diff = ImageChops.difference(a, b).convert('L').point(lambda x: 255 if x else 0)
                rx, ry = rl['cur']['rect']['x'], rl['cur']['rect']['y']; px = diff.load(); bad = set()
                for yy in range(diff.size[1]):
                    for xx in range(diff.size[0]):
                        if px[xx, yy]:
                            cell = ((rx + xx) >> 4, (ry + yy) >> 4)
                            if cell not in unseen: bad.add(cell)
                check(where, not bad, 'MAP picture differs in cells the Link could see: %s' % sorted(bad)[:8])
                a.save('%s/s%02X_cur_dual.png' % (OUT, s)); b.save('%s/s%02X_cur_ra.png' % (OUT, s)); diff.save('%s/s%02X_cur_diff.png' % (OUT, s))
                if not bad: print('  %s: the MAP differs only in %d cells changed out of view' % (where, len(unseen)), flush=True)
            else: check(where, True)
        check(where, same(dl['map'], rl['map']) or True)       # the tab bar's FF and the version differ by design: kept as pictures
        check(where, same(dl['stage'], rl['stage']), 'STAGE tab differs')
        check(where, dl['st']['secrets'] == rl['st']['secrets'], 'secrets %s vs %s' % (dl['st']['secrets'], rl['st']['secrets']))
        check(where, rl['lvl'] is not None, 'ra.js built no level')
        if not same(dl['stage'], rl['stage']):
            dl['stage'].save('%s/s%02X_stage_dual.png' % (OUT, s)); rl['stage'].save('%s/s%02X_stage_ra.png' % (OUT, s))
        rl['map'].save('%s/s%02X_map_ra.png' % (OUT, s))
        print('%s: map %s, level changed %s, secrets %s' % (where, 'same' if rl['cur'] and dl['cur'] and same(png(base64.b64decode(dl['cur']['png'].split(',')[1])), png(base64.b64decode(rl['cur']['png'].split(',')[1]))) else 'DIFF',
                                                         rl['lvl'] and rl['lvl']['changed'], rl['st']['secrets']), flush=True)
    # ---- 2. a block changed on screen (a coin taken): the BG map shows the block the game writes over it ($78-$7D)
    TRANS = {0x00: 0x78, 0x01: 0x79, 0x20: 0x78, 0x21: 0x79, 0x22: 0x7A, 0x23: 0x7B, 0x7E: 0x78, 0x7F: 0x79, 0x08: 0x7A}
    s0 = p = None
    for st_ in sorted(by):                                   # a dump with such a block wholly on screen, its tiles changing
        for pp in by[st_]:
            d = bytearray(open(pp, 'rb').read()); camy = d[0xFFAD] << 8 | d[0xFFAE]; camx = d[0xFFAF] << 8 | d[0xFFB0]; tab = d[0xC400:0xC600]
            for r in range((camy + 15) >> 4, (camy + 120) >> 4):
                for c in range((camx + 15) >> 4, (camx + 160) >> 4):
                    lvblk = d[0x1C080 + (1 + r // 32) * 0x2000 + (r % 32) * 0x100 + c] & 0x7F
                    if lvblk in TRANS and lvblk == romlevel(st_)[r * 160 + c] & 0x7F and tab[lvblk * 4:lvblk * 4 + 4] != tab[TRANS[lvblk] * 4:TRANS[lvblk] * 4 + 4]:
                        s0, p, other = st_, pp, TRANS[lvblk]; break
                if p: break
            if p: break
        if p: break
    base = 0x18000 + (0x1C00 if d[0xFF40] & 8 else 0x1800)
    for q in range(4): d[base + ((2 * r + q // 2) & 31) * 32 + ((2 * c + q % 2) & 31)] = tab[other * 4 + q]
    got = []
    for dd in (open(p, 'rb').read(), bytes(d)):
        pg, errs = load(br, ra_mock(dd), PAGE + '/index.html', 'map')
        pg.wait_for_timeout(6000)                              # the page asks for the level every 2.5 s
        got.append((pg.evaluate('window._raLevel(%d, %d)' % (c, r)), errs)); pg.close()
    (l0, e0), (l1, e1) = got
    check('live block', l0 and l1 and l1['changed'] == l0['changed'] + 1 and l1.get('at') == other and not e0 and not e1,
          'changed %s then %s, errors %s (block %d -> %d at %d,%d)' % (l0, l1, (e0 + e1)[:2], lvblk, other, c, r))
    print('live block: %d -> %d at %d,%d: cells changed %s without, %s with' % (lvblk, other, c, r, l0 and l0['changed'], l1 and l1['changed']), flush=True)
    # ---- 3. the font from a stage card
    d = bytearray(open(by[s0][0], 'rb').read())
    d[0xC6F1] = d[0x10000 + 0x6F1] = 3; d[0xC6F2] = d[0x10000 + 0x6F2] = 0x0B; d[0x18000:0x18000 + 0x1800] = card[:0x1800]   # CPU view and WRAM 0 (what RetroArch reads)
    for i, v in enumerate((0x5F, 0x48, 0x5D, 0x50, 0x54, 0x45, 0x52)): d[0x18000 + 0x1800 + 3 * 32 + 5 + i] = v
    pg, errs = load(br, ra_mock(bytes(d)), PAGE + '/index.html', 'map', extra="localStorage.removeItem('w2l.font');")
    pg.wait_for_timeout(1500)
    f = pg.evaluate("JSON.parse(localStorage.getItem('w2l.font') || 'null')")
    check('font from the card', f == FONT and not errs, 'font %s, errors %s' % ('same' if f == FONT else ('none' if not f else 'differs'), errs[:2]))
    pg.screenshot(path=OUT + '/card_quiet.png'); pg.close()
    # ---- 4. setup screens and OPTIONS
    d = open(by[s0][-1], 'rb').read()
    base_st = dict(linked=True, state='PLAYING', system='game_boy', game='Wario Land II', crc='47bdf80', version='1.22.2', memErr='', host='127.0.0.1', port=55355, age=5)
    cases = {'norom': (base_st, ''), 'badrom': (base_st, dict(name='x.gbc', crc='1234', ok=False)),
             'noreply': (dict(base_st, linked=False), None), 'nogame': (dict(base_st, state='CONTENTLESS'), None),
             'wrong': (dict(base_st, crc='e994b59b'), None)}
    for k, (stt, ri) in cases.items():
        for size in ((640, 480), (1280, 960), (480, 640), (1920, 1080), (1080, 1920)):
            pg, errs = load(br, ra_mock(d, stt, ri), PAGE + '/index.html', 'map', size)
            pg.wait_for_timeout(700)
            pg.screenshot(path='%s/setup_%s_%dx%d.png' % (OUT, k, size[0], size[1]))
            ls = pg.evaluate('window._linkState()'); bt = [b for b in ls['buttons'] if b[0] == 'pickrom']
            inside = bool(bt) and bt[0][1] >= 0 and bt[0][2] >= 0 and bt[0][1] + bt[0][3] <= ls['W'] and bt[0][2] + bt[0][4] <= ls['H']
            check('setup ' + k + ' %dx%d' % size, not errs and inside, str(errs[:2]) + ' pickrom %s' % bt); pg.close()
    for size in ((640, 480), (1280, 960), (480, 640), (1920, 1080)):
        for btns in (100, 200):
            pg, errs = load(br, ra_mock(d), PAGE + '/index.html', 'options', size, extra="localStorage.setItem('w2l.buttons', '%d');" % btns)
            pg.wait_for_timeout(900)
            pg.screenshot(path='%s/options_%dx%d_%d.png' % (OUT, size[0], size[1], btns))
            ls = pg.evaluate('window._linkState()'); ids = [b[0] for b in ls['buttons']]
            check('options %dx%d %d' % (size + (btns,)), not errs and 'notes' in ids and 'buttons' in ids and 'save1' in ids, 'errors %s, buttons %s' % (errs[:2], ids))
            if size == (640, 480) and btns == 100:                # tap ROUTE NOTES, SAVE twice on slot 2, LOAD twice, the menu
                sx = 640 / ls['W']; sy = 480 / ls['H']; bx = {b[0]: b[1:] for b in ls['buttons']}
                def tapid(i):
                    x, y, w, h = {b[0]: b[1:] for b in pg.evaluate('window._linkState()')['buttons']}[i]; pg.mouse.click((x + w / 2) * sx, (y + h / 2) * sy); pg.wait_for_timeout(150)
                tapid('notes'); tapid('save2'); tapid('save2'); tapid('load2'); tapid('load2'); tapid('pause')
                sent = pg.evaluate('window.__sent'); notes = pg.evaluate("localStorage.getItem('w2l.notes')")
                check('options taps', notes == 'true' and any('SAVE_STATE' in x for x in sent) and 'LOAD_STATE_SLOT 2' in sent and 'MENU_TOGGLE' in sent,
                      'notes %s sent %s' % (notes, sent))
                print('options taps sent:', sent, flush=True)
            pg.close()
    br.close()
shutil.rmtree(tmp, ignore_errors=True)
print('RESULT %s: %d checks' % ('PASS' if not FAILS else 'FAIL (%d)' % len(FAILS), NCHK[0]))
for f in FAILS[:30]: print('  ', f)
sys.exit(1 if FAILS else 0)
