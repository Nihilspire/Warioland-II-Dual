#!/usr/bin/env python3
"""SCREEN LOOK (0.24; the Dual Playbook's 05 "Screen look"; River King Dual's test): the LCD grid and the CRT over the game, the Link screen and the menus.

    python3 -u tests/look/screen_look.py top            the game's side: the app's own ScreenLook.java on the PC's GLES 2 (gles/, Mesa), with the game's pictures
    python3 -u tests/look/screen_look.py link           the Link page in headless Chromium
    python3 -u tests/look/screen_look.py menu           the launcher and pause menu
    python3 -u tests/look/screen_look.py even           the light patch by patch and the lines one by one, at every size the app draws at (look_even.py)
    python3 -u tests/look/screen_look.py same OLDASSETS  Off: every menu page and the Link page to the bit as OLDASSETS (an older app/assets) draws them
    python3 -u tests/look/screen_look.py pics OUTDIR    pictures to look at. They hold game art: ..\\Renders or WSL only

Each takes about a minute, and they can run side by side. What's held:
  both shaders are the same text; the light with a look on is 0.8 to 1.15 of the light without (as light, not colour values), and
  each flat patch's within 6% of it, but for the palest; the lines all alike, at any scale;
  a line for each of the game's rows; no pattern at 1.5 screen pixels to one; the curved CRT's corners dark, the flat one's not;
  the picture where GameView would put it, black round it; one picture a draw, in order; the same after a new GL context;
  the picture handed back when it goes off; taps land where a thing is seen, by the test's own sums; a lost context, or no
  WebGL, leaves the plain page. The Android side round it (LookView, GameView) can only be seen on a device."""
import base64, io, json, os, re, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image

H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(H))
sys.path[:0] = [os.path.join(ROOT, 'tests'), os.path.join(ROOT, 'tools', 're')]
WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
SRC = os.path.join(ROOT, 'app/src/com/jack/wl2dual')
bad, n = [], 0
GL = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']


def ck(ok, what, more=''):
    global n
    n += 1
    if not ok: bad.append(what); print('FAIL', what, more, flush=True)


def lin(a): return (np.asarray(a).astype(float) / 255) ** 2.2
def shown(new, old): return lin(new).mean() / lin(old).mean()


