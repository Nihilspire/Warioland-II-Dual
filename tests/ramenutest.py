"""RetroAchievements in the menus (0.14), in headless Chromium with a mock Host: the pause menu's ACHIEVEMENTS row,
SETTINGS' RETROACHIEVEMENTS row, the RETROACHIEVEMENTS page in each state MainActivity.raJson gives (off, not logged in,
logging in, failed, token expired, logged in with a set, fetching, no set, could not load), and the ACHIEVEMENTS page from
tests/ra/jvm's saved list (run tests/ra/jvm/jvm.sh first) with made-up pictures served at /ra-test/ (the page only takes
file:/// ones, or those over HTTP). Several screen sizes, 256 x 224 among them. Checks the words the page would draw (in the
game's letters, within the screen), the rows, the scroll, the pictures placed, and page errors. Pictures to
$WL2_WORK/menu/ra (game art: the font and title from the first-start capture; never shared).
Run: wsl -d Ubuntu -e python3 /home/claude/wl2-dual/tests/ramenutest.py"""
import base64, http.server, json, os, struct, sys, threading, zlib
from playwright.sync_api import sync_playwright

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
from linkfont import font_b64
OUT = WORK + '/menu/ra'
PICS = OUT + '/ra-test'
os.makedirs(PICS, exist_ok=True)
FONT = font_b64(open(WORK + '/extract/card.bin', 'rb').read())
TITLE = base64.b64encode(open(WORK + '/extract/title.bin', 'rb').read()).decode()
LETTERS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,/':-%!&?\"+()=<>#*")
fails = checks = 0


def check(ok, what):
    global fails, checks
    checks += 1
    fails += not ok
    print(('PASS ' if ok else 'FAIL ') + what)


def png(path, seed):
    """A made-up 64 x 64 picture: rings in two colours (nothing of RA's or the game's)."""
    rows = b''
    for y in range(64):
        rows += b'\0' + b''.join(bytes(((seed * 40 + 60) & 255, (x * 4) & 255, 200 - (seed * 30 & 127))) if ((x - 32) ** 2 + (y - 32) ** 2) // 90 % 2
                                 else bytes((30, 40 + seed * 20 & 255, 90)) for x in range(64))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 64, 64, 8, 2, 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


# the ACHIEVEMENTS list: the JVM test's (Ra.achievementsJson) with its pictures moved to /ra-test/, and a long one added
LIST = json.load(open(WORK + '/ra/jvm/list_almost.json', encoding='utf-8'))
for i, r in enumerate(LIST['list']):
    if r['badge']:
        r['badge'] = '/ra-test/b%d.png' % i
        png(PICS + '/b%d.png' % i, i)
LIST['icon'] = '/ra-test/icon.png'
png(PICS + '/icon.png', 7)
LIST['list'].insert([r['b'] for r in LIST['list']].index(3), {'b': 1, 'id': 900099, 'pts': 25, 'title': 'A VERY LONG TITLE THAT GOES ON PAST THE LINE ITS IN',
                     'desc': 'A description long enough to need three lines or more on the smallest screen the menu is drawn on, '
                             'and cut at the end if it runs past them all',
                     'prog': '', 'pct': 0, 'time': 0, 'type': 3, 'rarity': 0.5, 'badge': '/ra-test/b0.png'})
LIST['total'] += 1

RA_STATES = {
    'off':       {'on': False, 'user': '', 'points': '', 'saved': '', 'state': 'none', 'err': ''},
    'nologin':   {'on': True, 'user': '', 'points': '', 'saved': '', 'state': 'none', 'err': ''},
    'busy':      {'on': True, 'user': '', 'points': '', 'saved': 'TestUser', 'state': 'busy', 'err': ''},
    'failed':    {'on': True, 'user': '', 'points': '', 'saved': '', 'state': 'failed', 'err': 'Invalid User/Password combination. Please try again'},
    'expired':   {'on': True, 'user': '', 'points': '', 'saved': '', 'state': 'none', 'err': 'The access token has expired. Please log in again.'},
    'set':       {'on': True, 'user': 'TestUser', 'points': '1234', 'saved': 'TestUser', 'state': 'in', 'err': '',
                  'game': "MOCK SET (not RA's)", 'unlocked': '2', 'total': '7'},
    'loading':   {'on': True, 'user': 'TestUser', 'points': '1234', 'saved': 'TestUser', 'state': 'in', 'err': '', 'loading': True},
    'noset':     {'on': True, 'user': 'TestUser', 'points': '1234', 'saved': 'TestUser', 'state': 'in', 'err': '', 'noSet': True},
    'gameerr':   {'on': True, 'user': 'TestUser', 'points': '1234', 'saved': 'TestUser', 'state': 'in', 'err': '',
                  'gameErr': 'No response from the server, it might be down for maintenance'},
}


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = path.split('?')[0]
        if p.startswith('/ra-test/'):
            return os.path.join(PICS, os.path.basename(p))
        return os.path.join(ROOT, p.lstrip('/'))

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/app/assets/menu/index.html' % srv.server_address[1]


