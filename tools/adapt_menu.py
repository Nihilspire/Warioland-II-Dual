"""menu.js from Shantae Dual 0.60 to Wario Land 2 Dual 0.1 (each replacement must match exactly once)."""
import sys
P = '/home/claude/wl2-dual/app/assets/menu/menu.js'
s = open(P).read().replace('\r\n', '\n')


def rep(a, b):
    global s
    if s.count(a) != 1:
        sys.exit('expected 1, found %d: %r' % (s.count(a), a[:100]))
    s = s.replace(a, b)


def cut(a, b):
    global s
    i, j = s.find(a), s.find(b)
    assert i >= 0 and j > i and s.count(a) == 1, (a[:60], b[:60])
    s = s[:i] + s[j + len(b):]


rep('''/* menu.js - launcher and pause menu for Shantae Dual. Talks to MainActivity.Host (window.Host).
 * Drawn at Game Boy scale in the game's own font, inside the game's own text-box frames. */''',
    '''/* menu.js - launcher and pause menu for Wario Land 2 Dual. Talks to MainActivity.Host (window.Host).
 * Drawn at Game Boy scale in the game's own font (from the Chapter 1 card, taken on first start), inside the card's own
 * scroll frame, over the game's title screen as the player's ROM drew it (title.bin), carried out to the screen's width. */''')
rep('''  // 0.28: the menus made from the game's own screens (0.2-0.27, gbkit.js) are gone; this is the only look.
  // colours of the game's text box (CGB palette 7 after LCD colour correction) and Shantae's purple / gold
  var C = { white: '#f8f0e0', ink: '#f8e070', red: '#e0584a', dred: '#702830', purple: '#b070e8', dpurple: '#3a1858', night: '#180a28',
            gold: '#f8c048', grey: '#887898', lgrey: '#c8b8d8', green: '#78e098', yellow: '#f8e070', sel: '#5a2a78', teal: '#68d8f0' };''',
    '''  // Wario's gold and purple, the card's red-brown ink
  var C = { white: '#f8f8f0', ink: '#f8d850', red: '#e05038', dred: '#6a2818', purple: '#9868e0', dpurple: '#2a1850', night: '#100818',
            gold: '#f8c838', grey: '#8878a0', lgrey: '#d0c8e0', green: '#80e070', yellow: '#f8e070', sel: '#5030a0', teal: '#70d8f8' };''')
rep('''      if (info.recomp) sub('RECOMP', 'recomp');
''', '')
cut('''    } else if (page === 'recomp') {               // the recomp's changes to the game, on as upstream has them''',
    '''      opt('TEXT', { 0: 'ORIGINAL', 10: 'INSTANT' }[s.rc_text_speed] || 'INSTANT', function (d) { cycle('rc_text_speed', ['0', '10'], d); });
      backRow();
''')
rep('''      if (!info.recomp) {                               // gambatte's: the recomp draws its own way
        opt('COLORS', { lcd: 'GBC LCD', vivid: 'VIVID' }[s.color] || 'GBC LCD', function (d) { cycle('color', ['lcd', 'vivid'], d); });
        opt('ALL SPRITES', onoff(s.allSprites !== false), function () { set('allSprites', !(s.allSprites !== false)); });
      }
      if (!info.linux) opt('WIDE VIEW', onoff(s.wideView !== false), function () { set('wideView', !(s.wideView !== false)); });
      if (info.recomp) opt('VIEW SIZE', { 144: 'NORMAL', 180: 'LARGER', 216: 'LARGEST' }[s.viewRows] || 'NORMAL', function (d) { cycle('viewRows', ['144', '180', '216'], d); });''',
    '''      opt('COLORS', { lcd: 'GBC LCD', vivid: 'VIVID' }[s.color] || 'GBC LCD', function (d) { cycle('color', ['lcd', 'vivid'], d); });
      opt('ALL SPRITES', onoff(s.allSprites !== false), function () { set('allSprites', !(s.allSprites !== false)); });
      if (!info.linux) opt('WIDE VIEW', onoff(s.wideView !== false), function () { set('wideView', !(s.wideView !== false)); });''')
