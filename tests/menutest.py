"""Renders the launcher and pause menu in headless Chromium with a mock Host: launcher (landscape and portrait), pause, SAVE
STATES, SETTINGS > DISPLAY, the Konami code, PLAYTEST CODES and STAGE WARP. The font and title come from the first-start
capture in $WL2_WORK/extract (game art: the pictures go to $WL2_WORK/menu). Prints page errors per view."""
import base64, os, sys
from playwright.sync_api import sync_playwright

WORK = os.environ.get('WL2_WORK', '/home/claude/wl2-work')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
from linkfont import font_b64
OUT = WORK + '/menu'
os.makedirs(OUT, exist_ok=True)
FONT = font_b64(open(WORK + '/extract/card.bin', 'rb').read())
TITLE = base64.b64encode(open(WORK + '/extract/title.bin', 'rb').read()).decode()


def init(mode, extra=''):
    return """
var S={aspect:'square',bezels:true,wideView:true,integer:false,color:'lcd',allSprites:true,touch:'auto',padOpacity:70,split:'auto',swap:false,
  side:false,useExternal:true,layout:'second',linkButtons:100,skipLauncher:false,audio:true,overclock:true,music:true,devUnlock:false,codeCoins:false%s};
window.__toasts = [];
window.Host={ info:function(){return JSON.stringify({version:'0.1',mode:'%s',rom:{present:true,ok:true,crc:'047bdf80'},auto:true,assets:true,settings:S,
  screens:{how:'hinge'},linkShown:true,slots:[{n:1,time:Date.now()-3600e3},{n:2,time:0},{n:3,time:Date.now()},{n:4,time:0}]});},
  font:function(){return '%s';}, title:function(){return '%s';}, thumb:function(n){return '';}, set:function(k,v){S[k]=v==='true'?true:v==='false'?false:v;},
  binds:function(){return JSON.stringify([{name:'UP',keys:['DPAD UP']},{name:'B',keys:['A','Z']},{name:'A',keys:['B','X']}]);},
  rebind:function(){}, resume:function(){}, start:function(){}, save:function(){return true;}, load:function(){return true;}, quit:function(){},
  reset:function(){}, showLink:function(){}, titleMusic:function(){return true;}, dev:function(w){__toasts.push(w);return 'DONE';} };
""" % (extra, mode, FONT, TITLE)


with sync_playwright() as p:
    b = p.chromium.launch()
    for mode, w, h, name in (('launcher', 1920, 1080, 'launcher_1080'), ('launcher', 1280, 720, 'launcher_wide'), ('launcher', 900, 600, 'launcher'), ('launcher', 600, 900, 'launcher_portrait'), ('pause', 900, 600, 'pause')):
        pg = b.new_page(viewport={'width': w, 'height': h}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script(init(mode))
        pg.goto(f'file://{ROOT}/app/assets/menu/index.html'); pg.wait_for_timeout(600)
        pg.screenshot(path=f'{OUT}/{name}.png')
        if name == 'pause':
            pg.evaluate("pad('down')"); pg.evaluate("pad('ok')"); pg.wait_for_timeout(300)
            pg.screenshot(path=f'{OUT}/states.png')
            pg.evaluate("pad('back')"); pg.evaluate("pad('back')")
            for k in ['down', 'down', 'ok', 'ok']: pg.evaluate(f"pad('{k}')")     # SETTINGS > DISPLAY
            pg.wait_for_timeout(300); pg.screenshot(path=f'{OUT}/display.png')
        elif name == 'launcher':
            for k in ['up', 'up', 'down', 'down', 'left', 'right', 'left', 'right', 'back', 'ok']: pg.evaluate(f"pad('{k}')")
            pg.wait_for_timeout(200); pg.screenshot(path=f'{OUT}/konami.png')
            print('devUnlock after the code:', pg.evaluate('JSON.parse(Host.info()).settings.devUnlock'))
        print(name, 'errors', errs)
    # PLAYTEST CODES and STAGE WARP, in the pause menu with the codes unlocked
    pg = b.new_page(viewport={'width': 900, 'height': 600}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script(init('pause', ',devUnlock:true'))
    pg.goto(f'file://{ROOT}/app/assets/menu/index.html'); pg.wait_for_timeout(500)
    for k in ['down', 'down', 'ok']: pg.evaluate(f"pad('{k}')")                   # SETTINGS
    for k in ['down'] * 4 + ['ok']: pg.evaluate(f"pad('{k}')")                    # GAMEPLAY
    pg.wait_for_timeout(300); pg.screenshot(path=f'{OUT}/gameplay.png')
    for k in ['down', 'ok']: pg.evaluate(f"pad('{k}')")                           # ALT ROUTE NOTES on
    print('routeNotes after OK:', pg.evaluate('JSON.parse(Host.info()).settings.routeNotes'))
    pg.wait_for_timeout(200); pg.screenshot(path=f'{OUT}/gameplay_on.png')
    pg.evaluate("pad('up')")
    for k in ['down', 'down', 'ok']: pg.evaluate(f"pad('{k}')")                   # PLAYTEST CODES (under ALT ROUTE NOTES)
    pg.wait_for_timeout(300); pg.screenshot(path=f'{OUT}/dev.png')
    for k in ['down', 'down', 'down', 'ok']: pg.evaluate(f"pad('{k}')")           # STAGE WARP
    pg.wait_for_timeout(300); pg.screenshot(path=f'{OUT}/warp.png')
    for k in ['down', 'ok']: pg.evaluate(f"pad('{k}')")                           # 1-1
    print('dev calls', pg.evaluate('window.__toasts'), 'errors', errs)
    b.close()
print('pictures in', OUT)