def init(mode, ra):
    return """
var S={aspect:'square',bezels:true,wideView:true,integer:false,color:'lcd',allSprites:true,touch:'auto',padOpacity:70,split:'auto',swap:false,
  side:false,useExternal:true,layout:'second',linkButtons:100,skipLauncher:false,audio:true,overclock:true,music:false,devUnlock:false,codeCoins:false};
window.__calls = []; window.RA = %s; window.LIST = %s;
window.Host={ info:function(){return JSON.stringify({version:'0.14',mode:'%s',rom:{present:true,ok:true,crc:'047bdf80'},auto:true,assets:true,settings:S,
  screens:{how:'hinge'},linkShown:true,ra:RA,slots:[{n:1,time:Date.now()-3600e3},{n:2,time:0},{n:3,time:0},{n:4,time:0}]});},
  font:function(){return '%s';}, title:function(){return '%s';}, thumb:function(n){return '';}, set:function(k,v){S[k]=v==='true'?true:v==='false'?false:v;},
  binds:function(){return '[]';}, rebind:function(){}, resume:function(){}, start:function(){}, save:function(){return true;}, load:function(){return true;},
  quit:function(){}, reset:function(){}, showLink:function(){}, titleMusic:function(){return false;}, dev:function(){return '';},
  raOn:function(v){__calls.push('raOn '+v); RA.on=!!v;}, raLogin:function(){__calls.push('raLogin');}, raLogout:function(){__calls.push('raLogout');},
  raList:function(){return RA.game ? JSON.stringify(LIST) : 'null';} };
""" % (json.dumps(ra), json.dumps(LIST), mode, FONT, TITLE)


def to_row(pg, label):
    """From the top of a page, down to the row labelled `label` (notes skipped as the pad skips them), then OK."""
    rows = pg.evaluate('_achState().rows0')
    sel = [r for r in rows]
    if label not in rows:
        return False
    # the selectable rows before it (notes have no label of their own: they come after BACK on these pages)
    for _ in range(rows.index(label)):
        pg.evaluate("pad('down')")
    pg.evaluate("pad('ok')")
    pg.wait_for_timeout(150)
    return True


SIZES = ((900, 600, '900x600'), (512, 448, '256x224'), (1920, 1080, '1920x1080'), (600, 900, 'portrait'), (360, 640, 'small'))

