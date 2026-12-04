/* menu.js - launcher and pause menu for Wario Land 2 Dual. Talks to MainActivity.Host (window.Host).
 * Drawn at Game Boy scale in the game's own font (from the Chapter 1 card, taken on first start), inside the card's own
 * scroll frame, over the game's title screen as the player's ROM drew it (title.bin), carried out to the screen's width. */
(function () {
  'use strict';
  var G = GbGfx;
  var H0 = window.Host || {   // browser preview stub
    info: function () { return JSON.stringify({ version: 'dev', mode: 'launcher', rom: { present: false }, auto: false, settings: {}, slots: [], screens: {} }); },
    font: function () { return ''; }, binds: function () { return '[]'; }
  };
  var cv = document.getElementById('c'), ctx = cv.getContext('2d');
  var W = 256, H = 240, hidden = false, info = {}, page = 'main', sel = 0, scroll = 0, rows = [], tick = 0, toastMsg = '', toastT = 0;
  var thumbs = {}, binds = [], waiting = -1, confirm = null;
  var arm = null, stMsg = '', stMsgAt = 0, focus = 0, lastCol = 0;     // SAVE STATES (0.60): the armed button, the message, the d-pad's button
  // The stage card's colours: parchment in the scroll's frame, the rolls' maroon and pink, black ink, a dark maroon-brown
  // behind it (0.2-0.4: the card's grass green, which the user found harsh); Wario's yellow for titles and the coin cursor
  var C = { white: '#f8f8f0', paper: '#f0d0c0', paperD: '#d4a494', roll: '#a04858', rollD: '#561c2c', rollL: '#e89080',
            ink: '#200c0c', inkL: '#8a5450', gold: '#f8c838', red: '#e02828', grass: '#2e1d22',
            dred: '#561c2c', night: '#120a08', yellow: '#f8e070' };
  var BOX = { ink: C.rollL, red: C.rollD, fill: C.paper };

  // launcher music (music.js): only on the launcher, never over the game or the pause menu
  var Mu = window.Music || { play: function () {}, stop: function () {}, resume: function () {} };
  // MENU MUSIC: the game's own title theme (extracted, played by Android) or the 0.1 synth tune, launcher only.
  function music() {
    var s = info.settings || {}, on = info.mode === 'launcher' && s.music !== false && !info.extracting;
    var game = on && s.musicSrc !== 'synth' && H0.titleMusic && H0.titleMusic(true);
    if (!game && H0.titleMusic && !(on && s.musicSrc !== 'synth')) H0.titleMusic(false);
    if (on && !game) Mu.play(); else Mu.stop();
  }
  window.musicStop = function () { hidden = true; Mu.stop(); if (H0.titleMusic) H0.titleMusic(false); };
  window.musicStart = function () { hidden = false; refreshInfo(); music(); };

  function refreshInfo() {
    try { info = JSON.parse(H0.info()); } catch (e) { info = {}; }
    if (!G.hasFont()) { var f = G.b64(H0.font()); if (f.length >= 0x800) G.setFont(f); }
  }

  window.onExtract = function (p) { info.extractPct = p; draw(); };
  window.refresh = function () { refreshInfo(); build(); draw(); music(); };
  window.show = function (mode) { hidden = false; refreshInfo(); page = 'main'; sel = 0; scroll = 0; confirm = null; thumbs = {}; arm = null; stMsg = ''; build(); draw(); music(); };
  window.toast = function (m) { toastMsg = m; toastT = tick + 40; draw(); };
  window.onRebind = function () { waiting = -1; loadBinds(); build(); draw(); };

  // Square pixels (0.9, the user: "Keep pixels exactly square"): the canvas is the screen divided by a whole number, about
  // the SNES's 224 lines on the short side (1920 x 1080: 4, so 480 x 270), shown at exactly that many device pixels a
  // pixel and centred; the few device pixels left over stay black. 0.1-0.8 stretched 240 lines over the screen (4.5 on
  // 1080 lines: rows of 4 and 5 pixels).
  var SC = 1;
  function resize() {
    var dpr = window.devicePixelRatio || 1, pw = Math.round(innerWidth * dpr), ph = Math.round(innerHeight * dpr);
    SC = Math.max(1, Math.floor(Math.min(pw, ph) / 224));
    W = Math.max(1, Math.floor(pw / SC)); H = Math.max(1, Math.floor(ph / SC));
    cv.width = W; cv.height = H; ctx.imageSmoothingEnabled = false;
    cv.style.width = (W * SC / dpr) + 'px'; cv.style.height = (H * SC / dpr) + 'px';
    cv.style.left = (Math.floor((pw - W * SC) / 2) / dpr) + 'px'; cv.style.top = (Math.floor((ph - H * SC) / 2) / dpr) + 'px';
    draw();
  }
  function toCanvas(cxp, cyp) { var r = cv.getBoundingClientRect(); return [(cxp - r.left) * W / r.width, (cyp - r.top) * H / r.height]; }
  addEventListener('resize', resize);

  // ------------------------------------------------------------------ pages
  function set(k, v) { H0.set(k, String(v)); info.settings[k] = v; }
  function cycle(k, list, dir) {
    var i = list.indexOf(String(info.settings[k] == null ? list[0] : info.settings[k])); i = (i + (dir || 1) + list.length) % list.length; set(k, list[i]);
  }
  function onoff(v) { return v ? 'ON' : 'OFF'; }

  function build() {
    var s = info.settings || {}, rom = info.rom || {};
    rows = [];
    var opt = function (label, value, fn) { rows.push({ label: label, value: value, fn: fn }); };
    var sub = function (label, p) { rows.push({ label: label, value: '>', fn: function () { go(p); } }); };
    var backRow = function () { rows.push({ label: 'BACK', fn: back }); };
    if (page === 'main') {
      var pause = info.mode === 'pause';
      if (pause) {
        rows.push({ label: 'RESUME', fn: function () { H0.resume(); } });
        rows.push({ label: 'SAVE STATES', fn: function () { go('states'); } });     // one page, SAVE and LOAD on each card
        if (info.restart) rows.push({ label: 'RESTART STAGE', fn: function () { ask('START THIS STAGE AGAIN?', function () { H0.restart(); }); } });
        if (!info.linkShown) rows.push({ label: 'LINK SCREEN', fn: function () { H0.showLink(true); } });
        rows.push({ label: 'SETTINGS', fn: function () { go('settings'); } });
        rows.push({ label: 'RESET', fn: function () { ask('RESET THE GAME?', function () { H0.reset(); }); } });
        rows.push({ label: 'QUIT TO TITLE', fn: function () { H0.quit(); } });
      } else {
        if (rom.present && info.auto) rows.push({ label: 'CONTINUE', fn: function () { H0.start(true); } });
        if (rom.present) rows.push({ label: info.auto ? 'NEW GAME' : 'START', fn: function () {
          if (info.auto) ask('START OVER? CONTINUE DATA STAYS', function () { H0.start(false); }); else H0.start(false);
        } });
        if (rom.present) rows.push({ label: 'LOAD STATE', fn: function () { go('states'); } });    // the same page, SAVE dim
        else rows.push({ label: 'SELECT ROM', fn: function () { H0.pickRom(); } });
        rows.push({ label: 'SETTINGS', fn: function () { go('settings'); } });
        rows.push({ label: 'EXIT', fn: function () { H0.exit(); } });
      }
    } else if (page === 'states') {
      // drawn and driven by statesPage() / statesPad(): four cards and BACK, no rows
    } else if (page === 'settings') {             // categories
      sub('DISPLAY', 'display');
      sub('SCREENS', 'screens');
      sub('CONTROLS', 'controls');
      sub('SOUND', 'sound');
      sub('GAMEPLAY', 'gameplay');
      sub('SYSTEM', 'system');
      backRow();
    } else if (page === 'display') {
      opt('SHAPE', { square: '10:9', stretch: 'STRETCH' }[s.aspect] || '10:9', function (d) { cycle('aspect', ['square', 'stretch'], d); });
      opt('INTEGER SCALE', onoff(s.integer), function () { set('integer', !s.integer); });
      opt('COLORS', { lcd: 'GBC LCD', vivid: 'VIVID' }[s.color] || 'GBC LCD', function (d) { cycle('color', ['lcd', 'vivid'], d); });
      opt('ALL SPRITES', onoff(s.allSprites !== false), function () { set('allSprites', !(s.allSprites !== false)); });
      if (!info.linux) opt('WIDE VIEW', onoff(s.wideView !== false), function () { set('wideView', !(s.wideView !== false)); });
      // enemies wake at the wide picture's outer edge, not 16 px past the Game Boy's (a small change to the game: wake.c)
      if (!info.linux && s.wideView !== false) opt('ENEMIES AT THE EDGE', onoff(s.wakeEdge !== false), function () { set('wakeEdge', !(s.wakeEdge !== false)); });
      if (!info.linux) opt('16:9 BORDERS', onoff(s.bezels), function () { set('bezels', !s.bezels); });
      opt('SHOW FPS', onoff(s.stats), function () { set('stats', !s.stats); });
      backRow();
    } else if (page === 'screens') {
      if (!info.linux) opt('LAYOUT', { second: 'SECOND SCREEN', single: 'SINGLE SCREEN' }[s.layout] || 'SECOND SCREEN', function (d) { cycle('layout', ['second', 'single'], d); });
      // the Link screen's tabs and small buttons bigger, for small screens (N.buttons() on the page)
      if (!info.linux) opt('LINK BUTTONS', { 100: 'NORMAL', 150: 'LARGE', 200: 'LARGER' }[s.linkButtons] || 'NORMAL', function (d) { cycle('linkButtons', ['100', '150', '200'], d); });
      if (info.linux || s.layout !== 'single') {        // on one screen the rest don't apply
        if (!info.linux) opt('SPLIT', { auto: 'AUTO', off: 'OFF', lr: 'SIDE BY SIDE', tb: 'TOP + BOTTOM' }[s.split] || 'AUTO', function (d) { cycle('split', ['auto', 'off', 'lr', 'tb'], d); });
        if (!info.linux && (s.split === 'lr' || s.split === 'tb')) opt('HINGE GAP', (s.gap || 0) + 'DP', function (d) { cycle('gap', ['0', '16', '26', '34', '40'], d); });
        opt('SWAP SCREENS', onoff(s.swap), function () { set('swap', !s.swap); });
        if (!info.linux) opt('LINK SIDE PANEL', onoff(s.side), function () { set('side', !s.side); });
        if (!info.linux) opt('SECOND DISPLAY', onoff(s.useExternal), function () { set('useExternal', !s.useExternal); });
      }
      backRow();
    } else if (page === 'controls') {
      if (!info.linux) opt('TOUCH PAD', String(s.touch || 'auto').toUpperCase(), function (d) { cycle('touch', ['auto', 'on', 'off'], d); });
      if (!info.linux) opt('PAD OPACITY', (s.padOpacity || 70) + '%', function (d) {
        var v = (s.padOpacity || 70) + 10 * (d || 1); if (v > 100) v = 20; if (v < 20) v = 100; set('padOpacity', v); });
      rows.push({ label: 'CONTROLLER BUTTONS', value: '>', fn: function () { loadBinds(); go('buttons'); } });
      backRow();
    } else if (page === 'sound') {
      opt('GAME SOUND', onoff(s.audio), function () { set('audio', !s.audio); });
      var srcs = ['game', 'off'], names = { game: 'TITLE THEME', off: 'OFF' };
      if (!info.assets) srcs = ['off'];
      var cur = s.music === false || !info.assets ? 'off' : 'game';
      opt('MENU MUSIC', names[cur], function (d) {
        var i = (srcs.indexOf(cur) + (d || 1) + srcs.length) % srcs.length, v = srcs[i];
        set('music', v !== 'off'); if (v !== 'off') set('musicSrc', v);
        music();
      });
      backRow();
    } else if (page === 'gameplay') {
      opt('NO SLOWDOWN', onoff(s.overclock !== false), function () { set('overclock', !(s.overclock !== false)); });
      // the Link MAP says how a stage can lead to another chapter (link.js NOTES); off by default: they give the secrets away
      opt('ALT ROUTE NOTES', onoff(s.routeNotes), function () { set('routeNotes', !s.routeNotes); });
      if (s.devUnlock) sub('PLAYTEST CODES', 'dev');
      backRow();
    } else if (page === 'system') {
      rows.push({ label: rom.present ? 'CHANGE ROM' : 'SELECT ROM', value: '>', fn: function () { H0.pickRom(); } });
      opt('SKIP LAUNCHER', onoff(s.skipLauncher), function () { set('skipLauncher', !s.skipLauncher); });
      if (info.assets || info.extracting) {
        rows.push({ label: 'READ THE ROM AGAIN', value: 'GO', fn: function () {
          if (info.mode === 'pause') { toast('QUIT TO TITLE FIRST'); return; }
          ask('RECORD IT AGAIN?', function () { H0.extractAgain(); });
        } });
      }
      rows.push({ head: 'WARIO LAND 2 DUAL ' + (info.version || ''), note: true });
      rows.push({ head: 'GAMBATTE (GPL V2)', note: true });
      backRow();
    } else if (page === 'dev') {
      rows.push({ head: 'CHEATS FOR TESTING', note: true });
      opt('999 COINS IN A STAGE', onoff(s.codeCoins), function () { set('codeCoins', !s.codeCoins); });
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
      });
      backRow();
    } else if (page === 'buttons') {
      binds.forEach(function (b, i) {
        rows.push({ label: b.name, value: waiting === i ? 'PRESS A BUTTON' : (b.keys.length ? b.keys.join(' ') : '-'), fn: function () {
          waiting = i; H0.rebind(i); build();
        } });
      });
      rows.push({ label: 'RESET TO DEFAULT', fn: function () { H0.resetBinds(); loadBinds(); build(); toast('DEFAULTS RESTORED'); } });
      backRow();
    }
    var first = firstSelectable(); if (sel < first || sel >= rows.length || rows[sel].head) sel = first;
  }
  function loadBinds() { try { binds = JSON.parse(H0.binds()); } catch (e) { binds = []; } }
  function firstSelectable() { for (var i = 0; i < rows.length; i++) if (!rows[i].head) return i; return 0; }
  var stack = [];
  function go(p) {
    stack.push([page, sel]); page = p; sel = 0; scroll = 0; refreshInfo(); build();
    if (p === 'states') { arm = null; stMsg = ''; focus = firstFocus(); }
  }
  function back() {
    if (waiting >= 0) { waiting = -1; H0.cancelRebind(); build(); return; }
    if (confirm) { confirm = null; return; }
    if (page === 'states' && arm) { arm = null; return; }                 // with a button armed, BACK (B or the button) only disarms
    if (page === 'states') stMsg = '';
    if (!stack.length) { if (info.mode === 'pause') H0.resume(); return; }
    var s = stack.pop(); page = s[0]; sel = s[1]; refreshInfo(); build();
  }
  function ask(q, fn) { confirm = { q: q, fn: fn, sel: 1 }; }

  // ------------------------------------------------------------------ input
  // Konami code on the launcher's main screen (up up down down left right left right B A) shows or hides the playtest
  // codes. Hidden, they are also switched off.
  // Stage numbers ($D510) in the game's order, chapters 1-5 then the hidden ones (WL2-RAM.md "Stages")
  var WARPS = (function () {
    var w = [], ch = ['1', '2', '3', '4', '5'], hid = ['?1', '?2', '?3', '?5', '?4'];
    for (var i = 0; i < 0x32; i++) {
      if (i % 5 === 0) w.push(i < 25 ? 'CHAPTER ' + ch[i / 5] : 'HIDDEN ' + hid[(i - 25) / 5]);
      w.push([(i < 16 ? '0' : '') + i.toString(16).toUpperCase(), (i < 25 ? ch[Math.floor(i / 5)] : hid[Math.floor((i - 25) / 5)]) + '-' + (i % 5 + 1)]);
    }
    w.push('EXTRA', ['32', 'TIME ATTACK']);
    return w;
  })();
  var KONAMI = ['up', 'up', 'down', 'down', 'left', 'right', 'left', 'right', 'back', 'ok'], kon = 0;
  function konami(k) {
    if (page !== 'main' || info.mode === 'pause' || confirm) { kon = 0; return false; }
    if (k === KONAMI[kon]) kon++; else kon = k === 'up' ? (kon === 2 ? 2 : 1) : 0;
    if (kon < KONAMI.length) return false;
    kon = 0;
    var on = !(info.settings || {}).devUnlock;
    set('devUnlock', on);
    if (!on) set('codeCoins', false);
    toast(on ? 'PLAYTEST CODES UNLOCKED' : 'PLAYTEST CODES HIDDEN');
    return true;
  }
  window.pad = function (k) {
    Mu.resume();
    if (info.extracting) { refreshInfo(); draw(); return; }
    if (konami(k)) { refreshInfo(); build(); draw(); return; }      // the final A doesn't also pick a menu item
    if (confirm) {
      if (k === 'left' || k === 'right' || k === 'up' || k === 'down') confirm.sel ^= 1;
      else if (k === 'ok') { var c = confirm; confirm = null; if (c.sel === 0) c.fn(); }
      else if (k === 'back') confirm = null;
      draw(); return;
    }
    if (waiting >= 0) { if (k === 'back') back(); draw(); return; }
    if (page === 'states') { statesPad(k); refreshInfo(); build(); draw(); return; }
    if (k === 'up' || k === 'down') {
      var d = k === 'up' ? -1 : 1, i = sel;
      do { i = (i + d + rows.length) % rows.length; } while (rows[i].head && i !== sel);
      sel = i;
    } else if (k === 'ok') { var r = rows[sel]; if (r && r.fn) r.fn(1); }
    else if (k === 'left' || k === 'right') { var r2 = rows[sel]; if (r2 && r2.value && r2.value !== '>' && r2.value !== 'GO' && r2.fn && page !== 'main') r2.fn(k === 'left' ? -1 : 1); }
    else if (k === 'back') back();
    refreshInfo(); build(); draw();
  };

  var hit = [];
  cv.addEventListener('pointerdown', function (e) {
    Mu.resume();
    if (info.extracting) return;
    var p = toCanvas(e.clientX, e.clientY), x = p[0], y = p[1];
    for (var i = hit.length - 1; i >= 0; i--) {
      var b = hit[i];
      if (x >= b.x && x < b.x + b.w && y >= b.y && y < b.y + b.h) { b.fn(x - b.x < b.w / 3 ? -1 : 1); refreshInfo(); build(); draw(); return; }
    }
    if (page === 'states' && arm) { arm = null; draw(); }                 // a tap on nothing clears the arm
  });
  var startY = null;
  cv.addEventListener('touchstart', function (e) { startY = e.touches[0].clientY; }, { passive: true });
  cv.addEventListener('touchmove', function (e) {
    if (startY == null) return;
    var dy = (e.touches[0].clientY - startY) * H / cv.getBoundingClientRect().height;
    if (Math.abs(dy) > 12) { scroll = Math.max(0, scroll - Math.sign(dy)); startY = e.touches[0].clientY; draw(); }
  }, { passive: true });

  // ------------------------------------------------------------------ drawing

  // The backdrop: an island in a pale sea in pixel art drawn here (scene.js; 0.9, after the title's island; 0.7-0.8 a sunset
  // over a pirate sea), with the game's logo cut from the title screen the player's ROM drew on first start (Host.title():
  // 160 x 144 RGB565), as the Link page's quiet screen cuts it. 0.1-0.6 showed the whole title screen.
  var logo = null;
  function makeLogo() {
    if (logo !== null) return logo;
    var b = G.b64(H0.title ? H0.title() : '');
    if (b.length !== 160 * 144 * 2) return (logo = false);
    var rows = 48, n = 160 * rows, px = new Uint16Array(n), counts = {}, key = 0, best = 0;
    for (var i = 0; i < n; i++) { px[i] = b[i * 2] | b[i * 2 + 1] << 8; counts[px[i]] = (counts[px[i]] || 0) + 1; }
    for (var k in counts) if (counts[k] > best) { best = counts[k]; key = +k; }      // the banner's white
    var lineRow = [], inRows = 0, colInk = [], clear = new Uint8Array(n), queue = [];
    for (var r = 0; r < rows; r++) {
      var c1 = 0; for (var q = 0; q < 160; q++) if (px[r * 160 + q] !== key) c1++;
      lineRow[r] = c1 >= 144; if (!lineRow[r]) inRows++;
    }
    for (var q2 = 0; q2 < 160; q2++) {
      var m2 = 0; for (var r2 = 0; r2 < rows; r2++) if (!lineRow[r2] && px[r2 * 160 + q2] !== key) m2++;
      colInk[q2] = m2 >= inRows * 0.9;
    }
    for (var j = 0; j < n; j++) if (lineRow[(j / 160) | 0] || colInk[j % 160]) { clear[j] = 1; queue.push(j); }
    while (queue.length) {
      var p = queue.pop(), x0 = p % 160, nb = [x0 > 0 ? p - 1 : -1, x0 < 159 ? p + 1 : -1, p - 160, p + 160];
      for (var e = 0; e < 4; e++) { var o = nb[e]; if (o >= 0 && o < n && !clear[o] && px[o] === key) { clear[o] = 1; queue.push(o); } }
    }
    var img = document.createElement('canvas'); img.width = 160; img.height = rows;
    var x = img.getContext('2d'), d = x.createImageData(160, rows), minX = 160, maxX = 0, minY = rows, maxY = 0;
    for (var j2 = 0; j2 < n; j2++) {
      if (clear[j2]) continue;
      var c = px[j2], o2 = j2 * 4, xx = j2 % 160, yy = (j2 / 160) | 0;
      d.data[o2] = (c >> 11) << 3; d.data[o2 + 1] = ((c >> 5) & 63) << 2; d.data[o2 + 2] = (c & 31) << 3; d.data[o2 + 3] = 255;
      if (xx < minX) minX = xx; if (xx > maxX) maxX = xx; if (yy < minY) minY = yy; if (yy > maxY) maxY = yy;
    }
    x.putImageData(d, 0, 0);
    logo = maxX >= minX ? { img: img, x0: minX, y0: minY, w: maxX - minX + 1, h: maxY - minY + 1 } : false;
    return logo;
  }
  function backdrop(box) {                       // the scene (box: where its island goes), or the page's colour without scene.js
    if (window.WScene) WScene.draw(ctx, W, H, tick, box || { x: 0, y: 0, w: W, h: H });
    else { ctx.fillStyle = C.grass; ctx.fillRect(0, 0, W, H); }
  }
  /** The launcher's main page (0.9): wide screens put the logo, the ROM line and the list in a column on the left and the
   *  scene's island on the right; tall ones put the island between the ROM line and the list. */
  function mainLayout() {
    var Lg = makeLogo(), wide = W >= H * 1.3, port = H > W;
    var colW = wide ? Math.max(184, Math.round(W * 0.4)) : W, cx = Math.round(colW / 2);
    var cardTop = H - 26 - (rows.length * 16 + 14) - 16, y0 = port ? Math.round(H * 0.05) : 6;
    var room = wide ? Math.max(cardTop, y0 + 60) - y0 - 34 : Math.round(H * (port ? 0.16 : 0.22));
    var s = Lg ? Math.max(1, Math.min(Math.floor((colW - 16) / Lg.w), Math.floor(room / Lg.h))) : 0;
    var below = y0 + (Lg ? Lg.h * s + 15 : 50) + 14;              // under DUAL and the ROM line
    var box = wide ? { x: colW, y: 4, w: W - colW - 4, h: H - 20 } : { x: 4, y: below, w: W - 8, h: Math.max(40, cardTop - below) };
    return { Lg: Lg, s: s, cx: cx, y0: y0, box: box };
  }
  window.onAssets = function () { logo = null; refreshInfo(); build(); draw(); music(); };

  function cursor(x, y) {                          // a spinning coin
    var ph = (tick >> 2) % 4;
    if (ph === 1 || ph === 3) { ctx.fillStyle = C.gold; ctx.fillRect(x + 3, y, 2, 8); return; }
    G.glyph(ctx, G.ICON.GEM, x, y, C.gold, null, 1);
  }
  /** The selected row: a maroon roll (dark edge, maroon, the pink highlight) as on the card */
  function selBar(x, y, w, h) {
    ctx.fillStyle = C.rollD; ctx.fillRect(x, y, w, h);
    ctx.fillStyle = C.roll; ctx.fillRect(x + 1, y + 1, w - 2, h - 2);
    ctx.fillStyle = C.rollL; ctx.fillRect(x + 2, y + 1, w - 4, 1);
  }

  function draw() {
    hit = [];
    if (info.extracting) { drawExtract(); return; }
    var isMain = page === 'main' && info.mode !== 'pause', M = isMain ? mainLayout() : null;
    backdrop(M && M.box);
    if (!isMain) { ctx.fillStyle = 'rgba(46,29,34,0.92)'; ctx.fillRect(0, 0, W, H); }   // dark maroon-brown
    var cx = M ? M.cx : W / 2, y = page === 'states' ? 6 : 12;
    if (isMain) {
      var rom = info.rom || {}, Lg = M.Lg;
      y = M.y0;
      if (Lg) {                                   // the logo as big as fits in whole pixels (mainLayout)
        var s = M.s;
        ctx.drawImage(Lg.img, Lg.x0, Lg.y0, Lg.w, Lg.h, Math.round(cx - Lg.w * s / 2), y, Lg.w * s, Lg.h * s);
        y += Lg.h * s + 3;
        G.textC(ctx, 'DUAL', cx + 1, y + 1, C.dred);
        G.textC(ctx, 'DUAL', cx, y, C.gold);
        y += 12;
      } else {
        G.textC(ctx, 'WARIO LAND II', cx + 1, y + 13, C.dred, 2); G.textC(ctx, 'WARIO LAND II', cx, y + 12, C.gold, 2); y += 30;
        G.textC(ctx, 'DUAL', cx + 1, y + 1, C.dred, 2);
        G.textC(ctx, 'DUAL', cx, y, C.gold, 2);
        y += 20;
      }
      var romLine = !rom.present ? 'NO ROM SELECTED' : rom.ok ? 'WARIO LAND II - OK' : 'UNKNOWN ROM ' + (rom.crc || '').toUpperCase();
      var rw = romLine.length * 8 + 8;
      ctx.fillStyle = C.rollD; ctx.fillRect(Math.round(cx - rw / 2), y - 3, rw, 13);
      ctx.fillStyle = C.roll; ctx.fillRect(Math.round(cx - rw / 2) + 1, y - 2, rw - 2, 11);
      G.textC(ctx, romLine, cx, y, !rom.present ? C.yellow : rom.ok ? C.paper : C.yellow);
      y += 14;
      y = Math.max(y, H - 26 - (rows.length * 16 + 14) - 16);     // the card sits low, the logo and island clear
    } else {
      var title = { main: 'PAUSE', states: 'SAVE STATES', settings: 'SETTINGS', display: 'DISPLAY', screens: 'SCREENS',
                    controls: 'CONTROLS', buttons: 'CONTROLLER', sound: 'SOUND', gameplay: 'GAMEPLAY', system: 'SYSTEM',
                    dev: 'PLAYTEST CODES', warp: 'STAGE WARP' }[page] || '';
      G.textC(ctx, title, cx + 1, y + 1, C.dred, 2);
      G.textC(ctx, title, cx, y, C.gold, 2);
      y += 24;
    }
    if (page === 'states') { statesPage(y); finish(); return; }
    var centered = page === 'main', rowH = centered ? 16 : 12;
    if (page === 'settings') rowH = 14;
    var foot = page === 'main' && info.mode !== 'pause' ? 26 : 8;
    var maxRows = Math.max(1, Math.floor((H - y - foot - 16) / rowH));
    var visible = Math.min(rows.length, maxRows);
    var listW = centered ? Math.min(W - 32, 15 * 8 + 32) : Math.min(W - 16, 232);
    // frame around the list, in whole tiles
    var fw = Math.ceil((listW + 20) / 8), fh = Math.ceil((visible * rowH + 14) / 8);
    var fx = Math.round(cx - fw * 4), fy = Math.round(y + Math.max(0, (H - foot - y - fh * 8) / 2));
    G.frame(ctx, fx, fy, fw, fh, BOX);
    y = fy + 8 + Math.floor((fh * 8 - 14 - visible * rowH) / 2);
    if (sel < scroll) scroll = sel;
    if (sel >= scroll + visible) scroll = sel - visible + 1;
    scroll = Math.max(0, Math.min(scroll, Math.max(0, rows.length - visible)));
    var x0 = Math.round(cx - listW / 2);
    for (var i = scroll; i < rows.length && i < scroll + visible; i++) {
      var r = rows[i], yy = y + (i - scroll) * rowH, on = i === sel;
      if (r.note) { G.textC(ctx, r.head, cx, yy + 2, C.inkL); continue; }
      if (r.head) { G.text(ctx, r.head, x0, yy + 2, C.roll); continue; }
      if (centered) {                                  // the row under the cursor: a maroon roll with parchment letters
        if (on) { var bw = r.label.length * 8 + 36; selBar(Math.round(cx - bw / 2), yy - 2, bw, rowH - 3); }
        G.textC(ctx, r.label, cx, yy + 2, on ? C.paper : C.ink);
        if (on) cursor(Math.round(cx - r.label.length * 4) - 14, yy + 2);
      } else {
        if (on) selBar(x0 - 2, yy, listW + 4, rowH - 1);
        G.text(ctx, r.label, x0 + 10, yy + 2, on ? C.paper : C.ink);
        if (on) cursor(x0, yy + 2);
        if (r.value) {
          var v = r.value, maxc = Math.floor((listW - r.label.length * 8 - 26) / 8);
          if (v.length > maxc) v = v.substr(0, Math.max(1, maxc));
          G.textR(ctx, v, x0 + listW, yy + 2, waiting === i ? ((tick >> 3) % 2 ? C.gold : C.paper) : on ? C.gold : C.roll);
        }
      }
      (function (idx, rr) { hit.push({ x: x0 - 4, y: yy, w: listW + 8, h: rowH, fn: function (d) { sel = idx; if (rr.fn) rr.fn(d); } }); })(i, r);
    }
    if (scroll > 0) G.textC(ctx, '^', cx, fy - 9, C.gold);
    if (scroll + visible < rows.length) G.glyph(ctx, 0x76, cx - 4, fy + fh * 8 + 1, C.gold);
    finish();
  }
  function finish() {
    var cx = W / 2;
    if (page === 'main' && info.mode !== 'pause') {
      var sc = info.screens || {};
      ctx.fillStyle = C.rollD; ctx.fillRect(0, H - 13, W, 13);
      ctx.fillStyle = C.roll; ctx.fillRect(0, H - 12, W, 12);
      ctx.fillStyle = C.rollL; ctx.fillRect(0, H - 12, W, 1);
      G.text(ctx, 'v' + (info.version || ''), 4, H - 10, C.paper);
      var how = { hinge: 'DUAL SCREEN', split: 'SPLIT', external: '2ND DISPLAY', side: 'SIDE PANEL', single: 'ONE SCREEN' }[sc.how] || '';
      G.textR(ctx, how + (sc.source ? ' (' + String(sc.source).toUpperCase() + ')' : ''), W - 4, H - 10, C.paper);
      if (sc.size) G.textR(ctx, String(sc.model || '').toUpperCase().substr(0, 14) + ' ' + sc.size, W - 4, H - 22, C.rollD);
    }
    if (confirm) drawConfirm();
    if (toastT > tick) {
      var tw = Math.ceil((toastMsg.length * 8 + 20) / 8);
      var tx = Math.round(cx - tw * 4);
      G.frame(ctx, tx, H - 36, tw, 3, BOX);
      G.textC(ctx, toastMsg, cx, H - 28, C.ink);
    }
  }

  // ------------------------------------------------------------------ SAVE STATES (0.60, Dual Playbook 12-save-states.md)
  // One page, from the pause menu's SAVE STATES and the launcher's LOAD STATE: four cards (the picture, SLOT n, the date, SAVE
  // and LOAD) and BACK. SAVE on an empty slot saves at once; SAVE on a used slot and LOAD arm first (the button turns red and
  // reads SURE?), and a second tap on the same button acts. Any other button disarms and acts as its own first tap; BACK, a
  // tap on nothing or 3 s disarm. LOAD on an empty slot is dim, and so is every SAVE on the launcher (no game running; a load
  // there starts the game from that slot). A save stays on the page (SAVED TO SLOT n); a load closes the menu and the game
  // shows LOADED SLOT n (MainActivity). The d-pad moves between the eight buttons and BACK, A taps, B is BACK. The same
  // slot files as the Link page's cards: slot1-4.st and their .png pictures.
  var MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
  function when(t) {                     // [day, time] in local time: TODAY, YESTERDAY or NOV 3, and 9:05
    var d = new Date(t), now = new Date(), day0 = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
    var day = t >= day0 ? 'TODAY' : t >= day0 - 864e5 ? 'YESTERDAY' : MON[d.getMonth()] + ' ' + d.getDate();
    return [day, d.getHours() + ':' + (d.getMinutes() < 10 ? '0' : '') + d.getMinutes()];
  }
  function slotInfo(n) { var s = (info.slots || []).filter(function (q) { return q.n === n; })[0]; return { n: n, time: s && s.time ? s.time : 0 }; }
  function stCols() { return W > 3 * H ? 4 : H > W * 1.3 ? 1 : 2; }       // one row on a very wide pane, one column on a tall one
  function stLive(n, what) { return what === 'save' ? info.mode === 'pause' : !!slotInfo(n).time; }
  function firstFocus() {
    if (info.mode === 'pause') return 0;
    for (var n = 1; n <= 4; n++) if (slotInfo(n).time) return 2 * n - 1;      // the launcher: the first LOAD that can load
    return 8;
  }
  function stSay(m) { stMsg = m; stMsgAt = Date.now(); }
  function stTap(n, what) {
    if (!stLive(n, what)) { arm = null; return; }
    var used = !!slotInfo(n).time;
    if ((what === 'load' || used) && !(arm && arm.n === n && arm.what === what)) { arm = { n: n, what: what, t: Date.now() }; stMsg = ''; return; }
    arm = null;
    if (what === 'save') { var ok = H0.save(n); delete thumbs[n]; refreshInfo(); stSay(ok ? 'SAVED TO SLOT ' + n : 'SAVE FAILED'); }
    else if (!H0.load(n)) stSay('LOAD FAILED');
  }
  function statesPad(k) {                // buttons: card i's SAVE is 2i and its LOAD 2i+1 (reading order); BACK is 8
    var cols = stCols(), per = 2 * cols, rowsN = 4 / cols;
    if (k === 'ok') { if (focus === 8) back(); else stTap((focus >> 1) + 1, focus & 1 ? 'load' : 'save'); return; }
    if (k === 'back') { back(); return; }
    if (focus === 8) {
      if (k === 'up') focus = (rowsN - 1) * per + lastCol; else if (k === 'down') focus = lastCol;
      return;
    }
    var row = Math.floor(focus / per), col = focus % per;
    if (k === 'left') col = (col + per - 1) % per;
    else if (k === 'right') col = (col + 1) % per;
    else if (k === 'up' || k === 'down') {
      var nr = row + (k === 'up' ? -1 : 1);
      if (nr < 0 || nr >= rowsN) { lastCol = col; focus = 8; return; }
      row = nr;
    }
    focus = row * per + col;
  }
  function statesPage(y0) {
    var cols = stCols(), rowsN = 4 / cols, gap = 4, backH = 14, hintH = 22;
    var gw = Math.min(W - 8, cols === 1 ? 336 : cols === 2 ? 480 : 960);
    var cw = Math.floor((gw - gap * (cols - 1)) / cols / 8) * 8;
    var ch = Math.floor((H - y0 - hintH - backH - 8 - gap * (rowsN - 1)) / rowsN / 8) * 8;
    ch = Math.max(56, Math.min(ch, cols === 1 ? 96 : 120));
    var x0 = Math.round((W - (cw * cols + gap * (cols - 1))) / 2);
    for (var i = 0; i < 4; i++) stCard(slotInfo(i + 1), x0 + (i % cols) * (cw + gap), y0 + Math.floor(i / cols) * (ch + gap), cw, ch);
    // the line under the cards: what the second tap will do, or what the last one did
    var hy = y0 + rowsN * (ch + gap) + 1, lines = [], col = C.paper;
    if (arm) {
      col = C.gold;
      lines = arm.what === 'save' ? ['TAP AGAIN TO SAVE OVER SLOT ' + arm.n + '.']
                                  : ['TAP AGAIN TO LOAD SLOT ' + arm.n + '.'].concat(info.mode === 'pause' ? ['PLAY SINCE THEN IS LOST.'] : []);
      if (lines.length > 1 && lines.join(' ').length * 8 <= W - 8) lines = [lines.join(' ')];
    } else if (stMsg && Date.now() - stMsgAt < 3000) { lines = [stMsg]; if (/FAILED/.test(stMsg)) col = C.gold; }
    lines.forEach(function (l, k) { G.textC(ctx, l, W / 2, hy + k * 10, col); });
    var bw = 64, bx = Math.round(W / 2 - bw / 2), by = H - backH - 4, on = focus === 8;
    stBox(bx, by, bw, backH, 'live', on);
    G.textC(ctx, 'BACK', W / 2, by + 3, on ? C.gold : C.paper);
    hit.push({ x: bx, y: by, w: bw, h: backH, id: 'back', fn: function () { focus = 8; back(); } });
  }
  function stCard(sl, x, y, w, h) {
    G.frame(ctx, x, y, w / 8, h / 8, BOX);
    var ix = x + 7, iy = y + 7, iw = w - 14, ih = h - 14, bh = 12;
    var ph = ih - bh - 3, side = iw - 76 >= 40;                       // the picture beside the words (72 px of them) if there's room
    var pw = side ? Math.min(Math.round(ph * 1.8), iw - 76) : iw;
    if (!side) ph -= 20;                                               // else the words go under it
    stPic(sl, ix, iy, pw, ph);
    var d = sl.time ? when(sl.time) : null, tx = side ? ix + pw + 4 : ix, ty = side ? iy + 1 : iy + ph + 2, tw = side ? iw - pw - 4 : iw;
    G.text(ctx, 'SLOT ' + sl.n, tx, ty, C.roll);
    if (!d) G.text(ctx, 'EMPTY', tx, ty + 10, C.inkL);
    else if ((d[0].length + 1 + d[1].length) * 8 <= tw) G.text(ctx, d[0] + ' ' + d[1], tx, ty + 10, C.ink);
    else if (side) { G.text(ctx, d[0], tx, ty + 10, C.ink); G.text(ctx, d[1], tx, ty + 20, C.ink); }
    else { G.textR(ctx, d[1], tx + tw, ty, C.ink); G.text(ctx, d[0], tx, ty + 10, C.ink); }
    var by = iy + ih - bh, bw = Math.floor((iw - 4) / 2);
    stButton(sl.n, 'save', ix, by, bw, bh);
    stButton(sl.n, 'load', ix + bw + 4, by, iw - bw - 4, bh);
  }
  function stPic(sl, x, y, w, h) {
    if (!sl.time) {                                                    // an empty slot: parchment in shade with EMPTY
      ctx.fillStyle = C.paperD; ctx.fillRect(x, y, w, h);
      ctx.strokeStyle = C.inkL; ctx.lineWidth = 1; ctx.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
      G.textC(ctx, 'EMPTY', x + w / 2, y + Math.floor(h / 2) - 4, C.inkL);
      return;
    }
    var im = thumbs[sl.n];
    if (im === undefined) {
      thumbs[sl.n] = null;                                             // asked for; false once it's known there is none
      var url = H0.thumb ? H0.thumb(sl.n) : '';
      if (!url) thumbs[sl.n] = false;
      else (function (k) { var img = new Image(); img.onload = function () { thumbs[k] = img; draw(); };
                           img.onerror = function () { thumbs[k] = false; draw(); }; img.src = url; })(sl.n);
      im = thumbs[sl.n];
    }
    ctx.fillStyle = '#000'; ctx.fillRect(x, y, w, h);
    if (im) {                                                          // the whole picture in its own shape (16:9 with WIDE VIEW)
      var s = Math.min(w / im.width, h / im.height), dw = Math.max(1, Math.round(im.width * s)), dh = Math.max(1, Math.round(im.height * s));
      ctx.drawImage(im, x + Math.round((w - dw) / 2), y + Math.round((h - dh) / 2), dw, dh);
    } else if (im === false) G.textC(ctx, w >= 60 ? 'WARIO' : 'W', x + w / 2, y + Math.floor(h / 2) - 4, C.inkL);   // no picture: the name, dimmed
  }
  /** A button on the card: 'live' a maroon roll, 'dim' parchment in shade, 'armed' red; the d-pad's focus in gold */
  function stBox(x, y, w, h, kind, on) {
    ctx.fillStyle = kind === 'armed' ? C.red : kind === 'dim' ? C.paperD : C.roll; ctx.fillRect(x, y, w, h);
    if (kind === 'live') { ctx.fillStyle = C.rollL; ctx.fillRect(x + 2, y + 1, w - 4, 1); }
    ctx.strokeStyle = on ? C.gold : kind === 'dim' ? C.inkL : C.rollD; ctx.lineWidth = 1; ctx.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
    if (on) ctx.strokeRect(x + 1.5, y + 1.5, w - 3, h - 3);
  }
  function stButton(n, what, x, y, w, h) {
    var idx = 2 * (n - 1) + (what === 'load' ? 1 : 0), live = stLive(n, what), armed = !!(arm && arm.n === n && arm.what === what), on = focus === idx;
    stBox(x, y, w, h, armed ? 'armed' : live ? 'live' : 'dim', on);
    G.textC(ctx, armed ? 'SURE?' : what === 'save' ? 'SAVE' : 'LOAD', x + w / 2, y + Math.floor((h - 8) / 2), armed ? C.white : !live ? C.inkL : on ? C.gold : C.paper);
    hit.push({ x: x, y: y, w: w, h: h, id: what + n, fn: function () { focus = idx; stTap(n, what); } });
  }
  // tests/savestatetest.py: what the page shows and where its buttons are
  window._menuState = function () {
    return { page: page, mode: info.mode, focus: focus, arm: arm, msg: stMsg && Date.now() - stMsgAt < 3000 ? stMsg : '', W: W, H: H,
             buttons: hit.filter(function (b) { return b.id; }).map(function (b) { return [b.id, b.x, b.y, b.w, b.h]; }) };
  };

  function drawConfirm() {
    hit.push({ x: 0, y: 0, w: W, h: H, fn: function () {} });
    var wT = Math.ceil(Math.min(W - 16, Math.max(confirm.q.length * 8 + 24, 128)) / 8), w = wT * 8, h = 48;
    var x = Math.round((W - w) / 2), y = Math.round((H - h) / 2);
    ctx.fillStyle = 'rgba(0,0,0,0.5)'; ctx.fillRect(0, 0, W, H);
    G.frame(ctx, x, y, wT, 6, BOX);
    var q = confirm.q; if (q.length * 8 > w - 16) q = q.substr(0, Math.floor((w - 16) / 8));
    G.textC(ctx, q, W / 2, y + 12, C.ink);
    var yes = confirm.sel === 0;
    if (yes) cursor(x + w / 2 - 56, y + 28); else cursor(x + w / 2 + 8, y + 28);
    G.text(ctx, 'YES', x + w / 2 - 44, y + 28, yes ? C.roll : C.inkL);
    G.text(ctx, 'NO', x + w / 2 + 20, y + 28, !yes ? C.roll : C.inkL);
    hit.push({ x: x, y: y + 20, w: w / 2, h: 24, fn: function () { var c = confirm; confirm = null; c.fn(); } });
    hit.push({ x: x + w / 2, y: y + 20, w: w / 2, h: 24, fn: function () { confirm = null; } });
  }


  // ------------------------------------------------------------------ first start: reading the ROM
  function drawExtract() {
    ctx.fillStyle = C.grass; ctx.fillRect(0, 0, W, H);   // the page's dark maroon-brown (the font isn't read yet: plain letters)
    var cx = W / 2, y = Math.round(H / 2 - 40), p = Math.max(0, Math.min(100, info.extractPct | 0));
    G.textC(ctx, 'WARIO LAND II', cx + 1, y - 27, C.dred, 2);
    G.textC(ctx, 'WARIO LAND II', cx, y - 28, C.gold, 2);
    var fw = 26, fx = Math.round(cx - fw * 4);
    G.frame(ctx, fx, y, fw, 9, BOX);
    G.textC(ctx, 'READING YOUR ROM:', cx, y + 12, C.roll);
    G.textC(ctx, 'TITLE THEME AND FONT', cx, y + 24, C.ink);
    for (var i = 0; i < 10; i++) {                       // ten coins fill up
      var full = p >= (i + 1) * 10, half = !full && p > i * 10;
      var hx = Math.round(cx - 40 + i * 8), hy = y + 42;
      if (full || (half && (tick >> 2) % 2)) {
        if (G.hasFont()) G.glyph(ctx, G.ICON.GEM, hx, hy, C.gold, null);
        else { ctx.fillStyle = C.rollD; ctx.fillRect(hx + 1, hy + 1, 6, 6); ctx.fillStyle = C.gold; ctx.fillRect(hx + 2, hy + 2, 4, 4); }
      } else { ctx.fillStyle = C.paperD; ctx.fillRect(hx + 2, hy + 2, 4, 4); }
    }
  }

  refreshInfo(); build(); resize(); music();
  setInterval(function () {
    tick++;
    if (arm && Date.now() - arm.t >= 3000) { arm = null; draw(); }       // SURE? clears after 3 s
    // the launcher's scene moves at 20 frames a second; other pages as before
    if ((!hidden && page === 'main' && info.mode !== 'pause' && !info.extracting) || tick % 4 === 0 || toastT >= tick) draw();
  }, 50);
})();