# ------------------------------------------------------------------ the game's side
class Look:
    """LookRun, over a pipe."""
    def __init__(self, d):
        self.d = d
        jh = os.path.dirname(os.path.dirname(os.path.realpath(shutil.which('javac'))))
        subprocess.run(['gcc', '-O1', '-shared', '-fPIC', '-I', jh + '/include', '-I', jh + '/include/linux', '-o', d + '/libgl.so', H + '/gles/gl.c', '-lEGL', '-lGLESv2'], check=True)
        subprocess.run(['javac', '-J-Xmx256m', '-nowarn', '-d', d, H + '/gles/android/opengl/GLES20.java', SRC + '/ScreenLook.java', SRC + '/FrameQueue.java', H + '/LookRun.java'], check=True)
        self.p = subprocess.Popen(['java', '-Xmx256m', '--enable-native-access=ALL-UNNAMED', '-cp', d, 'com.jack.wl2dual.LookRun', d + '/libgl.so'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)

    def __call__(self, line):
        self.p.stdin.write(line + '\n'); r = self.p.stdout.readline().strip()
        assert r, 'LookRun stopped at: ' + line
        return r

    def put(self, a):
        f = self.d + '/in.565'; to565(a).tofile(f); self('put %s %d %d' % (f, a.shape[1], a.shape[0]))

    def draw(self, what=''):
        r = self('draw'); ck('failed null error 0' in r, what + ': GL', r); return r.startswith('more true')

    def shot(self, size):
        self('shot %s/out.rgb' % self.d); return np.fromfile(self.d + '/out.rgb', np.uint8).reshape(size[1], size[0], 3)

    def picture(self, a, size, kind, stretch=0, integer=0):
        for l in ('size %d %d' % size, 'kind ' + kind, 'stretch %d' % stretch, 'integer %d' % integer, 'clear'): assert self(l) == 'ok', l
        self.put(a); self.draw('%s %dx%d' % ((kind,) + size)); return self.shot(size)


def to565(a):
    a = a.astype(np.uint16); return ((a[..., 0] >> 3) << 11 | (a[..., 1] >> 2) << 5 | a[..., 2] >> 3).astype('<u2')
def of565(a):
    """what a phone shows of an RGB565 picture"""
    v = to565(a).astype(float); r = np.stack([(v // 2048) * 255 / 31, (v // 32 % 64) * 255 / 63, (v % 32) * 255 / 31], -1); return np.round(r).astype(np.uint8)


def box(W, H_, w, h, stretch=0, integer=0):
    """where the picture belongs, by the test's own sums"""
    if stretch: return 0, 0, W, H_
    s = min(W / w, H_ / h)
    if integer and s >= 1: s = int(s)
    r = lambda v: int(np.floor(v + .5)); x, y = (W - w * s) / 2, (H_ - h * s) / 2
    return r(x), r(y), r(x + w * s) - r(x), r(y + h * s) - r(y)


def plain(a, size, stretch=0, integer=0):
    x, y, w, h = box(size[0], size[1], a.shape[1], a.shape[0], stretch, integer); o = np.zeros((size[1], size[0], 3), np.uint8)
    ys, xs = ((np.arange(h) + .5) * a.shape[0] / h).astype(int), ((np.arange(w) + .5) * a.shape[1] / w).astype(int); o[y:y + h, x:x + w] = of565(a)[ys][:, xs]; return o


def pictures(d):
    """play as wide as 16:9 (256 x 144) in two stages, the Game Boy's own width, the title; and a chart that isn't the game's"""
    import drv
    s = ['oc 1']
    for name, state, view in (('field', 'corpus/s01_04', 256), ('fight', 'corpus/s20_04', 256), ('small', 'corpus/s01_04', 160), ('menu', 'st/boot_b2', 160)):
        s += ['load %s/%s.st' % (WORK, state), 'view %d' % view, 'run 30', 'shot %s/%s.ppm' % (d, name)]
    drv.run(s); r = {k: np.array(Image.open('%s/%s.ppm' % (d, k)).convert('RGB')) for k in ('field', 'fight', 'small', 'menu')}
    ck(r['field'].shape == (144, 256, 3) and r['small'].shape == (144, 160, 3), 'the pictures', [v.shape for v in r.values()])
    c = np.zeros((144, 256, 3), np.uint8); c[:, :] = (120, 120, 120); c[:24, :40] = (248, 0, 0); c[-24:, -40:] = (0, 0, 248); c[:24, -40:] = (0, 252, 0); c[60:90, 100:160] = (248, 252, 248); r['chart'] = c
    return r


def top():
    js = open(ROOT + '/app/assets/link/screen.js', encoding='utf-8').read(); jv = open(SRC + '/ScreenLook.java', encoding='utf-8').read()
    a = ''.join(re.findall(r"'((?:[^'\\]|\\.)*)'", re.search(r'var BODY = \[\s*\n(.*?)\]\.join', js, re.S).group(1))); b = ''.join(re.findall(r'"((?:[^"\\]|\\.)*)"', re.search(r'String BODY = (.*?);\r?\n\r?\n', jv, re.S).group(1)))
    ck(len(a) > 1500 and a == b, 'both screens have the same shader', (len(a), len(b)))
    d = tempfile.mkdtemp(prefix='w2look_')
    try:
        P = pictures(d); L = Look(d); FULL = (1920, 1080)
        for name, a in P.items():
            for size in (FULL, (1240, 1080), (640, 480)) if name in ('field', 'small') else (FULL,):
                p = plain(a, size); x, y, w, h = box(*size, a.shape[1], a.shape[0]); px = h / a.shape[0]
                for k in ('lcd', 'crt', 'crtflat'):
                    q = L.picture(a, size, k); t = '%s %s %dx%d' % ((name, k) + size); s = shown(q, p); ck(.8 < s < 1.15, t + ': as bright', round(s, 3))
                    out = q.copy(); out[y:y + h, x:x + w] = 0; ck(out.max() == 0, t + ': black round the picture')
                    if size == FULL or name == 'field': print('%-28s %.2f to 1, light %.2f' % (t, px, s))
                    if name != 'chart': continue
                    m = [q[r:r + 60, c:c + 60].astype(int).mean((0, 1)) for r, c in ((110, 200), (900, 1650), (110, 1650))]; ck([int(v.argmax()) for v in m] == [0, 2, 1], t + ': the right way up, in the right colours', m)
                    g = lin(q[:, 300:900]).mean((1, 2)) if k != 'crt' else lin(q[:, 940:980]).mean((1, 2)); f = np.abs(np.fft.rfft(g - g.mean())); ck(f[144] > .03 * g.sum() and f[144] >= f[100:200].max(), t + ': a line for each of the 144', (f[144] / g.sum(), int(f[100:200].argmax()) + 100)); print('  lines %.2f of the light' % (f[144] / g.sum()))
                    c = [q[3:9, 3:9].max(), q[-9:-3, 3:9].max(), q[3:9, -9:-3].max(), q[-9:-3, -9:-3].max()]; ck((max(c) < 12) if k == 'crt' else (min(c) > 40), t + ': corners', c)
                    v = L.picture(a, FULL, k); ck((v == q).all(), t + ': the same in a new context')
        a = P['field']
        for k in ('lcd', 'crt', 'crtflat'):                                          # the shapes GameView knows
            for stretch, integer in ((1, 0), (0, 1)):
                size = (1240, 1080); q = L.picture(P['small'], size, k, stretch, integer); s = shown(q, plain(P['small'], size, stretch, integer)); ck(.8 < s < 1.15, '%s stretch %d integer %d: as bright' % (k, stretch, integer), round(s, 3))
                x, y, w, h = box(*size, 160, 144, stretch, integer); rows, cols = np.nonzero(q.max(2))[0], np.nonzero(q.max(2))[1]; ck(rows.min() >= y and rows.max() < y + h and cols.min() >= x and cols.max() < x + w and rows.max() - rows.min() > h * .9, '%s stretch %d integer %d: its place' % (k, stretch, integer))
        q = L.picture(P['small'], (224, 202), 'lcd'); m = (np.abs(q.astype(int) - plain(P['small'], (224, 202))).max(2) > 2).mean(); ck(m < .01, 'lcd: no pattern at 1.4 screen pixels to one', m)      # one row's middle falls right between two
        for size in ((480, 432), (512, 461)):                                         # about 3 to one: the LCD's dark line is still there
            c = np.full((144, 160, 3), 200, np.uint8); q = lin(L.picture(c, size, 'lcd')); r = q.mean((1, 2)); ck(r.min() < .8 * r.max(), 'lcd at %.1f: its lines' % (size[1] / 144), (r.min(), r.max()))
        # one picture a draw, oldest first; the same picture in a new context with nothing put; a change of size; and handed back
        L('size 640 480'); L('kind lcd'); L('stretch 0'); L('integer 0'); L('clear'); ck(not L.draw('empty') and L.shot((640, 480)).max() == 0, 'nothing yet: black')
        one, two = np.full((144, 160, 3), (248, 0, 0), np.uint8), np.full((144, 256, 3), (0, 0, 248), np.uint8); L.put(one); L.put(two); m = L.draw('first'); s1 = L.shot((640, 480)); m2 = L.draw('second'); s2 = L.shot((640, 480))
        ck(m and not m2 and s1[240, 320].argmax() == 0 and s2[240, 320].argmax() == 2, 'two waiting: one a draw, in order', (m, m2)); ck(s1[240, 40].max() == 0 and s1[240, 60].max() > 0, 'the narrow one in its place'); ck(s2[240, 5].max() > 0 and s2[10].max() == 0, 'a change of size: its new place')
        L('size 640 480'); L.draw('again'); ck((L.shot((640, 480)) == s2).all(), 'a new context: the picture is still there'); r = L('off %s/off.565' % d); ck(r == '256 144' and (np.fromfile(d + '/off.565', '<u2').reshape(144, 256) == to565(two)).all(), 'off: the last picture goes back', r)
        L.put(one); L.draw('on again'); ck(L.shot((640, 480))[240, 320].argmax() == 0, 'on again after that'); L.p.stdin.close(); L.p.wait(10)
    finally: shutil.rmtree(d)


# ------------------------------------------------------------------ the pages
VIS = "(function(){var s=document.getElementById('screen');if(!s||getComputedStyle(s).display==='none')return null;var a=s.getBoundingClientRect(),b=document.getElementById('c').getBoundingClientRect();return [Math.abs(a.left-b.left)+Math.abs(a.top-b.top)+Math.abs(a.width-b.width)+Math.abs(a.height-b.height),s.width,s.height,getComputedStyle(s).pointerEvents];})()"
NOGL = "(function(){var g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t){return /webgl/.test(t)?null:g.apply(this,arguments);};})();"
RECT = "(function(){var r=document.getElementById('c').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()"
CURVED = 'W2Screen.from(.9,.9)'


def seen_at(x, y):
    """where on the curved glass (0..1) the page's own point x, y is seen, by the shader's sums and not by W2Screen.from"""
    x, y = x * 2 - 1, y * 2 - 1; u, v = x, y
    for _ in range(40): u, v = x / (1 + .028 * v * v), y / (1 + .045 * u * u)
    return u / 2 + .5, v / 2 + .5


def png(pg): return np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'))
def real(errs): return [e for e in errs if 'CONTEXT_LOST' not in e and 'GPU stall' not in e and 'GL Driver Message' not in e]


def link_page(b, size, dpr=1, look='off', init='', root=None, tab='map', buttons=100):
    import linklayouttest as T
    d = open(WORK + '/corpus/s01_04.bin', 'rb').read(); pal = d[0x1C000:0x1C080]; rgb = bytearray()
    for i in range(64): v = pal[i * 2] | pal[i * 2 + 1] << 8; rgb += bytes(((v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31))
    v = d[0x18000:0x1C000] + pal + d[0xFE00:0xFEA0] + bytes(d[q] for q in (0xFF40, 0xFF42, 0xFF43, 0xFF4A, 0xFF4B)) + bytes(rgb); sr = d[0x1C080:0x24080]
    lv = b''.join(sr[(1 + r // 32) * 0x2000 + (r % 32) * 0x100:(1 + r // 32) * 0x2000 + (r % 32) * 0x100 + 160] for r in range(96))
    ctx = b.new_context(viewport={'width': size[0], 'height': size[1]}, device_scale_factor=dpr); pg = ctx.new_page(); pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.on('console', lambda m: pg.errs.append(m.text) if m.type == 'error' else None)
    pg.add_init_script(T.mock(buttons, store='')); pg.add_init_script("Native.level=function(){return '%s';};Native.video=function(){return '%s';};window.__screen='%s';Native.screen=function(){return window.__screen;};localStorage.setItem('w2.tab','\"%s\"');%s" % (base64.b64encode(lv).decode(), base64.b64encode(v).decode(), look, tab, init))
    pg.goto('file://' + (root or ROOT + '/app/assets') + '/link/index.html'); pg.wait_for_timeout(1300); return pg


HITS = "window.__hits=[];(function(){var f=W2Screen.from;W2Screen.from=function(x,y){var r=f(x,y);__hits.push(r);return r;};})()"


def link():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        for name, size, dpr in (('thor', (620, 540), 2), ('pocket', (960, 540), 2), ('duo', (640, 480), 2), ('konkr', (960, 640), 1), ('4:3', (640, 480), 1), ('tall', (540, 620), 2)):
            pg = link_page(b, size, dpr); s0 = pg.evaluate('_linkState()'); px = size[1] * dpr / s0['H']; ck(s0['map'] and pg.evaluate(VIS) is None, name + ': the map, and nothing over it when off'); old = png(pg)
            for k in ('lcd', 'crtflat', 'crt'):
                pg.evaluate("onScreen('%s')" % k); pg.wait_for_timeout(200); v, q = pg.evaluate(VIS), png(pg); t = '%s %s' % (name, k); ck(v and v[0] < .02 and v[3] == 'none', t + ': over the canvas, takes no touches', v)
                ck(v and v[1:3] == [size[0] * dpr, size[1] * dpr], t + ": in the screen's own pixels", v); s, m = shown(q, old), np.abs(q.astype(int) - old).mean(); print(t, '%.2f to 1, light %.2f, differs by %.1f' % (px, s, m)); ck(.8 < s < 1.15, t + ': as bright', round(s, 3)); ck(m > 2, t + ': seen', round(m, 2))
                ck((pg.evaluate(CURVED) != [.9, .9]) == (k == 'crt'), t + ': curved or not'); c = q[:3, :3].max() < 12 and q[-3:, -3:].max() < 12
                if k == 'crt': ck(c, t + ': corners')
                if k != 'crt' and px >= 3:                                              # a line for each of the page's own rows, not the canvas's
                    pg.evaluate("clearInterval(1);for(var i=1;i<99;i++)clearInterval(i);var c=document.getElementById('c'),x=c.getContext('2d');x.save();x.setTransform(1,0,0,1,0,0);x.fillStyle='#b0b0b0';x.fillRect(0,0,c.width,c.height);x.restore();W2Screen.show(c,_linkState().W,_linkState().H)")
                    g = lin(png(pg)).mean((1, 2)); f = np.abs(np.fft.rfft(g - g.mean())); ck(int(f.argmax()) == s0['H'], t + ': a line for each page row', (int(f.argmax()), s0['H'])); pg.context.close(); pg = link_page(b, size, dpr)
            pg.evaluate("onScreen('crt')"); pg.wait_for_timeout(150); pg.evaluate(HITS); r = pg.evaluate(RECT)
            for x, y in ((.03, .04), (.97, .04), (.03, .96), (.97, .96), (.5, .5), (.8, .1)):
                u, w = seen_at(x, y); pg.evaluate('__hits=[]'); pg.mouse.move(r[0] + u * r[2], r[1] + w * r[3]); pg.mouse.down(); h = pg.evaluate('__hits[__hits.length-1]'); pg.mouse.up()
                ck(h and abs(h[0] - x) < .002 and abs(h[1] - y) < .002, '%s: a finger at %.2f %.2f' % (name, x, y), h)
            for tab in ('stage', 'options', 'map'):                                     # a real tab, tapped at its outer corner as seen on the glass
                pg.evaluate("_tab('%s')" % {'stage': 'map', 'options': 'stage', 'map': 'options'}[tab]); s = pg.evaluate('_linkState()'); q = [q for q in s['buttons'] if q[0] == 'tab' + tab or q[0] == 'tab-' + tab or q[0] == tab + 'tab' or q[0] == tab]
                if not ck_tab(q, tab, name, s): continue
                q = q[-1]; u, w = seen_at((q[1] + 1) / s['W'], (q[2] + q[4] - 2) / s['H']); pg.mouse.click(r[0] + u * r[2], r[1] + w * r[3]); ck(pg.evaluate('_linkState().tab') == tab, '%s: the %s tab at its corner' % (name, tab), pg.evaluate('_linkState().tab'))
            pg.wait_for_timeout(200); was = png(pg)
            pg.evaluate("window.__l=document.getElementById('screen').getContext('webgl').getExtension('WEBGL_lose_context');__l.loseContext()"); pg.wait_for_timeout(300); ck(pg.evaluate(VIS) is None and pg.evaluate(CURVED) == [.9, .9], name + ': a lost context leaves the page')
            pg.evaluate('__l.restoreContext()'); pg.wait_for_timeout(500); q = png(pg); v = (pg.evaluate(VIS) is not None, round(shown(q, was), 3)); ck(v[0] and .95 < v[1] < 1.05, name + ': and it comes back', v)
            pg.evaluate("onScreen('off')"); pg.wait_for_timeout(100); ck(pg.evaluate(VIS) is None and pg.evaluate(CURVED) == [.9, .9], name + ': off again'); ck(not real(pg.errs), name + ': errors', real(pg.errs)[:3]); pg.context.close()
        # the signature: the pen writes where the finger is seen; the small signed card stays plain
        pg = link_page(b, (640, 480), 2, 'crt'); ck(pg.evaluate(VIS) is not None, 'kept: there as the page loads'); pg.evaluate('_openCard(24)'); pg.wait_for_timeout(100); s = pg.evaluate('_linkState()'); q = {q[0]: q[1:] for q in s['buttons']}['sign']; r = pg.evaluate(RECT); pg.evaluate(HITS)
        x, y = (q[0] + 3) / s['W'], (q[1] + q[3] - 4) / s['H']; u, w = seen_at(x, y); pg.evaluate('__hits=[]'); pg.mouse.move(r[0] + u * r[2], r[1] + w * r[3]); pg.mouse.down(); h = pg.evaluate('__hits[__hits.length-1]'); pg.mouse.move(r[0] + r[2] * .5, r[1] + w * r[3], steps=4); pg.mouse.up(); ck(abs(h[0] - x) < .002 and abs(h[1] - y) < .002, 'the pen at the field\'s corner', h); ck(not real(pg.errs), 'card: errors', real(pg.errs)[:3]); pg.context.close()
        pg = link_page(b, (640, 480), 2, 'crt', 'Native.panelOn=function(){return true;};'); pg.evaluate('_openCard(24)'); pg.wait_for_timeout(100); s = pg.evaluate('_linkState()'); B_ = {q[0]: q[1:] for q in s['buttons']}; q = B_['sign']; k = 640 / s['W']; pg.mouse.move((q[0] + 30) * k, (q[1] + 20) * k); pg.mouse.down(); pg.mouse.move((q[0] + 80) * k, (q[1] + 30) * k, steps=4); pg.mouse.up(); q = {q[0]: q[1:] for q in pg.evaluate('_linkState().buttons')}['cardsave']; pg.mouse.click((q[0] + q[2] / 2) * k, (q[1] + q[3] / 2) * k); pg.wait_for_timeout(200)
        ck(pg.evaluate('_linkState().compact') and pg.evaluate(VIS) is None and pg.evaluate(CURVED) == [.9, .9], 'the small signed card is plain'); pg.evaluate('onPanelShut()'); pg.wait_for_timeout(100); ck(pg.evaluate(VIS) is not None, 'and the look is back after it'); pg.context.close()
        pg = link_page(b, (620, 540), 2, 'crt', NOGL); ck(pg.evaluate(VIS) is None and png(pg).mean() > 10 and pg.evaluate(CURVED) == [.9, .9] and not real(pg.errs), 'no WebGL: the plain page', real(pg.errs)[:3]); pg.context.close()
        pg = link_page(b, (620, 540), 2, '', 'delete Native.screen;'); ck(pg.evaluate(VIS) is None and not real(pg.errs), 'no such setting (Wario Land 2 Link): the plain page', real(pg.errs)[:3]); pg.context.close(); b.close()


def ck_tab(q, tab, name, s):
    ck(bool(q), '%s: the %s tab is there' % (name, tab), [b[0] for b in s['buttons']]); return bool(q)


HOST = """window.S={aspect:'square',bezels:true,wideView:true,integer:false,color:'lcd',music:false,layout:'second',linkButtons:100};window.__calls=[];window.__ra={on:false};
window.Host={info:function(){return JSON.stringify({version:'0.24',mode:window.__mode,rom:{present:true,ok:true,crc:'047bdf80'},auto:true,assets:true,settings:S,screens:{how:'hinge'},linkShown:true,slots:[{n:1,time:1766500000000},{n:2,time:0},{n:3,time:1766400000000},{n:4,time:0}],ra:__ra});},
font:function(){return '%s';},title:function(){return '%s';},thumb:function(){return '';},cards:function(){return '';},set:function(k,v){__calls.push([k,v]);S[k]=v==='true'?true:v==='false'?false:v;},binds:function(){return '[]';},titleMusic:function(){return true;}};window.__mode='%s';"""


def host(mode):
    import linkfont
    return HOST % (base64.b64encode(linkfont.build(open(WORK + '/extract/card.bin', 'rb').read())).decode(), base64.b64encode(open(WORK + '/extract/title.bin', 'rb').read()).decode(), mode)


def pick(pg, label):
    for _ in range(20):
        r = pg.evaluate('_menuRows()')
        if r['rows'][r['sel']] == label: break
        pg.evaluate("pad('down')")
    else: raise AssertionError('no row ' + label + str(r))
    pg.evaluate("pad('ok')")


def menu_page(b, size, mode, errs, init='', root=None):
    w, h = [int(v) for v in size.split('x')]; pg = b.new_page(viewport={'width': w, 'height': h}); pg.on('pageerror', lambda e: errs.append(str(e))); pg.add_init_script(host(mode)); pg.add_init_script(init)
    pg.goto('file://' + (root or ROOT + '/app/assets') + '/menu/index.html'); pg.wait_for_timeout(400); return pg


def menu():
    from playwright.sync_api import sync_playwright
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        for size in ('1920x1080', '1240x1080', '960x640', '640x480', '1080x1240'):
            pg = menu_page(b, size, 'pause', errs); pick(pg, 'SETTINGS'); pick(pg, 'DISPLAY'); t = 'menu %s ' % size
            pg.evaluate('for(var i=1;i<999;i++)clearInterval(i)')
            while pg.evaluate('_menuRows()')['rows'][pg.evaluate('_menuRows().sel')] != 'SCREEN LOOK': pg.evaluate("pad('down')")
            ck(pg.evaluate(VIS) is None, t + 'off'); old = png(pg); px = int(size.split('x')[1]) and pg.evaluate("document.getElementById('c').getBoundingClientRect().height/document.getElementById('c').height")
            for k in ('lcd', 'crt', 'crtflat'):
                pg.evaluate("pad('ok')"); pg.wait_for_timeout(120); v, q = pg.evaluate(VIS), png(pg); s = shown(q, old); ck(pg.evaluate('__calls[__calls.length-1]') == ['screen', k], t + k + ': the row sends it', pg.evaluate('__calls'))
                ck(v and v[0] < .02 and v[3] == 'none' and .8 < s < 1.15, t + k + ': seen as it is picked', (v, round(s, 3))); print(t + k, '%.0f to 1, light %.2f' % (px, s)); ck((pg.evaluate(CURVED) != [.9, .9]) == (k == 'crt'), t + k + ': curved or not')
            pg.evaluate("pad('ok')"); pg.wait_for_timeout(60); ck(pg.evaluate('S.screen') == 'off' and pg.evaluate(VIS) is None and (png(pg) == old).all(), t + 'off again: the picture as before to the bit')
            # SIGNED CARDS' BACK and the launcher's page under the glass: a tap at a button's own corner, as seen
            pg.evaluate("S.screen='crt';window.show('pause')"); pick(pg, 'SETTINGS'); pick(pg, 'SIGNED CARDS'); s = pg.evaluate('_menuState()'); r = pg.evaluate(RECT); q = [q for q in s['buttons'] if q[0] == 'back'][0]; u, w = seen_at((q[1] + 1) / s['W'], (q[2] + q[4] - 1) / s['H']); pg.mouse.click(r[0] + u * r[2], r[1] + w * r[3]); ck(pg.evaluate('_menuState().page') == 'settings', t + 'BACK, tapped at its corner', pg.evaluate('_menuState().page')); pg.close()
        pg = menu_page(b, '640x480', 'launcher', errs, NOGL + "S.screen='crt';"); ck(pg.evaluate(VIS) is None and pg.evaluate(CURVED) == [.9, .9] and pg.evaluate('_menuRows()')['rows'][0] == 'CONTINUE', 'menu, no WebGL: the plain page'); pg.close(); ck(not real(errs), 'menu: errors', real(errs)[:3]); b.close()


def even():
    """each look's light patch by patch, and its lines one by one (look_even.py): ScreenLook's own drawing at every screen's size, and screen.js over every page's"""
    import look_even as E
    from playwright.sync_api import sync_playwright
    d = tempfile.mkdtemp(prefix='w2look_')
    try:
        L = Look(d); wide = lambda W, H, rows: max(160, (rows * W // H) & ~1)
        cases = [(s, z, max(160, min(256, wide(*z, 144))), 144, 0) for s, z in E.SCREENS.items()] + [(s, z, 160, 144, 0) for s, z in E.SCREENS.items() if s in ('Pocket Duo, Thor', 'Konkr', 'Surface Duo')]      # WIDE VIEW, and the Game Boy's own
        cases += [('Konkr, whole pixels', (960, 640), 160, 144, 1), ('3 to 1', (480, 432), 160, 144, 0), ('3.2 to 1', (512, 461), 160, 144, 0)]
        for s, z, w, h, i in cases:
            x, y, W, H_ = E.place(z, w, h, i)
            for k in E.KINDS: E.judge(ck, s, L.picture(E.card(w, h), z, k, 0, i)[y:y + H_, x:x + W], w, h, k, of565)
        L.p.stdin.close(); L.p.wait(10)
    finally: shutil.rmtree(d)
    js = ROOT + '/app/assets/link/screen.js'
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        E.pages(ck, b, js, 'W2Screen', {'Link, Pocket Duo': (320, 240, 1280, 960), 'Link, Thor': (256, 223, 1239, 1080), 'Link, Konkr': (360, 240, 960, 641), 'Link, Surface Duo': (256, 341, 1350, 1800), 'Link, Pocket S': (427, 240, 2559, 1440), 'Link above': (427, 240, 1920, 1080)}, 'show(c, w, h)', 2)
        E.pages(ck, b, js, 'W2Screen', {'menu above': (480, 270, 1920, 1080), 'menu, Pocket Duo below': (320, 240, 1280, 960), 'menu, Thor below': (309, 270, 1236, 1080), 'menu, Konkr': (480, 320, 960, 640), 'menu, Surface Duo': (225, 300, 1350, 1800), 'menu, Pocket S': (426, 240, 2556, 1440)})
        b.close()


FREEZE = "(function(){var t=1766600000000,D=Date;function F(a){return arguments.length?new D(a):new D(t);}F.now=function(){return t;};F.prototype=D.prototype;F.UTC=D.UTC;F.parse=D.parse;window.Date=F;performance.now=function(){return 5000;};window.__ticks=[];window.setInterval=function(f){__ticks.push(f);return __ticks.length;};window.requestAnimationFrame=function(){return 1;};})();"


def same(old):
    """Off: nothing in the pages has moved. The clock stands still, so the backdrop and every blink do too."""
    from playwright.sync_api import sync_playwright
    errs, count = [], 0; grab = "document.getElementById('c').toDataURL()"
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        for size in ('1920x1080', '1240x1080', '960x640', '640x480'):
            for mode, path in [('launcher', []), ('pause', []), ('pause', ['SAVE STATES']), ('pause', ['SETTINGS'])] + [('pause', ['SETTINGS', l]) for l in ('SCREENS', 'CONTROLS', 'SOUND', 'GAMEPLAY', 'SIGNED CARDS', 'RETROACHIEVEMENTS', 'SYSTEM')]:
                r = []
                for root in (None, old):
                    pg = menu_page(b, size, mode, errs, FREEZE, root)
                    for l in path: pick(pg, l)
                    r.append(pg.evaluate(grab)); pg.close()
                count += 1; ck(r[0] == r[1] and len(r[0]) > 1500, 'off, menu %s %s %s: as before to the bit' % (mode, path, size))
        for size, dpr in (((620, 540), 2), ((960, 540), 2), ((960, 640), 1), ((640, 480), 1)):
            for tab in ('map', 'stage', 'options'):
                r = []
                for root in (None, old): pg = link_page(b, size, dpr, 'off', FREEZE, root, tab); pg.evaluate('for(var i=0;i<40;i++)__ticks.forEach(function(f){f();})'); st = pg.evaluate('_linkState()'); r.append(pg.evaluate(grab)); errs += pg.errs; pg.context.close()
                count += 1; ck(r[0] == r[1] and st['inStage'], 'off, Link %s %dx%d: as before to the bit' % ((tab,) + size))
        b.close()
    print(count, 'pages compared'); ck(not real(errs), 'errors', real(errs)[:3])


def pics(out):
    from playwright.sync_api import sync_playwright
    os.makedirs(out, exist_ok=True); d = tempfile.mkdtemp(prefix='w2look_'); P = pictures(d); L = Look(d); errs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL)
        for k in ('off', 'lcd', 'crt', 'crtflat'):
            for size in ((1920, 1080), (960, 640)):
                a = P['field'][:, 20:236] if size == (960, 640) else P['field']; Image.fromarray(plain(a, size) if k == 'off' else L.picture(a, size, k)).save('%s/game_%d_%s.png' % (out, size[0], k))
            for name, size, dpr in (('duo', (640, 480), 2), ('konkr', (960, 640), 1)):
                for tab in ('map', 'stage', 'options'): pg = link_page(b, size, dpr, k, tab=tab); pg.screenshot(path='%s/link_%s_%s_%s.png' % (out, name, tab, k)); pg.context.close()
            for size in ('1920x1080', '960x640'): pg = menu_page(b, size, 'pause', errs, "S.screen='%s';" % k); pick(pg, 'SETTINGS'); pick(pg, 'DISPLAY'); pg.wait_for_timeout(200); pg.screenshot(path='%s/menu_%s_%s.png' % (out, size, k)); pg.close()
        b.close()
    L.p.stdin.close(); L.p.wait(10); shutil.rmtree(d)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else ''
    if what not in ('top', 'link', 'menu', 'even', 'same', 'pics'): sys.exit(__doc__)
    globals()[what](*sys.argv[2:3])
    print('screen_look', what, n, 'checks', 'PASS' if not bad else '%d FAILED' % len(bad)); sys.exit(bool(bad))