rep('''      // 0.48: the Link screen's tabs, gear, dance rows and small buttons bigger, for small screens (N.buttons() on the page)''',
    '''      // the Link screen's tabs and small buttons bigger, for small screens (N.buttons() on the page)''')
rep('''      var srcs = ['game', 'synth', 'off'], names = { game: 'TITLE THEME', synth: 'SEQUIN NIGHTS', off: 'OFF' };
      if (!info.assets) { srcs = ['synth', 'off']; }
      var cur = s.music === false ? 'off' : (s.musicSrc === 'synth' || !info.assets ? 'synth' : 'game');''',
    '''      var srcs = ['game', 'off'], names = { game: 'TITLE THEME', off: 'OFF' };
      if (!info.assets) srcs = ['off'];
      var cur = s.music === false || !info.assets ? 'off' : 'game';''')
rep('''      opt('GBA MODE', onoff(s.gbaMode !== false), function () {
        set('gbaMode', !(s.gbaMode !== false));
        if (info.mode === 'pause') toast('TAKES EFFECT AFTER RESET');
      });
      rows.push({ head: 'GBA: BRIGHTER + TINKERBAT', note: true });
''', '')
rep('''        rows.push({ label: 'RECORD TITLE MUSIC', value: 'GO', fn: function () {''',
    '''        rows.push({ label: 'READ THE ROM AGAIN', value: 'GO', fn: function () {''')
rep('''      rows.push({ head: 'SHANTAE DUAL ' + (info.version || ''), note: true });''',
    '''      rows.push({ head: 'WARIO LAND 2 DUAL ' + (info.version || ''), note: true });
      rows.push({ head: 'GAMBATTE (GPL V2)', note: true });''')
rep('''      opt('INFINITE HEARTS', onoff(s.codeHearts), function () { set('codeHearts', !s.codeHearts); });
      opt('INFINITE GEMS', onoff(s.codeGems), function () { set('codeGems', !s.codeGems); });
      var act = function (label, what) { rows.push({ label: label, value: 'GO', fn: function () { toast(H0.dev(what)); } }); };
      act('10 OF EVERY ITEM', 'items');
      act('ALL DANCES + STONES', 'dances');
      act('REFILL HEARTS', 'refill');
      act('ADD A HEART', 'hearts');
      act('ADD 4 WARP SQUIDS', 'squids');
      act('9 LIVES', 'lives');
      sub('ROOM WARP', 'warp');
      rows.push({ head: '3D VIEW (LEVEL ROOMS)', note: true });
      opt('3D VIEW', onoff(s.view3d), function () { set('view3d', !s.view3d); });
      opt('3D CAMERA', CAM_NAMES[s.cam3d] || 'FLAT', function (d) { cycle('cam3d', Object.keys(CAM_NAMES), d); });
      backRow();
    } else if (page === 'warp') {                      // map ids the game starts at (SHANTAE-RAM.md, "Dev room warp")
      WARPS.forEach(function (w) {
        if (typeof w === 'string') { rows.push({ head: w, note: true }); return; }
        rows.push({ label: w[1], value: w[0], fn: function () {
          if (info.mode !== 'pause') { toast('START A GAME FIRST'); return; }
          var m = H0.dev('warp:' + w[0]); toast(m); if (m === 'WARPED') H0.resume();
        } });
      });''',
    '''      opt('999 COINS IN A STAGE', onoff(s.codeCoins), function () { set('codeCoins', !s.codeCoins); });
      var act = function (label, what) { rows.push({ label: label, value: 'GO', fn: function () { toast(H0.dev(what)); } }); };
      act('99999 COINS', 'coins');
      act('ALL STAGES OPEN', 'unlock');
      sub('STAGE WARP', 'warp');
      backRow();
    } else if (page === 'warp') {                      // the game's own stage select: stage number, then A (WL2-RAM.md "Warps")
      rows.push({ head: 'FROM THE STAGE SELECT', note: true });
      WARPS.forEach(function (w) {
        if (typeof w === 'string') { rows.push({ head: w, note: true }); return; }
        rows.push({ label: w[1], value: w[0], fn: function () {
          if (info.mode !== 'pause') { toast('START A GAME FIRST'); return; }
          var m = H0.dev('warp:' + w[0]); toast(m); if (m === 'WARPING') H0.resume();
        } });
      });''')
