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
  window.refresh = function () { refreshInfo(); if (page === 'ach') loadAch(); build(); draw(); music(); };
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
    if (pv) {                                      // RA's pictures (0.14): the same place, at the screen's own pixels
      pv.width = W * SC; pv.height = H * SC;
      pv.style.width = cv.style.width; pv.style.height = cv.style.height; pv.style.left = cv.style.left; pv.style.top = cv.style.top;
    }
    draw();
  }
  function toCanvas(cxp, cyp) {
    var r = cv.getBoundingClientRect(), x = (cxp - r.left) / r.width, y = (cyp - r.top) / r.height, q = window.W2Screen ? W2Screen.from(x, y) : [x, y];
    return [q[0] * W, q[1] * H];
  }
  /** SCREEN LOOK (0.24, ../link/screen.js) over what was just drawn. RetroAchievements' badges are on a canvas of their own that isn't bent,
   *  so the glass is flat while there are any. */
  function showLook() {
    if (!window.W2Screen) return;
    var k = (info.settings || {}).screen; W2Screen.set(k === 'crt' && pics.length ? 'crtflat' : k); W2Screen.show(cv);
  }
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
        if (raSet()) rows.push({ label: 'ACHIEVEMENTS', fn: openAch });                // 0.14: while a set is loaded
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
      rows.push({ label: 'SIGNED CARDS', value: '>', fn: function () { loadCards(); go('cards'); } });      // 0.23
      // 0.14: RetroAchievements, softcore, off at first (Dual Playbook 13); the row says whether it's on
      if (info.ra) rows.push({ label: 'RETROACHIEVEMENTS', value: onoff(info.ra.on), nav: true, fn: function () { go('ra'); } });
      sub('SYSTEM', 'system');
      backRow();
    } else if (page === 'cards') {
      // drawn and driven by cardsPage() / cardsPad(), no rows
    } else if (page === 'ra') {
      // RETROACHIEVEMENTS (0.14, Secret of Mana Dual 0.34's page): LOG IN opens the app's own box for the name and password
      // (the password never comes to this page); only the token RetroAchievements gives back is kept.
      var ra = info.ra || {};
      opt('RETROACHIEVEMENTS', onoff(ra.on), function () { H0.raOn(!ra.on); });
      if (ra.user) rows.push({ label: 'LOG OUT', fn: function () { H0.raLogout(); } });
      else rows.push({ label: ra.state === 'busy' ? 'LOGGING IN...' : 'LOG IN', dim: ra.state === 'busy', fn: function () { if (ra.state !== 'busy') H0.raLogin(); } });
      if (raSet()) rows.push({ label: 'ACHIEVEMENTS', value: '>', fn: openAch });
      backRow();
      raLines().forEach(function (l) { rows.push({ head: l[0], note: true, c: l[1] }); });
    } else if (page === 'display') {
      opt('SHAPE', { square: '10:9', stretch: 'STRETCH' }[s.aspect] || '10:9', function (d) { cycle('aspect', ['square', 'stretch'], d); });
      opt('INTEGER SCALE', onoff(s.integer), function () { set('integer', !s.integer); });
      opt('COLORS', { lcd: 'GBC LCD', vivid: 'VIVID' }[s.color] || 'GBC LCD', function (d) { cycle('color', ['lcd', 'vivid'], d); });
      // SCREEN LOOK (0.24; Dual Playbook 05): on the game, the Link screen and these pages at once
      opt('SCREEN LOOK', { lcd: 'LCD GRID', crt: 'CRT CURVED', crtflat: 'CRT FLAT' }[s.screen] || 'OFF', function (d) { cycle('screen', ['off', 'lcd', 'crt', 'crtflat'], d); });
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
      // 0.20: battery saves in and out (RetroArch's .srm and other emulators'); from the launcher only, since a running
      // game writes its own save over a new one. The game itself checks the file first (MainActivity.gameCheck).
      rows.push({ label: 'IMPORT SAVE', value: '>', fn: function () {
        if (info.mode === 'pause') { toast('QUIT TO TITLE FIRST'); return; }
        H0.importSave();
      } });
      rows.push({ label: 'EXPORT SAVE', value: '>', fn: function () { H0.exportSave(); } });
      rows.push({ head: 'WARIO LAND 2 DUAL ' + (info.version || ''), note: true });
      rows.push({ head: 'GAMBATTE (GPL V2)', note: true });
      rows.push({ head: 'RCHEEVOS (MIT)', note: true });            // 0.14: RetroAchievements' library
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
    if (confirm) { var cb = confirm; confirm = null; if (cb.no) cb.no(); return; }
    if (page === 'states' && arm) { arm = null; return; }                 // with a button armed, BACK (B or the button) only disarms
    if (page === 'states') stMsg = '';
    if (!stack.length) { if (info.mode === 'pause') H0.resume(); return; }
    var s = stack.pop(); page = s[0]; sel = s[1]; refreshInfo(); build();
  }

  // ------------------------------------------------------------------ RetroAchievements (0.14, Dual Playbook 13)
  function raSet() { var r = info.ra; return !!(r && r.on && r.game); }
  function listCols() { return Math.floor(Math.min(W - 16, 232) / 8); }   // the settings list's width in letters
  function wrapWords(s, n) {                                              // lines of at most n letters (a longer word is cut)
    var out = [], line = '';
    String(s || '').split(' ').forEach(function (w) {
      if (!w) return;
      while (w.length > n) { if (line) { out.push(line); line = ''; } out.push(w.substr(0, n)); w = w.substr(n); }
      var t = line ? line + ' ' + w : w;
      if (t.length <= n) line = t; else { out.push(line); line = w; }
    });
    if (line) out.push(line);
    return out;
  }
  function wrapMax(s, n, max) {                                           // at most max lines, the last ending "..." if cut
    var out = wrapWords(s, n);
    if (max && out.length > max) {
      out = out.slice(0, max);
      var last = out[max - 1];
      if (last.length + 3 > n) last = last.substr(0, Math.max(0, n - 3)).replace(/ +$/, '');
      out[max - 1] = last + '...';
    }
    return out;
  }
  /** The RETROACHIEVEMENTS page's lines under its rows, [text, colour]: who's logged in, the set, what's sent.
   *  RetroAchievements' own words come in the game's letters (MainActivity.raJson, Ra.plain). */
  function raLines() {
    var r = info.ra || {}, up = function (s) { return String(s == null ? '' : s).toUpperCase(); }, l = [], n = listCols();
    var add = function (s, c, most) { wrapMax(s, n, most || 6).forEach(function (t) { l.push([t, c || C.ink]); }); };
    var said = function (e) { return up(e).replace(/[ .]+$/, ''); };   // RetroAchievements' own words
    l.push(['', C.ink]);
    if (r.user) add('LOGGED IN AS ' + up(r.user) + ', ' + up(r.points) + ' POINTS', C.roll, 2);
    else if (r.state === 'busy') add('LOGGING IN' + (r.saved ? ' AS ' + up(r.saved) : '') + '...', C.ink, 2);
    else if (r.state === 'failed') add('COULD NOT LOG IN: ' + said(r.err) + '.', C.roll, 3);
    else if (r.err) add((/LOG IN AGAIN/.test(up(r.err)) ? '' : 'LOG IN AGAIN: ') + said(r.err) + '.', C.roll, 3);   // as Ra.loginDone
    else add('NOT LOGGED IN', C.inkL);
    if (r.on) {
      if (r.game) add(up(r.game) + ': ' + r.unlocked + ' OF ' + r.total + ' UNLOCKED', C.roll, 2);
      else if (r.loading) add('FETCHING THE ACHIEVEMENTS...', C.ink);
      else if (r.noSet) add('RETROACHIEVEMENTS HAS NO SET FOR THIS ROM', C.roll);
      else if (r.gameErr) add('NO ACHIEVEMENTS THIS GAME: ' + said(r.gameErr) + '. TRIED AGAIN WHEN YOU GO BACK TO THE GAME.', C.roll, 4);
      add('SOFTCORE ONLY. YOUR NAME, UNLOCKS AND THE GAME YOU PLAY GO TO RETROACHIEVEMENTS.ORG', C.inkL);
    } else add('OFF: NOTHING IS SENT TO RETROACHIEVEMENTS.ORG', C.inkL);
    return l;
  }
  // Ra.say's line: the page's own lines say the same while it's open, so a toast elsewhere. One that won't fit (RA's own
  // words after it) is shortened to its start: the RETROACHIEVEMENTS page has the rest
  window.say = function (m) {
    m = String(m || '').toUpperCase();
    var n = Math.max(8, Math.floor((W - 24) / 8));
    if (m.length > n) m = /LOG IN AGAIN/.test(m) ? 'RETROACHIEVEMENTS: LOG IN' : m.indexOf(':') > 0 ? m.substr(0, m.indexOf(':')) : m;
    if (m.length > n) m = m.substr(0, n);
    refreshInfo(); build();
    if (page !== 'ra') toast(m); else draw();
  };

  /* ACHIEVEMENTS (0.14, Dual Playbook 13; Portrait of Ruin and Secret of Mana Duals' page): the loaded set's every
   * achievement (Host.raList, Ra.achievementsJson), grouped as rc_client groups it for a player, in a window that scrolls
   * (pad or finger). From the pause menu and SETTINGS > RETROACHIEVEMENTS while a set is loaded (the launcher's list
   * fills a 224-high screen). Up and down move a row (BACK after the last), left and right a group, B goes back. Each:
   * RA's badge (dark and grey while locked, a gold edge once won), the title (gold once won) and its points, the
   * description, then when it was unlocked or how far along, its kind, and how many players have it (only once it's
   * unlocked). A dark box so the gold and the light words read; the game's capitals at its own spacing. */
  var ach = null, achSel = 0, achTop = 0, achWant = false, achLay = null, achView = null;
  var LH = 10, BADGE = 32;                      // a line's step; a badge's side in game pixels (RA's are 64)
  var BUCKETS = { 6: 'ACTIVE CHALLENGES', 5: 'RECENTLY UNLOCKED', 7: 'ALMOST THERE', 8: 'UNLOCKED, NOT SENT YET',
    1: 'LOCKED', 4: 'UNOFFICIAL', 3: 'NOT CHECKED BY THIS APP', 2: 'UNLOCKED' };
  var CORAL = '#f88870';
  function loadAch() {
    try { ach = H0.raList ? JSON.parse(H0.raList()) : null; } catch (e) { ach = null; }
    if (ach && !Array.isArray(ach.list)) ach = null;
    achLay = null;
  }
  function achN() { return ach ? ach.list.length : 0; }
  function openAch() { loadAch(); go('ach'); achSel = 0; achTop = 0; achWant = true; }
  function achGroups() {                        // the first row of each group
    var g = [];
    if (ach) ach.list.forEach(function (a, i) { if (!i || a.b !== ach.list[i - 1].b) g.push(i); });
    return g;
  }
  function achPad(k) {
    var n = achN(), g = achGroups();
    if (k === 'back') { back(); return; }
    if (k === 'ok') { if (achSel >= n) back(); return; }
    if (k === 'up') achSel = (achSel + n) % (n + 1);
    else if (k === 'down') achSel = (achSel + 1) % (n + 1);
    else if (k === 'right') { var nx = g.filter(function (i) { return i > achSel; })[0]; achSel = nx === undefined ? n : nx; }
    else if (k === 'left') { var pv0 = g.filter(function (i) { return i < achSel; }); achSel = pv0.length ? pv0[pv0.length - 1] : 0; }
    achWant = true;
  }
  /** An achievement's status parts: when it was unlocked or how far along, its kind, and (only once unlocked) how many
   *  players have it. */
  function achStatus(a) {
    var s = [], won = a.time > 0;
    if (won) { var d = new Date(a.time * 1000); s.push('UNLOCKED ' + d.getDate() + ' ' + MON[d.getMonth()] + ' ' + d.getFullYear()); }
    else if (a.b === 3) s.push('THIS APP CAN\'T CHECK IT');
    else if (a.prog) s.push('PROGRESS ' + a.prog);
    else s.push('LOCKED');
    if (a.type === 1) s.push('MISSABLE');
    else if (a.type === 2) s.push('PROGRESSION');
    else if (a.type === 3) s.push('WIN CONDITION');
    if (won && a.rarity > 0) s.push((a.rarity >= 10 ? Math.round(a.rarity) : (+a.rarity).toFixed(1)) + '% OF PLAYERS HAVE IT');
    return s;
  }
  function wrapParts(parts, n, max) {           // a line broken only between the parts where each fits
    var out = [], line = '';
    parts.forEach(function (p, k) {
      var piece = p + (k < parts.length - 1 ? ',' : ''), t = line ? line + ' ' + piece : piece;
      if (!line || t.length <= n) line = t; else { out.push(line); line = piece; }
    });
    if (line) out.push(line);
    return out.some(function (l) { return l.length > n; }) || out.length > max ? wrapMax(parts.join(', '), n, max) : out;
  }
  /** Every row's place in the list (game pixels from its top) for a list iw wide. The points sit at the title's right,
   *  or first on the status line where that would leave the title under 12 letters a line. */
  function achLayout(iw) {
    if (achLay && achLay.iw === iw && achLay.ach === ach) return achLay;
    var rowsA = [], y = 0, count = {}, tx = BADGE + 2 + 6, tw = iw - tx - 4, n = Math.floor(tw / 8);
    if (ach) ach.list.forEach(function (a) { count[a.b] = (count[a.b] || 0) + 1; });
    if (ach) ach.list.forEach(function (a, i) {
      if (!i || a.b !== ach.list[i - 1].b) { rowsA.push({ kind: 'head', i: i, y: y, h: 13, text: (BUCKETS[a.b] || 'OTHER') + ': ' + count[a.b] }); y += 13; }
      var pts = (+a.pts || 0) + (a.pts === 1 ? ' POINT' : ' POINTS'), side = n - pts.length - 1 >= 12;
      var parts = achStatus(a);
      if (!side) parts.unshift(pts);
      var title = wrapMax(String(a.title || '').toUpperCase(), side ? n - pts.length - 1 : n, 2);
      var desc = wrapMax(String(a.desc || '').toUpperCase(), n, 4), st = wrapParts(parts, n, 3);
      var bar = a.prog && !(a.time > 0) ? 5 : 0;
      var h = Math.max(3 + BADGE + 2 + 3, 4 + LH * (title.length + desc.length + st.length) + bar + 2);
      rowsA.push({ kind: 'ach', i: i, y: y, h: h, title: title, desc: desc, st: st, pts: side ? pts : '', bar: bar, a: a });
      y += h + 2;
    });
    achLay = { iw: iw, ach: ach, rows: rowsA, total: y, tx: tx, tw: tw };
    return achLay;
  }
  /* RA's pictures: the kept files Ra.achievementsJson names (file:// URLs), loaded once each, drawn on #pics over the menu
   * at the screen's full resolution (the menu's canvas is about 224 game pixels high, which would make a 64-pixel badge a
   * blur). Each is queued with its place in game pixels and the list's window as its clip; a picture not here yet leaves
   * its dark square. */
  var pv = document.getElementById('pics'), pctx = pv && pv.getContext ? pv.getContext('2d') : null, pics = [], picCache = {};
  function picImg(u) {
    // only the app's own kept pictures (file:///); on a page the tests serve over HTTP, their made-up /ra-test/ ones
    if (!/^file:\/\/\//.test(u || '') && !(location.protocol === 'http:' && /^\/ra-test\/[\w-]+\.png$/.test(u || ''))) return null;
    var im = picCache[u];
    if (im !== undefined) return im || null;
    picCache[u] = false;
    var img = new Image();
    img.onload = function () { picCache[u] = img; draw(); };
    img.src = u;
    return null;
  }
  /** A picture's square in game pixels: a 1-px edge (gold when won) round a dark well, the picture over it. */
  function pic(u, x, y, s, won, grey, clip) {
    ctx.fillStyle = won ? C.gold : '#6a5a5e'; ctx.fillRect(x, y, s + 2, s + 2);
    ctx.fillStyle = '#1a1012'; ctx.fillRect(x + 1, y + 1, s, s);
    if (u) pics.push({ u: u, x: x + 1, y: y + 1, s: s, grey: !!grey, clip: clip || null, shown: !!picImg(u) });
  }
  function drawPics() {
    if (!pctx) return;
    pctx.setTransform(1, 0, 0, 1, 0, 0);
    pctx.clearRect(0, 0, pv.width, pv.height);
    if (!pics.length || confirm) return;
    var sx = pv.width / W, sy = pv.height / H;
    var tb = toastT > tick ? [W / 2 - (toastMsg.length * 8 + 24) / 2, H - 40, toastMsg.length * 8 + 24, 28] : null;
    pctx.imageSmoothingEnabled = true;
    if ('imageSmoothingQuality' in pctx) pctx.imageSmoothingQuality = 'high';
    pics.forEach(function (p) {
      var im = picImg(p.u);
      if (!im) return;
      if (tb && p.x < tb[0] + tb[2] && p.x + p.s > tb[0] && p.y < tb[1] + tb[3] && p.y + p.s > tb[1]) return;   // under the toast
      pctx.save();
      if (p.clip) { pctx.beginPath(); pctx.rect(p.clip[0] * sx, p.clip[1] * sy, p.clip[2] * sx, p.clip[3] * sy); pctx.clip(); }
      var x = Math.round(p.x * sx), y = Math.round(p.y * sy), w = Math.round((p.x + p.s) * sx) - x, h = Math.round((p.y + p.s) * sy) - y;
      var canFilter = 'filter' in pctx;
      if (p.grey && canFilter) pctx.filter = 'grayscale(1) brightness(0.55)';
      pctx.drawImage(im, x, y, w, h);
      if (p.grey && !canFilter) { pctx.fillStyle = 'rgba(16,10,10,0.55)'; pctx.fillRect(x, y, w, h); }
      pctx.restore();
    });
  }
  /** A dark box with the card's maroon roll for an edge. */
  function darkBox(x, y, w, h) {
    ctx.fillStyle = C.rollD; ctx.fillRect(x, y, w, h);
    ctx.fillStyle = C.roll; ctx.fillRect(x + 1, y + 1, w - 2, h - 2);
    ctx.fillStyle = 'rgba(18,10,8,0.94)'; ctx.fillRect(x + 3, y + 3, w - 6, h - 6);
  }
  function achPage() {
    var cx = W / 2, n = achN(), icon = ach && ach.icon ? ach.icon : '';
    var head = 'ACHIEVEMENTS', hs = head.length * 16 + (icon ? 30 : 0) <= W - 8 ? 2 : 1, hw = head.length * 8 * hs;
    var hx = Math.round(cx - (hw + (icon ? 30 : 0)) / 2) + (icon ? 30 : 0), hy = hs === 2 ? 6 : 10;
    if (icon) pic(icon, hx - 30, 2, 24, true, false, null);
    G.text(ctx, head, hx + 1, hy + 1, C.dred, hs); G.text(ctx, head, hx, hy, C.gold, hs);
    var sum = ach ? [ach.unlocked + ' OF ' + ach.total + ' UNLOCKED', ach.points + ' OF ' + ach.pointsTotal + ' POINTS', 'SOFTCORE'] : [];
    var sy = 30, sl = sum.join(', ');
    if (sl.length * 8 > W - 8) sl = sum[0] + ', ' + sum[1];
    if (sl.length * 8 > W - 8) sl = sum[0];
    if (sl) G.textC(ctx, sl, cx, sy, C.paper);
    var backH = 14, backY = H - 4 - backH;
    var bw = Math.min(W - 8, 400), bx = Math.round(cx - bw / 2), by = 44, bh = backY - 4 - by;
    darkBox(bx, by, bw, bh);
    var vx = bx + 5, vy = by + 5, vw = bw - 10, vh = bh - 10, iw = vw - 10;
    achView = { x: vx, y: vy, w: vw, h: vh };
    if (!n) {
      wrapWords('NO ACHIEVEMENTS LOADED: START A GAME WITH RETROACHIEVEMENTS ON', Math.floor(vw / 8)).forEach(function (l, k) { G.textC(ctx, l, cx, vy + 6 + LH * k, C.paper); });
    } else {
      var lay = achLayout(iw);
      if (achWant && achSel < n) {                                   // the picked row (and its group's heading) in view
        var r0 = null, hd = null;
        lay.rows.forEach(function (r) { if (r.kind === 'ach' && r.i === achSel) r0 = r; if (r.kind === 'head' && r.i === achSel) hd = r; });
        if (r0) {
          var top = (hd || r0).y, bot = r0.y + r0.h;
          if (top < achTop) achTop = top;
          else if (bot > achTop + vh) achTop = Math.min(top, bot - vh);
        }
      }
      achWant = false;
      achTop = Math.max(0, Math.min(achTop, Math.max(0, lay.total - vh)));
      ctx.save(); ctx.beginPath(); ctx.rect(vx, vy, vw, vh); ctx.clip();
      lay.rows.forEach(function (r) {
        var y = vy + r.y - achTop;
        if (y + r.h < vy || y > vy + vh) return;
        if (r.kind === 'head') {
          G.text(ctx, r.text, vx + 2, y + 2, C.gold);
          ctx.fillStyle = C.roll; ctx.fillRect(vx + 2, y + 11, vw - 4, 1);
          return;
        }
        var a = r.a, on = r.i === achSel, won = a.time > 0, dim = a.b === 3, x = vx + 10, x0 = x + lay.tx;
        ctx.fillStyle = on ? 'rgba(160,72,88,0.35)' : 'rgba(86,28,44,0.3)'; ctx.fillRect(vx + 8, y, vw - 8, r.h);
        if (on) { ctx.strokeStyle = C.gold; ctx.lineWidth = 1; ctx.strokeRect(vx + 8.5, y + 0.5, vw - 9, r.h - 1); cursor(vx, y + 4); }
        pic(a.badge, x + 2, y + 3, BADGE, won, !won, [vx, vy, vw, vh]);
        var yy = y + 4;
        r.title.forEach(function (l, k) {
          G.text(ctx, l, x0, yy, won ? C.gold : dim ? C.inkL : C.white);
          if (!k && r.pts) G.textR(ctx, r.pts, x0 + lay.tw, yy, C.rollL);
          yy += LH;
        });
        r.desc.forEach(function (l) { G.text(ctx, l, x0, yy, dim ? C.inkL : C.paper); yy += LH; });
        r.st.forEach(function (l) {
          G.text(ctx, l, x0, yy, won ? C.rollL : '#c89890');
          var m = l.indexOf('MISSABLE'); if (m >= 0) G.text(ctx, 'MISSABLE', x0 + m * 8, yy, CORAL);
          yy += LH;
        });
        if (r.bar) {
          var pct = Math.max(0, Math.min(100, +a.pct || 0)), bw2 = lay.tw - 2;
          ctx.fillStyle = '#3a2428'; ctx.fillRect(x0, yy, bw2, 3);
          ctx.fillStyle = C.gold; ctx.fillRect(x0, yy, Math.round(bw2 * pct / 100), 3);
        }
        (function (idx, ty, th) {
          var t0 = Math.max(vy, ty), t1 = Math.min(vy + vh, ty + th);
          if (t1 > t0) hit.push({ x: vx, y: t0, w: vw, h: t1 - t0, id: 'ach' + idx, fn: function () { achSel = idx; } });
        })(r.i, y, r.h);
      });
      ctx.restore();
      if (achTop > 0) G.textC(ctx, '^', cx, by - 9 < sy + 9 ? by + 1 : by - 9, C.gold);
      if (achTop < lay.total - vh) G.glyph(ctx, 0x76, cx - 4, by + bh - 4, C.gold);
    }
    var bw3 = 64, bx3 = Math.round(cx - bw3 / 2), bon = achSel >= n;
    stBox(bx3, backY, bw3, backH, 'live', bon);
    G.textC(ctx, 'BACK', cx, backY + 3, bon ? C.gold : C.paper);
    hit.push({ x: bx3, y: backY, w: bw3, h: backH, id: 'back', fn: function () { achSel = n; back(); } });
  }
  // tests: the ACHIEVEMENTS list as loaded and laid out, the row picked, the scroll, the pictures queued
  window._achState = function () {
    return { page: page, n: achN(), sel: achSel, top: achTop, view: achView, ach: ach,
             rows: achLay ? achLay.rows.map(function (r) { return { kind: r.kind, i: r.i, y: r.y, h: r.h, text: r.text, title: r.title, desc: r.desc, st: r.st, pts: r.pts }; }) : [],
             pics: pics.map(function (p) { return { u: p.u, x: p.x, y: p.y, s: p.s, grey: p.grey, shown: !!picImg(p.u) }; }),
             raLines: raLines(), rows0: rows.map(function (r) { return r.label || r.head || ''; }) };
  };
  function ask(q, fn, no) { confirm = { q: q, fn: fn, no: no, sel: 1 }; }
  // 0.20: the game took the picked save; replacing the player's needs their yes
  window.importAsk = function () {
    ask('REPLACE SAVE AND STATES?', function () { H0.importConfirm(); }, function () { H0.importCancel(); });
    draw();
  };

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
      else if (k === 'ok') { var c = confirm; confirm = null; if (c.sel === 0) c.fn(); else if (c.no) c.no(); }
      else if (k === 'back') { var cn = confirm; confirm = null; if (cn.no) cn.no(); }
      draw(); return;
    }
    if (waiting >= 0) { if (k === 'back') back(); draw(); return; }
    if (page === 'states') { statesPad(k); refreshInfo(); build(); draw(); return; }
    if (page === 'cards') { cardsPad(k); refreshInfo(); build(); draw(); return; }
    if (page === 'ach') { achPad(k); draw(); return; }                // 0.14: a pad move only moves the mark
    if (k === 'up' || k === 'down') {
      var d = k === 'up' ? -1 : 1, i = sel;
      do { i = (i + d + rows.length) % rows.length; } while (rows[i].head && i !== sel);
      sel = i;
    } else if (k === 'ok') { var r = rows[sel]; if (r && r.fn) r.fn(1); }
    else if (k === 'left' || k === 'right') { var r2 = rows[sel]; if (r2 && r2.value && r2.value !== '>' && r2.value !== 'GO' && !r2.nav && r2.fn && page !== 'main') r2.fn(k === 'left' ? -1 : 1); }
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
    if (page === 'ach') { if (Math.abs(dy) >= 1) { achTop = Math.max(0, achTop - Math.round(dy)); startY = e.touches[0].clientY; draw(); } return; }   // by the pixel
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

  function draw() { drawMenu(); showLook(); }
  function drawMenu() {
    hit = []; pics = [];
    if (info.extracting) { drawExtract(); drawPics(); return; }
    var isMain = page === 'main' && info.mode !== 'pause', M = isMain ? mainLayout() : null;
    backdrop(M && M.box);
    if (!isMain) { ctx.fillStyle = 'rgba(46,29,34,0.92)'; ctx.fillRect(0, 0, W, H); }   // dark maroon-brown
    if (page === 'ach') { achPage(); finish(); drawPics(); return; }   // 0.14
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
                    dev: 'PLAYTEST CODES', warp: 'STAGE WARP', cards: 'SIGNED CARDS', ra: 'RETROACHIEVEMENTS' }[page] || '';
      var ts = title.length * 16 <= W - 8 ? 2 : 1;                 // RETROACHIEVEMENTS is too wide at 2 on 256
      G.textC(ctx, title, cx + 1, y + 1 + (ts === 1 ? 4 : 0), C.dred, ts);
      G.textC(ctx, title, cx, y + (ts === 1 ? 4 : 0), C.gold, ts);
      y += 24;
    }
    if (page === 'states') { statesPage(y); finish(); drawPics(); return; }
    if (page === 'cards') { cardsPage(y); finish(); drawPics(); return; }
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
      if (r.note) { G.textC(ctx, r.head, cx, yy + 2, r.c || C.inkL); continue; }
      if (r.head) { G.text(ctx, r.head, x0, yy + 2, C.roll); continue; }
      if (centered) {                                  // the row under the cursor: a maroon roll with parchment letters
        if (on) { var bw = r.label.length * 8 + 36; selBar(Math.round(cx - bw / 2), yy - 2, bw, rowH - 3); }
        G.textC(ctx, r.label, cx, yy + 2, on ? C.paper : C.ink);
        if (on) cursor(Math.round(cx - r.label.length * 4) - 14, yy + 2);
      } else {
        if (on) selBar(x0 - 2, yy, listW + 4, rowH - 1);
        G.text(ctx, r.label, x0 + 10, yy + 2, r.dim ? (on ? C.paperD : C.inkL) : on ? C.paper : C.ink);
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
    drawPics();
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
  // ------------------------------------------------------------------ SIGNED CARDS (0.23; the user: "place signed cards in
  // settings of the launcher"): the report cards signed at the endings on the Link page (LinkBridge.saveCards -> cards.json),
  // the newest first, one at a time: left and right (or the < > buttons) turn them, up and down pick BACK or DELETE, B goes
  // back. DELETE turns red and asks SURE? for 5 s; a held button or a double tap doesn't answer it (Dual Playbook 05).
  var scards = [], cardAt = 0, sigs = {}, cardFocus = 'back', delAt = 0, delLast = 0;
  function loadCards() {
    try { scards = JSON.parse((H0.cards && H0.cards()) || '[]'); } catch (e) { scards = []; }
    if (!Array.isArray(scards)) scards = [];
    scards.reverse(); cardAt = 0; cardFocus = 'back'; delAt = 0;
  }
  function delArmed() { return delAt > 0 && performance.now() - delAt < 5000; }
  function delTap() {
    var t = performance.now(), quick = t - delLast < 400; delLast = t; cardFocus = 'delete';
    if (!delArmed()) { delAt = t; return; }
    if (quick) return;
    var at = cardAt, c = scards[at]; delAt = 0;
    if (!H0.deleteCard || !H0.deleteCard(scards.length - 1 - at, String(c.sig || ''))) { toast('COULD NOT DELETE IT'); return; }
    loadCards(); cardAt = Math.min(at, Math.max(0, scards.length - 1));
  }
  function turnCard(d) { delAt = 0; if (scards.length) cardAt = (cardAt + d + scards.length) % scards.length; }
  function cardsPad(k) {
    if (k === 'back') { if (delArmed()) delAt = 0; else back(); }
    else if (k === 'ok') { if (cardFocus === 'delete' && scards.length) delTap(); else back(); }
    else if (k === 'left') turnCard(-1);
    else if (k === 'right') turnCard(1);
    else if (scards.length) { delAt = 0; cardFocus = cardFocus === 'back' ? 'delete' : 'back'; }
  }
  function endNo(s) { return s < 25 ? (Math.floor(s / 5) + 1) + '-' + (s % 5 + 1) : '?' + ['1', '2', '3', '5', '4'][Math.floor((s - 25) / 5)] + '-' + (s % 5 + 1); }
  function cardsPage(y0) {
    var backH = 16, by = H - backH - 4, fw = Math.floor(Math.min(W - 8, 432) / 8), fh = Math.floor((by - 4 - y0) / 8), cx = W / 2;
    var fx = Math.round(cx - fw * 4), x = fx + 10, iw = fw * 8 - 20, r = x + iw, y = y0 + 11, end = y0 + fh * 8 - 10, c = scards[cardAt];
    G.frame(ctx, fx, y0, fw, fh, BOX);
    if (!c) {
      wrapWords('NO SIGNED CARDS YET.', Math.floor(iw / 8)).concat([''], wrapWords('FINISH THE GAME AND SIGN THE REPORT CARD ON THE LINK SCREEN.', Math.floor(iw / 8)))
        .forEach(function (l, i) { G.textC(ctx, l, cx, y + 8 + i * 11, i ? C.inkL : C.roll); });
    } else {
      G.text(ctx, (cardAt + 1) + ' OF ' + scards.length, x, y, C.roll);
      G.textR(ctx, String(c.date || '') + ' ' + String(c.clock || ''), r, y, C.ink); y += 13;
      if (c.ending !== null && c.ending !== undefined)
        wrapWords('THE END: ' + endNo(c.ending) + (c.story ? ' ' + String(c.story).toUpperCase() : ''), Math.floor(iw / 8)).forEach(function (l) { G.text(ctx, l, x, y, C.roll); y += 10; });
      y += 2; ctx.fillStyle = C.paperD; ctx.fillRect(x, y, iw, 1); y += 6;
      // wide: the counts on the left, the signature on the right; narrow: two columns of counts over it
      var R = [['STAGES', c.stages + '/50'], ['ENDINGS', c.endings + '/5'], ['TREASURES', c.treasures + '/50'], ['BANK', String(c.bank)], ['PICTURES', c.pieces + '/50'], ['DONE', c.done + '%']];
      var wide = iw >= 320, hw = 124, h2 = Math.min(100, iw - 8 - hw), top = y;
      if (wide) R = [R[0], R[2], R[4], R[1], R[3], R[5]];
      R.forEach(function (q, i) {
        var two = !wide && (i & 1), qx = two ? r - h2 : x;
        G.text(ctx, q[0], qx, y, C.inkL); G.textR(ctx, q[1], qx + (two ? h2 : hw), y, q[0] === 'DONE' ? C.roll : C.ink);
        if (wide) y += 12; else if (i & 1) y += 11;
      });
      if (c.dev) { wrapWords('PLAYTEST CODES USED', Math.floor((wide ? hw : iw) / 8)).forEach(function (l) { G.text(ctx, l, x, y, C.red); y += 10; }); }
      var sx = wide ? x + hw + 12 : x, sy = wide ? top : y + 2, sw = r - sx, sh = end - sy;
      ctx.fillStyle = '#fde8d4'; ctx.fillRect(sx, sy, sw, sh);
      ctx.strokeStyle = C.paperD; ctx.lineWidth = 1; ctx.strokeRect(sx + 0.5, sy + 0.5, sw - 1, sh - 1);
      var im = c.sig && sigs[c.sig];
      if (c.sig && im === undefined && /^data:image\/png;base64,/.test(c.sig)) { sigs[c.sig] = null; (function (u) { var g = new Image(); g.onload = function () { sigs[u] = g; draw(); }; g.src = u; })(c.sig); }
      if (im) {
        var k = Math.min((sw - 8) / im.width, (sh - 8) / im.height); if (k >= 1) k = Math.min(2, Math.floor(k));
        var gw = Math.round(im.width * k), gh = Math.round(im.height * k), gx = Math.round(sx + (sw - gw) / 2), gy = Math.round(sy + (sh - gh) / 2);
        ctx.imageSmoothingEnabled = false;
        for (var d = 0; d < (k < 1 ? 4 : 1); d++) ctx.drawImage(im, gx + (d & 1), gy + (d >> 1), gw, gh);     // a thin pen stays whole made smaller
      }
    }
    // <  BACK  DELETE  >
    var bw = 64, bx = Math.round(c ? cx - bw - 4 : cx - bw / 2), bon = !c || cardFocus === 'back';
    stBox(bx, by, bw, backH, 'live', bon); G.textC(ctx, 'BACK', bx + bw / 2, by + 4, bon ? C.gold : C.paper);
    if (c) {
      var dx = cx + 4, sure = delArmed(); stBox(dx, by, bw, backH, sure ? 'armed' : 'live', !bon);
      G.textC(ctx, sure ? 'SURE?' : 'DELETE', dx + bw / 2, by + 4, sure ? C.white : bon ? C.paper : C.gold);
      hit.push({ x: dx, y: by, w: bw, h: backH, id: 'delete', fn: delTap });
    }
    hit.push({ x: bx, y: by, w: bw, h: backH, id: 'back', fn: function () { back(); } });
    if (scards.length > 1) [['<', -1, cx - 68 - 48], ['>', 1, cx + 68 + 8]].forEach(function (a) {
      stBox(a[2], by, 40, backH, 'live', false); G.textC(ctx, a[0], a[2] + 20, by + 4, C.paper);
      hit.push({ x: a[2], y: by, w: 40, h: backH, id: a[1] < 0 ? 'newer' : 'older', fn: function () { turnCard(a[1]); } });
    });
  }
  // tests/savestatetest.py: what the page shows and where its buttons are
  window._menuState = function () {
    return { page: page, mode: info.mode, card: cardAt, cards: scards.length, sure: delArmed(), focus: focus, arm: arm, msg: stMsg && Date.now() - stMsgAt < 3000 ? stMsg : '', W: W, H: H,
             buttons: hit.filter(function (b) { return b.id; }).map(function (b) { return [b.id, b.x, b.y, b.w, b.h]; }) };
  };

  // tests/savemenutest.py (0.20): the rows, the toast and the question showing
  window._menuRows = function () {
    return { page: page, sel: sel, rows: rows.map(function (r) { return r.label || r.head || ''; }),
             toast: toastT > tick ? toastMsg : '', confirm: confirm ? confirm.q : null };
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
    hit.push({ x: x + w / 2, y: y + 20, w: w / 2, h: 24, fn: function () { var c = confirm; confirm = null; if (c.no) c.no(); } });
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
