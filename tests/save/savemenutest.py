"""tests/save (0.20): SETTINGS > SYSTEM's IMPORT SAVE and EXPORT SAVE in headless Chromium with a
mock Host (tests/menutest.py's). Pictures (the game's font: game art) go to $WL2_WORK/save/menu."""
import base64, json, os, sys
from playwright.sync_api import sync_playwright

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
from linkfont import font_b64
OUT = WORK + '/save/menu'
os.makedirs(OUT, exist_ok=True)
FONT = font_b64(open(WORK + '/extract/card.bin', 'rb').read())
TITLE = base64.b64encode(open(WORK + '/extract/title.bin', 'rb').read()).decode()
ok = bad = 0


def check(what, c):
    global ok, bad
    ok += c; bad += not c
    print(('ok   ' if c else 'FAIL ') + what)


def init(mode, backup):
    return """
var S={aspect:'square',bezels:true,wideView:true,integer:false,color:'lcd',allSprites:true,touch:'auto',padOpacity:70,split:'auto',swap:false,
  side:false,useExternal:true,layout:'second',linkButtons:100,skipLauncher:false,audio:true,overclock:true,music:true,devUnlock:false,codeCoins:false};
window.__calls = [];
function rec(n){ return function(){ __calls.push(n); }; }
window.Host={ info:function(){return JSON.stringify({version:'0.20',mode:'%s',rom:{present:true,ok:true,crc:'047bdf80'},auto:true,assets:true,settings:S,
  screens:{how:'hinge'},linkShown:true,saveBackup:%s,hasSave:true,slots:[{n:1,time:0},{n:2,time:0},{n:3,time:0},{n:4,time:0}]});},
  font:function(){return '%s';}, title:function(){return '%s';}, thumb:function(n){return '';}, set:function(k,v){S[k]=v==='true'?true:v==='false'?false:v;},
  binds:function(){return '[]';}, rebind:function(){}, resume:function(){}, start:function(){}, save:function(){return true;}, load:function(){return true;},
  quit:function(){}, reset:function(){}, showLink:function(){}, titleMusic:function(){return true;}, dev:function(){return '';},
  pickRom:rec('pickRom'), extractAgain:rec('extractAgain'), importSave:rec('importSave'), importConfirm:rec('importConfirm'),
  importCancel:rec('importCancel'), exportSave:rec('exportSave') };
""" % (mode, 'true' if backup else 'false', FONT, TITLE)


def rows(pg): return pg.evaluate('_menuRows()')


def walk_to(pg, label):
    for _ in range(40):
        r = rows(pg)
        if r['rows'][r['sel']] == label: return True
        pg.evaluate("pad('down')")
    return False


def open_system(pg):
    assert walk_to(pg, 'SETTINGS'), rows(pg)
    pg.evaluate("pad('ok')")
    assert walk_to(pg, 'SYSTEM'), rows(pg)
    pg.evaluate("pad('ok')")


with sync_playwright() as p:
    b = p.chromium.launch()
    for mode, backup in (('launcher', True), ('launcher', False), ('pause', True)):     # backup: a folder set aside exists
        tag = '%s_%s' % (mode, 'backup' if backup else 'nobackup')
        pg = b.new_page(viewport={'width': 900, 'height': 600}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script(init(mode, backup))
        pg.goto(f'file://{ROOT}/app/assets/menu/index.html'); pg.wait_for_timeout(600)
        open_system(pg); pg.wait_for_timeout(200)
        r = rows(pg)
        print('  ', tag, r['page'], r['rows'])
        check(tag + ': on SYSTEM', r['page'] == 'system')
        check(tag + ': IMPORT SAVE and EXPORT SAVE there', 'IMPORT SAVE' in r['rows'] and 'EXPORT SAVE' in r['rows'])
        check(tag + ': only IMPORT SAVE and EXPORT SAVE for saves', not any('PUT' in x or 'BACKUP' in x for x in r['rows']))
        pg.screenshot(path=f'{OUT}/system_{tag}.png')
        walk_to(pg, 'IMPORT SAVE'); pg.evaluate("pad('ok')")
        r = rows(pg); calls = pg.evaluate('__calls')
        if mode == 'pause':
            check('pause: IMPORT SAVE says to quit first (toast: %s), no picker' % r['toast'], r['toast'] == 'QUIT TO TITLE FIRST' and 'importSave' not in calls)
        else:
            check(tag + ': IMPORT SAVE opens the picker', calls == ['importSave'])
        walk_to(pg, 'EXPORT SAVE'); pg.evaluate("pad('ok')")
        check(tag + ': EXPORT SAVE opens the picker (also while paused)', pg.evaluate('__calls')[-1] == 'exportSave')
        if mode == 'launcher' and backup:
            # the app's call after the game took the file
            pg.evaluate('importAsk()'); pg.wait_for_timeout(100)
            r = rows(pg)
            check('after the check: the question ' + str(r['confirm']), r['confirm'] == 'REPLACE SAVE AND STATES?')
            pg.screenshot(path=f'{OUT}/import_ask.png')
            pg.evaluate("pad('ok')")                     # NO is where the cursor starts
            check('NO by default: importCancel', pg.evaluate('__calls')[-1] == 'importCancel' and rows(pg)['confirm'] is None)
            pg.evaluate('importAsk()'); pg.evaluate("pad('back')")
            check('BACK: importCancel', pg.evaluate('__calls')[-1] == 'importCancel')
            pg.evaluate('importAsk()'); pg.evaluate("pad('right')"); pg.evaluate("pad('ok')")
            check('YES: importConfirm', pg.evaluate('__calls')[-1] == 'importConfirm')
            for m in ('CHECKING THE SAVE', 'THE GAME DOES NOT TAKE IT', 'TURN OFF SAVE COMPRESSION', 'COMPRESSED FILE IS DAMAGED'):
                pg.evaluate("toast(%s)" % json.dumps(m)); pg.wait_for_timeout(50)
            pg.wait_for_timeout(100); pg.screenshot(path=f'{OUT}/toast_longest.png')
        check(tag + ': no page errors ' + str(errs), not errs)
    b.close()
print('%d ok, %d failed; pictures in %s' % (ok, bad, OUT))
sys.exit(1 if bad else 0)