cut('''  // Dev room warp destinations: map id (hex) -> where the game starts. Checked in the desktop driver: the playable ones''',
    '''  var CAM_NAMES = { FLAT: 'FLAT', TILT: 'TILT', LOW: 'LOW', SIDE: 'SIDE', HIGH: 'HIGH ANGLE', CLOSE: 'CLOSE', CYCLE: 'CYCLE ALL' };
''')
rep('''  var KONAMI = ['up', 'up', 'down', 'down', 'left', 'right', 'left', 'right', 'back', 'ok'], kon = 0;''',
    '''  // Stage numbers ($D510) in the game's order, chapters 1-5 then the hidden ones (WL2-RAM.md "Stages")
  var WARPS = (function () {
    var w = [], ch = ['1', '2', '3', '4', '5'], hid = ['?1', '?2', '?3', '?5', '?4'];
    for (var i = 0; i < 0x32; i++) {
      if (i % 5 === 0) w.push(i < 25 ? 'CHAPTER ' + ch[i / 5] : 'HIDDEN ' + hid[(i - 25) / 5]);
      w.push([(i < 16 ? '0' : '') + i.toString(16).toUpperCase(), (i < 25 ? ch[Math.floor(i / 5)] : hid[Math.floor((i - 25) / 5)]) + '-' + (i % 5 + 1)]);
    }
    w.push('EXTRA', ['32', 'TIME ATTACK']);
    return w;
  })();
  var KONAMI = ['up', 'up', 'down', 'down', 'left', 'right', 'left', 'right', 'back', 'ok'], kon = 0;''')
rep('''    if (!on) { set('codeHearts', false); set('codeGems', false); set('view3d', false); }''',
    '''    if (!on) set('codeCoins', false);''')
# backdrop: the captured title, widened by its own edge colours
cut('''  // Night over Sequin Land: twinkling sparkles, a crescent moon and a skyline of domes (drawn here, not from the game).''',
    '''  function circle(x, cx, cy, rad) { for (var dy = -rad; dy <= rad; dy++) { var w = Math.round(Math.sqrt(rad * rad - dy * dy)); x.fillRect(Math.round(cx - w), Math.round(cy + dy), 2 * w, 1); } }
''')
rep('''  function cursor(x, y) {                          // a beating heart from the game's own HUD icons
    var beat = (tick >> 2) % 4 === 0;
    G.glyph(ctx, G.ICON.HEART, x, y, C.red, '#f8a0a8', 1);
    if (beat) G.glyph(ctx, G.ICON.HEART, x, y - 1, C.red, '#f8a0a8', 1);
  }''',
    '''  // The backdrop: the title screen as the player's ROM drew it on first start (Host.title(): 160 x 144 RGB565), at 1:1 near
  // the top, each row carried out to the screen's edges in its own edge colour (the logo's band, the sea), and the last row
  // on down. Without a capture, the sea's colour alone.
  var back = null, backW = 0, backH = 0, titlePx = null;
  function titlePixels() {
    if (titlePx !== null) return titlePx;
    var b = G.b64(H0.title ? H0.title() : '');
    if (b.length !== 160 * 144 * 2) return (titlePx = false);
    titlePx = new Uint8ClampedArray(160 * 144 * 4);
    for (var i = 0; i < 160 * 144; i++) {
      var v = b[i * 2] | b[i * 2 + 1] << 8;
      titlePx[i * 4] = (v >> 11) << 3; titlePx[i * 4 + 1] = ((v >> 5) & 63) << 2; titlePx[i * 4 + 2] = (v & 31) << 3; titlePx[i * 4 + 3] = 255;
    }
    return titlePx;
  }
  function backdrop() {
    if (back && backW === W && backH === H) return back;
    back = document.createElement('canvas'); back.width = W; back.height = H; backW = W; backH = H;
    var x = back.getContext('2d'), px = titlePixels();
    if (!px) { x.fillStyle = '#88d0e8'; x.fillRect(0, 0, W, H); return back; }
    var img = x.createImageData(W, H), d = img.data, ox = Math.round((W - 160) / 2), oy = H > W ? Math.round((H - 144) / 3) : 4;
    for (var yy = 0; yy < H; yy++) {
      var ty = Math.max(0, Math.min(143, yy - oy));
      for (var xx = 0; xx < W; xx++) {
        var tx = Math.max(0, Math.min(159, xx - ox)), s = (ty * 160 + tx) * 4, o = (yy * W + xx) * 4;
        d[o] = px[s]; d[o + 1] = px[s + 1]; d[o + 2] = px[s + 2]; d[o + 3] = 255;
      }
    }
    x.putImageData(img, 0, 0);
    return back;
  }
  window.onAssets = function () { titlePx = null; back = null; refreshInfo(); build(); draw(); music(); };

  function cursor(x, y) {                          // a spinning coin
    var ph = (tick >> 2) % 4;
    if (ph === 1 || ph === 3) { ctx.fillStyle = C.gold; ctx.fillRect(x + 3, y, 2, 8); return; }
    G.glyph(ctx, G.ICON.GEM, x, y, C.gold, null, 1);
  }''')