with sync_playwright() as p:
    b = p.chromium.launch()
    for vw, vh, sz in SIZES:
        W = vw // max(1, min(vw, vh) // 224)
        n = max(8, (min(W - 16, 232)) // 8)
        # the pause menu with a set: ACHIEVEMENTS under SAVE STATES; SETTINGS' row; the RETROACHIEVEMENTS page per state
        for st, ra in RA_STATES.items():
            pg = b.new_page(viewport={'width': vw, 'height': vh}); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.add_init_script(init('pause', ra))
            pg.goto(URL); pg.wait_for_timeout(400)
            rows = pg.evaluate('_achState().rows0')
            if st == 'set':
                check(rows[:3] == ['RESUME', 'SAVE STATES', 'ACHIEVEMENTS'], f'{sz}: pause menu, ACHIEVEMENTS under SAVE STATES ({rows[:4]})')
                pg.screenshot(path=f'{OUT}/{sz}_pause.png')
            elif st in ('off', 'nologin'):
                check('ACHIEVEMENTS' not in rows, f'{sz} {st}: no ACHIEVEMENTS row without a set')
            to_row(pg, 'SETTINGS')
            rows = pg.evaluate('_achState().rows0')
            check('RETROACHIEVEMENTS' in rows and rows.index('RETROACHIEVEMENTS') == rows.index('SYSTEM') - 1,
                  f'{sz} {st}: SETTINGS has RETROACHIEVEMENTS before SYSTEM')
            if st == 'off' and sz == '900x600':
                pg.screenshot(path=f'{OUT}/{sz}_settings.png')
            to_row(pg, 'RETROACHIEVEMENTS')
            s = pg.evaluate('_achState()')
            lines = [l[0] for l in s['raLines'] if l[0]]
            words = all(set(l) <= LETTERS and len(l) <= n for l in lines) and all(set(r) <= LETTERS for r in s['rows0'])
            check(s['page'] == 'ra' and words, f'{sz} {st}: RETROACHIEVEMENTS page, words in the font, within {n} letters: {lines}')
            want = {'off': ('OFF: NOTHING',), 'nologin': ('NOT LOGGED IN', 'SOFTCORE ONLY'), 'busy': ('LOGGING IN AS TESTUSER...',),
                    'failed': ('COULD NOT LOG IN',), 'expired': ('LOG IN AGAIN',), 'set': ('LOGGED IN AS TESTUSER, 1234 POINTS', "MOCK SET (NOT RA'S): 2 OF 7"),
                    'loading': ('FETCHING THE ACHIEVEMENTS...',), 'noset': ('RETROACHIEVEMENTS HAS NO SET FOR THIS ROM',),
                    'gameerr': ('NO ACHIEVEMENTS THIS GAME',)}[st]
            text = ' '.join(lines)
            check(all(w in text for w in want), f'{sz} {st}: says {want}')
            r0 = s['rows0']
            check(('LOG OUT' in r0) == bool(ra['user']) and (('ACHIEVEMENTS' in r0) == bool(ra.get('game')))
                  and (('LOGGING IN...' in r0) == (st == 'busy')), f'{sz} {st}: rows {[r for r in r0 if r and r[0] != " "][:5]}')
            pg.screenshot(path=f'{OUT}/{sz}_ra_{st}.png')
            if st == 'off':
                pg.evaluate("pad('ok')"); pg.wait_for_timeout(100)
                check(pg.evaluate('__calls') == ['raOn true'], f'{sz}: OK on the first row turns it on')
            if st == 'nologin':
                pg.evaluate("pad('down')"); pg.evaluate("pad('ok')")
                check(pg.evaluate('__calls') == ['raLogin'], f'{sz}: LOG IN asks the app for its box')
            check(not errs, f'{sz} {st}: no page errors {errs}')
            pg.close()

        # ACHIEVEMENTS from the pause menu: the list, its groups, the pictures, scrolled to the end and BACK
        pg = b.new_page(viewport={'width': vw, 'height': vh}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script(init('pause', RA_STATES['set']))
        pg.goto(URL); pg.wait_for_timeout(400)
        to_row(pg, 'ACHIEVEMENTS'); pg.wait_for_timeout(600)
        pg.evaluate('refresh()'); pg.wait_for_timeout(200)   # drawn again once the pictures have come, as the app does
        s = pg.evaluate('_achState()')
        heads = [r['text'] for r in s['rows'] if r['kind'] == 'head']
        check(s['page'] == 'ach' and s['n'] == len(LIST['list']), f'{sz}: ACHIEVEMENTS, {s["n"]} listed')
        check([h.split(':')[0] for h in heads] == ['RECENTLY UNLOCKED', 'ALMOST THERE', 'LOCKED', 'NOT CHECKED BY THIS APP'],
              f'{sz}: the groups in rc_client\'s order {heads}')
        texts = []
        for r in s['rows']:
            for k in ('text', 'title', 'desc', 'st', 'pts'):
                v = r.get(k)
                if isinstance(v, list): texts += [str(x) for x in v]
                elif v: texts.append(str(v))
        check(all(set(t.upper()) <= LETTERS for t in texts), f'{sz}: every word in the font')
        shown = [q for q in s['pics'] if q['shown']]
        check(len(shown) >= 2 and all(q['u'].startswith('/ra-test/') for q in s['pics']), f'{sz}: pictures drawn ({len(shown)} of {len(s["pics"])} placed)')
        pg.screenshot(path=f'{OUT}/{sz}_ach.png')
        for _ in range(s['n']): pg.evaluate("pad('down')")   # the last down lands on BACK (it wraps after)
        pg.wait_for_timeout(300)
        s2 = pg.evaluate('_achState()')
        check(s2['sel'] == s2['n'] and (s2['top'] > 0 or sz in ('portrait', 'small')), f'{sz}: down to BACK (scrolled to {s2["top"]}; view {s2["view"]})')
        pg.screenshot(path=f'{OUT}/{sz}_ach_end.png')
        pg.evaluate("pad('ok')"); pg.wait_for_timeout(150)
        check(pg.evaluate('_achState().page') == 'main', f'{sz}: BACK to the pause menu')
        check(not errs, f'{sz} ACHIEVEMENTS: no page errors {errs}')
        pg.close()
    b.close()
srv.shutdown()
print('ALL PASS (%d checks)' % checks if not fails else '%d of %d FAILED' % (fails, checks))
print('pictures in', OUT)
sys.exit(1 if fails else 0)