rep('''  window.onAssets = function () { refreshInfo(); build(); draw(); music(); };''', '')
rep('''    ctx.drawImage(skyline(), 0, 0);
    stars.forEach(function (st) {
      var ph = (tick + st[3]) % 48;
      if (ph < 36) {
        ctx.fillStyle = [C.gold, C.white, C.purple, '#f898c8'][st[2]];
        var sx = Math.floor(st[0] * W), sy = Math.floor(st[1] * H);
        ctx.fillRect(sx, sy, 1, 1);
        if (ph > 14 && ph < 22) { ctx.fillRect(sx - 1, sy, 3, 1); ctx.fillRect(sx, sy - 1, 1, 3); }
      }
    });
    var cx = W / 2, y = page === 'states' ? 6 : 12;
    if (page === 'main' && info.mode !== 'pause') {
      G.textC(ctx, 'Shantae', cx + 2, y + 6, C.dred, 3);
      G.textC(ctx, 'Shantae', cx, y + 4, C.gold, 3);
      G.textC(ctx, 'DUAL', cx, y + 32, C.purple, 2);
      y += 54;
      var rom = info.rom || {};
      var romLine = !rom.present ? 'NO ROM SELECTED' : rom.ok ? 'SHANTAE (USA) - OK' : 'UNKNOWN ROM ' + (rom.crc || '').toUpperCase();
      G.textC(ctx, romLine, cx, y, !rom.present ? C.red : rom.ok ? C.green : C.yellow);
      y += 14;
    } else {''',
    '''    ctx.drawImage(backdrop(), 0, 0);
    if (page !== 'main' || info.mode === 'pause') { ctx.fillStyle = 'rgba(16,8,24,0.72)'; ctx.fillRect(0, 0, W, H); }
    var cx = W / 2, y = page === 'states' ? 6 : 12;
    if (page === 'main' && info.mode !== 'pause') {
      var rom = info.rom || {}, title = titlePixels();
      y = (H > W ? Math.round((H - 144) / 3) : 4) + (title ? 46 : 0);
      if (!title) { G.textC(ctx, 'WARIO LAND II', cx + 1, y + 13, C.dred, 2); G.textC(ctx, 'WARIO LAND II', cx, y + 12, C.gold, 2); y += 30; }
      G.textC(ctx, 'DUAL', cx + 1, y + 1, C.night, 2);
      G.textC(ctx, 'DUAL', cx, y, C.purple, 2);
      y += 20;
      var romLine = !rom.present ? 'NO ROM SELECTED' : rom.ok ? 'WARIO LAND II - OK' : 'UNKNOWN ROM ' + (rom.crc || '').toUpperCase();
      var rw = romLine.length * 8 + 8;
      ctx.fillStyle = 'rgba(16,8,24,0.6)'; ctx.fillRect(Math.round(cx - rw / 2), y - 2, rw, 12);
      G.textC(ctx, romLine, cx, y, !rom.present ? C.red : rom.ok ? C.green : C.yellow);
      y += 14;
      y = Math.max(y, H - 26 - (rows.length * 16 + 14) - 16);     // the card sits low, the logo and island clear
    } else {''')
rep('''                    dev: 'PLAYTEST CODES', warp: 'ROOM WARP' }[page] || '';''',
    '''                    dev: 'PLAYTEST CODES', warp: 'STAGE WARP' }[page] || '';''')
rep('''    } else if (im === false) G.textC(ctx, w >= 60 ? 'Shantae' : 'S', x + w / 2, y + Math.floor(h / 2) - 4, '#5a3a6a');   // no picture: the logo, dimmed''',
    '''    } else if (im === false) G.textC(ctx, w >= 60 ? 'WARIO' : 'W', x + w / 2, y + Math.floor(h / 2) - 4, '#5a3a6a');   // no picture: the name, dimmed''')
rep('''    ctx.drawImage(skyline(), 0, 0);
    var cx = W / 2, y = Math.round(H / 2 - 40), p = Math.max(0, Math.min(100, info.extractPct | 0));
    G.textC(ctx, 'Shantae', cx + 2, y - 30, C.dred, 3);
    G.textC(ctx, 'Shantae', cx, y - 32, C.gold, 3);
    var fw = 26, fx = Math.round(cx - fw * 4);
    G.frame(ctx, fx, y, fw, 9, BOX);
    G.textC(ctx, 'RECORDING THE TITLE', cx, y + 12, C.white);
    G.textC(ctx, 'THEME FROM YOUR ROM...', cx, y + 24, C.ink);
    for (var i = 0; i < 10; i++) {                       // ten HUD hearts fill up
      var full = p >= (i + 1) * 10, half = !full && p > i * 10;
      var hx = Math.round(cx - 40 + i * 8), hy = y + 42;
      G.glyph(ctx, full || (half && (tick >> 2) % 2) ? G.ICON.HEART : G.ICON.HEART0, hx, hy, C.red, '#f8a0a8');
    }''',
    '''    ctx.fillStyle = '#88d0e8'; ctx.fillRect(0, 0, W, H);
    var cx = W / 2, y = Math.round(H / 2 - 40), p = Math.max(0, Math.min(100, info.extractPct | 0));
    G.textC(ctx, 'WARIO LAND II', cx + 1, y - 27, C.dred, 2);
    G.textC(ctx, 'WARIO LAND II', cx, y - 28, C.gold, 2);
    var fw = 26, fx = Math.round(cx - fw * 4);
    G.frame(ctx, fx, y, fw, 9, BOX);
    G.textC(ctx, 'READING YOUR ROM:', cx, y + 12, C.white);
    G.textC(ctx, 'TITLE THEME AND FONT', cx, y + 24, C.ink);
    for (var i = 0; i < 10; i++) {                       // ten coins fill up
      var full = p >= (i + 1) * 10, half = !full && p > i * 10;
      var hx = Math.round(cx - 40 + i * 8), hy = y + 42;
      if (full || (half && (tick >> 2) % 2)) G.glyph(ctx, G.ICON.GEM, hx, hy, C.gold, null); else { ctx.fillStyle = '#5a4a3a'; ctx.fillRect(hx + 2, hy + 2, 4, 4); }
    }''')
open(P, 'w', newline='\n').write(s)
print('menu.js adapted')
