/* link.js - the Link screen for Wario Land 2 Dual (window.Native: MainActivity.LinkBridge). One canvas at Game Boy scale,
 * one IIFE, a hit list rebuilt each frame. Everything it shows comes from the game: RAM (WL2-RAM.md), the level map the
 * game unpacked (N.level()), VRAM tiles and palettes (N.video()), the stage cards' text in the ROM (N.rom()), and the title
 * screen and font the player's ROM drew on first start (N.title(), N.font()). 0.23's layout, after
 * the user's picture: maroon header bars, cream and pink panels, line icons with tick boxes, in the stage card's own font.
 *   MAP      the stage drawn from its own tiles (Shantae Link's way): x1 around Wario, x1/2, ALL the places he has been
 *            in this stage, each in its own colours; drag to look around, tap to change the size.
 *   STAGE    the card's chapter and story, coins, this stage's treasure / picture / clear, the game's totals
 *   OPTIONS  four save state cards (Dual Playbook 12-save-states.md), PAUSE GAME, BACK TO GAME
 * Outside a stage (title, stage select, cards, story scenes, menus) the quiet screen: the game's logo, FF only. Doors,
 * pipes and loading steps inside a stage keep the tabs (0.1 flashed the logo at every door). */
(function () {
  'use strict';
  var G = GbGfx, N = window.Native || null;
  var DUAL = !!(N && N.dual && N.dual());
  var RA = !!(N && N.ra);                      // Wario Land 2 Link: the game runs in RetroArch (linkapp/ra.js builds Native)
  var cv = document.getElementById('c'), ctx = cv.getContext('2d');
  var W = 320, H = 240, tick = 0, hit = [], over = 0;     // over: px STAGE lacks (tests)
  var LS = 'w2.';
  function load(k, d) { try { var v = localStorage.getItem(LS + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }
  function store(k, v) { try { localStorage.setItem(LS + k, JSON.stringify(v)); } catch (e) {} }
  var tab = load('tab', 'map');
  if (['map', 'stage', 'options'].indexOf(tab) < 0) tab = 'map';
  var LOOK = window.W2Screen || null;             // SCREEN LOOK (0.24, screen.js): the Dual's setting; Wario Land 2 Link has none
  if (LOOK && N && N.screen) LOOK.set(N.screen());
  window.onScreen = function (v) { if (LOOK) { LOOK.set(v); draw(); } };
  var BIG = N && N.buttons ? Math.max(1, (N.buttons() | 0) / 100) : 1;     // SETTINGS > SCREENS > LINK BUTTONS
  // The stage card's colours (parchment, the rolls' maroon and pink, black ink) on a dark maroon-brown, and Wario's yellow
  // for what's lit. (0.2-0.4 had the card's grass green behind it all; the user found it harsh.)
  var C = { bg: '#2e1d22', bgD: '#1f1216', paper: '#f0d0c0', paperD: '#d4a494', roll: '#a04858', rollD: '#561c2c',
            rollL: '#e89080', ink: '#200c0c', inkL: '#8a5450', gold: '#f8c838', white: '#f8f8f0', red: '#e02828',
            blue: '#2870c8' };

  // ------------------------------------------------------------------ layout (page contract: whole-pixel, low resolution)
  function resize() {
    var r = innerWidth / Math.max(1, innerHeight);
    if (r >= 1.3) { H = 240; W = Math.round(240 * r); } else { W = 256; H = Math.round(256 / r); }
    // two canvas pixels a page pixel (0.23), so letters at 1.5 times stay whole
    cv.width = W * 2; cv.height = H * 2; ctx.setTransform(2, 0, 0, 2, 0, 0); ctx.imageSmoothingEnabled = false;
    draw();
  }
  addEventListener('resize', resize);
  window.onLayout = function () { BIG = N && N.buttons ? Math.max(1, (N.buttons() | 0) / 100) : 1; resize(); };

  // ------------------------------------------------------------------ the game's state (WL2-RAM.md)
  // ... and the Time Attack clock ($D542 minutes, $D543 seconds, $D544 frames: BCD) and the room number ($D535, set at each door)
  var SPEC = 'C6F1:2,D510:1,D504:7,D50B:5,D513:7,D51A:7,D521:8,FFAD:4,D53A:5,C674:4,D533:1,D542:3,D535:1';
  var st = null, good = null, lastPk = null, lastStage = -1, levelAt = 0, level = null, tables = null, video = null, videoAt = 0;
  function hexBytes(h) { var a = new Uint8Array(h.length >> 1); for (var i = 0; i < a.length; i++) a[i] = parseInt(h.substr(i * 2, 2), 16); return a; }
  function bcd(v) { return (v >> 4) * 10 + (v & 15); }
  function bit(arr, i) { return (arr[i >> 3] >> (i & 7)) & 1; }
  function count(arr, n) { var c = 0; for (var i = 0; i < n; i++) c += bit(arr, i); return c; }
  function poll() {
    if (!N || !N.running || !N.running()) { st = null; good = lastPk = null; return; }
    var h = N.mem(SPEC);
    if (!h || h.length < 110) { st = null; good = lastPk = null; return; }
    var b = hexBytes(h);
    var prev = st;
    st = { mode: b[0], screen: b[1], stage: b[2], treasures: b.subarray(3, 10),
           bank: bcd(b[10]) * 10000 + bcd(b[11]) * 100 + bcd(b[12]), coins: bcd(b[13]) * 100 + bcd(b[14]),
           pieces: b.subarray(15, 22), unlocked: b.subarray(22, 29), endings: b[29], cleared: b.subarray(30, 37),
           camY: b[37] << 8 | b[38], camX: b[39] << 8 | b[40], wy: b[41] << 8 | b[42], wx: b[43] << 8 | b[44], facing: b[45],
           sec: { y1: b[46], y0: b[47], x0: b[48], x1: b[49] }, found: b[50],
           clock: (bcd(b[51]) * 60 + bcd(b[52])) * 60 + bcd(b[53]), room: b[54] };
    // The progress bytes ($D504-$D528) are taken only when two reads in a row agree and the stage card isn't up: as the
    // card ends (screen $0D) the game uses $D521-$D528 as scratch for a frame or two (04 04 04 ... then back), and 0.4/0.5
    // read that as a new clear and opened the report card at stage starts (tests/endingtest.py).
    var pk = h.substr(6, 68), calm = !(st.mode === 3 && st.screen >= 0x0B && st.screen < 0x10);
    if (calm && pk === lastPk) {
      good = { treasures: st.treasures.slice(), pieces: st.pieces.slice(), unlocked: st.unlocked.slice(),
               endings: st.endings, cleared: st.cleared.slice() };
    }
    lastPk = calm ? pk : null;
    st.trusted = !!good;
    if (good) { st.treasures = good.treasures; st.pieces = good.pieces; st.unlocked = good.unlocked;
                st.endings = good.endings; st.cleared = good.cleared; }
    st.play = st.mode === 3 && (st.screen & 15) === 1;
    // in a stage: play, doors and pipes, loading steps; not the card ($0B-$0D) or the end ($5x)
    st.inStage = st.mode === 3 && st.screen >= 0x10 && st.screen < 0x50;
    if (!st.play && prev && prev.inStage && st.inStage) {          // a door: the last place and section stay on the map
      st.camX = prev.camX; st.camY = prev.camY; st.wx = prev.wx; st.wy = prev.wy; st.sec = prev.sec;
    }
    var now = Date.now();
    st.since = st.play ? (prev && prev.play ? prev.since : now) : 0;   // when play last started (the fade-in is over)
    timeAttack();
    watchEndings(prev);
    // After a door the new room's picture is taken as soon as 300 ms of play have passed (0.8; 0.2-0.7 waited for the
    // next 600 ms video read, so the MAP showed the room left behind for up to a second; tests/roomlink.py)
    var due = st.play && videoAt <= st.since + 300 && now > st.since + 300;
    if (st.play && (st.stage !== lastStage || now - levelAt > 2500 || !level || (due && levelAt <= st.since))) {
      lastStage = st.stage; levelAt = now;
      var l = N.level ? G.b64(N.level()) : null;
      level = l && l.length >= 160 * 96 ? l : null;
      var t = N.mem('C400:512,w4:D400:512');
      tables = t && t.length >= 2048 ? hexBytes(t) : null;
    }
    if (st.play && (!video || now - videoAt > 600 || due)) {
      var v = N.video ? G.b64(N.video()) : null;
      if (v && v.length >= 0x4125 + 192) { video = v; videoAt = now; }
    }
  }

  // ------------------------------------------------------------------ the cards' names, from the ROM (WL2-RAM.md "Stage names")
  // Bank $22 from $5E2C: one card per story in stage order, in the card's own tiles. A card: [FINAL] CHAPTER [digit pair],
  // the chapter's name, [FINAL] STORY [digit pair], the story's name. The card breaks names into lines of 10 from the end of
  // a numbered header (from the header itself after a FINAL one); where a line ends and the next starts mid-word the text
  // has no space, so one goes back there.
  var names = null;
  function cardChar(b) {
    if (b === 0x20) return ' ';
    if (b >= 0xE0 && b <= 0xF9) return String.fromCharCode(97 + b - 0xE0);
    if (b >= 0xC0 && b <= 0xD9) return String.fromCharCode(65 + b - 0xC0);
    if (b >= 0x5D && b <= 0x5F) return 'ABC'[b - 0x5D];
    if (b >= 0x44 && b <= 0x5A) return String.fromCharCode(b);
    if (b >= 0x3A && b <= 0x43) return '#';
    return { 0x21: '!', 0x5B: "'", 0x5C: "'", 0x2D: '-', 0xFA: '?' }[b] || '~';
  }
  function readNames() {
    if (names || !N || !N.rom) return names;
    var raw = G.b64(N.rom(0x089E2C, 0x1200));
    if (raw.length < 0x1200) return null;
    var s = ''; for (var i = 0; i < raw.length; i++) s += cardChar(raw[i]);
    var re = /(?:THE REALLY\s+)?(?:FINAL\s+)?(CHAPTER|STORY)(?: ##)?/g, heads = [], m;
    while ((m = re.exec(s))) heads.push([m.index, m.index + m[0].length, m[1], m[0]]);
    function field(a, b) {
      var raw2 = s.substring(a, b), out = '';
      for (var k = 0; k < raw2.length; k++) {
        var c = raw2[k];
        if (k > 0 && k % 10 === 0 && raw2[k - 1] !== ' ' && ' !?'.indexOf(c) < 0 && "-'".indexOf(raw2[k - 1]) < 0) out += ' ';
        out += c;
      }
      return out.split(/\s+/).join(' ').trim();
    }
    var list = [];
    for (var k = 0; k + 1 < heads.length; k++) {
      if (heads[k][2] !== 'CHAPTER' || heads[k + 1][2] !== 'STORY') continue;
      var hc = heads[k], hs = heads[k + 1], nx = heads[k + 2] ? heads[k + 2][0] : s.length;
      var a = hc[1] + (/##$/.test(hc[3]) && s.substr(hc[1], 2) === '  ' ? 2 : 0);
      var b2 = hs[1] + (/##$/.test(hs[3]) && s.substr(hs[1], 2) === '  ' ? 2 : 0);
      var e = nx; while (e > b2 && s[e - 1] === ' ') e--;
      list.push({ chapter: field(a, hs[0]), story: field(b2, e), final: /FINAL/.test(hc[3]), finalStory: /FINAL/.test(hs[3]) });
    }
    if (list.length >= 50) names = list;
    return names;
  }
  /** "1-1", "?3-2": the game's own numbering for stage s (chapters 1-5, then the five hidden ones, ?5 before ?4) */
  function stageNo(s) {
    if (s < 25) return (Math.floor(s / 5) + 1) + '-' + (s % 5 + 1);
    if (s < 50) return '?' + ['1', '2', '3', '5', '4'][Math.floor((s - 25) / 5)] + '-' + (s % 5 + 1);
    return s === 50 ? 'TIME ATTACK' : '';
  }

  // ------------------------------------------------------------------ input: taps, and drags on the map
  function tap(x, y, w, h, fn, id, pan) { hit.push({ x: x, y: y, w: w, h: h, fn: fn, id: id || '', pan: pan || null }); }
  var drag = null;
  function at(e) {
    var r = cv.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height, q = LOOK ? LOOK.from(x, y) : [x, y];
    return { x: q[0] * W, y: q[1] * H };
  }
  cv.addEventListener('pointerdown', function (e) {
    var p = at(e);
    for (var i = hit.length - 1; i >= 0; i--) {
      var b = hit[i];
      if (p.x >= b.x && p.x < b.x + b.w && p.y >= b.y && p.y < b.y + b.h) {
        if (b.pan) {
          drag = { x: p.x, y: p.y, moved: 0, fn: b.fn, pan: b.pan, pen: b.id === 'sign' };
          if (drag.pen) { b.pan(0, 0, p.x, p.y); draw(); }   // a dot where the finger lands
          try { cv.setPointerCapture(e.pointerId); } catch (er) {}
          return;
        }
        if (!(b.id.indexOf('save') === 0 || b.id.indexOf('load') === 0)) arm = null;
        b.fn(); draw(); return;
      }
    }
    if (arm) { arm = null; draw(); }
  });
  cv.addEventListener('pointermove', function (e) {
    if (!drag) return;
    var p = at(e), dx = p.x - drag.x, dy = p.y - drag.y;
    drag.moved += Math.abs(dx) + Math.abs(dy);
    if (drag.pen || drag.moved > 4) drag.pan(dx, dy, p.x, p.y);     // the pen draws every move; the map waits for a drag
    drag.x = p.x; drag.y = p.y;
    draw();
  });
  cv.addEventListener('pointerup', function () { if (!drag) return; var d = drag; drag = null; if (d.moved <= 4) { arm = null; d.fn(); } draw(); });
  cv.addEventListener('pointercancel', function () { drag = null; });
  function setTab(t) { tab = t; store('tab', t); arm = null; }

  // ------------------------------------------------------------------ drawing helpers (0.23's layout, after the user's picture:
  // full-width maroon header bars, cream and pink panels, line icons with tick boxes; the game's own font)
  var U = { edge: '#22151c', head: '#a04058', headL: '#c06070', tab: '#702c40', tabL: '#a04058', cream: '#f0d4c0', card: '#fde8d4', pink: '#e8bcac',
            line: '#c89080', ink: '#301828', dim: '#8a5054', mar: '#782c44', gold: '#fcc44c', onHead: '#fdeede' };
  function rect(x, y, w, h, c) { ctx.fillStyle = c; ctx.fillRect(x, y, w, h); }
  function box(x, y, w, h, fill, line) {
    rect(x, y, w, h, fill);
    if (line) { ctx.strokeStyle = line; ctx.lineWidth = 1; ctx.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1); }
  }
  /** A maroon roll h px tall and the card's scroll between two (Link's setup screen) */
  function roll(x, y, w, h) { rect(x, y, w, h, C.rollD); rect(x + 1, y + 1, w - 2, h - 2, C.roll); rect(x + 2, y + 1, w - 4, 1, C.rollL); }
  function scroll(x, y, w, h) { box(x, y + 3, w, h - 6, C.paper, C.rollD); roll(x - 1, y, w + 2, 6); roll(x - 1, y + h - 6, w + 2, 6); }
  /** A button: 'off' maroon, 'on' cream, 'gold' lit, 'dim' unusable, 'armed' red */
  function btn(x, y, w, h, label, kind) {
    var f = { on: U.cream, off: U.head, gold: U.gold, dim: U.pink, armed: C.red }[kind];
    var t = { on: U.mar, off: U.onHead, gold: U.ink, dim: U.dim, armed: '#fff' }[kind];
    box(x, y, w, h, f, kind === 'dim' ? U.line : U.edge);
    if (kind === 'off') rect(x + 1, y + 1, w - 2, 1, U.headL);
    textC(label, x + w / 2, y + Math.round((h - 7) / 2), t);
  }
  /** The header bar, h px tall from y 2 */
  function header(h) { rect(2, 2, W - 4, h, U.head); rect(2, 2, W - 4, 1, U.headL); }
  /** A size at SETTINGS > SCREENS > LINK BUTTONS */
  function big(n) { return Math.round(n * BIG); }
  // z: 1, 1.5 (whole on the canvas's two pixels a page pixel), 2, 3
  function tw(s, z) { return String(s).length * 8 * (z || 1); }
  function text(s, x, y, c, z) {
    if (window._textLog) window._textLog.push([String(s), x, y, tw(s, z), 7 * (z || 1)]);       // tests/linklayouttest.py
    G.text(ctx, s, x, y, c || U.ink, z || 1);
  }
  function textC(s, cx, y, c, z) { text(s, Math.round((cx - tw(s, z) / 2) * 2) / 2, y, c, z); }
  function textR(s, rx, y, c, z) { text(s, rx - tw(s, z), y, c, z); }
  /** How many letters go in w */
  function chars(w, z) { return Math.max(4, Math.floor((w + 1) / (8 * (z || 1)))); }
  // line icons, drawn here: in colour once done, an outline until then
  var IC = {
    chest: ['..########..', '.#gggggggg#.', '#gggggggggg#', '############', '#rrrr##rrrr#', '#rrrr##rrrr#', '#rrrrrrrrrr#', '#rrrrrrrrrr#', '############'],
    chest0: ['..########..', '.#........#.', '#..........#', '############', '#....##....#', '#....##....#', '#..........#', '#..........#', '############'],
    pic: ['############', '#bbbbbbbbbb#', '#bwwbbbbbbb#', '#bwwbbbgbbb#', '#bbbbbgggbb#', '#bbgbgggggb#', '#bggggggggg#', '#gggggggggg#', '############'],
    pic0: ['############', '#..........#', '#.##.......#', '#.##...#...#', '#.....###..#', '#..#.#####.#', '#.#########', '#..........#', '############'],
    flag: ['##.........', '#########..', '##rrrrrr#..', '##rrrrrr#..', '##rrrrrr#..', '#########..', '##.........', '##.........', '##.........', '####.......'],
    flag0: ['##.........', '#########..', '##......#..', '##......#..', '##......#..', '#########..', '##.........', '##.........', '##.........', '####.......'],
    coin: ['..######..', '.#gggggg#.', '#ggg##ggg#', '#ggg##ggg#', '#ggg##ggg#', '#ggg##ggg#', '#ggg##ggg#', '#ggg##ggg#', '.#gggggg#.', '..######..']
  };
  function icon(n, x, y, c) {
    var pal = { '#': c, g: U.gold, r: U.head, b: '#4888c8', w: '#fff' };
    IC[n].forEach(function (r, j) { for (var i = 0; i < r.length; i++) if (r[i] !== '.') rect(x + i, y + j, 1, 1, pal[r[i]]); });
  }
  function check(x, y, on) {
    box(x, y, 10, 10, on ? U.gold : 'rgba(0,0,0,0)', on ? U.ink : U.dim);
    if (on) [[2, 4], [3, 5], [4, 6], [5, 5], [6, 4], [7, 3]].forEach(function (p) { rect(x + p[0], y + p[1], 1, 2, U.ink); });
  }
  function fit(s, n) { s = String(s); return s.length <= n ? s : n <= 1 ? s.substr(0, n) : s.substr(0, n - 1) + '.'; }
  /** Words into lines of at most n characters */
  function wrap(s, n) {
    var out = [], line = '';
    String(s).split(' ').forEach(function (w) {
      if (!line) line = w; else if ((line + ' ' + w).length <= n) line += ' ' + w; else { out.push(line); line = w; }
    });
    if (line) out.push(line);
    return out;
  }

  // ------------------------------------------------------------------ the quiet screen: the logo from the title screen
  // Rows 0-47 of the title: the logo on a white banner with a frame. The banner's full-width lines and edge columns go, and
  // its white is cleared from the outside in (a fill through white from the frame), so white inside the letters stays.
  var logo = null;
  function makeLogo() {
    if (logo !== null) return logo;
    var b = N && N.title ? G.b64(N.title()) : null;
    if (!b || b.length !== 160 * 144 * 2) return (logo = false);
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
  function quiet() {
    var L = makeLogo();
    rect(0, 0, W, H, C.bg);
    if (L) {                                        // as big as the screen takes in whole pixels, centred by its ink
      var s = Math.max(1, Math.floor(Math.min((W - 16) / L.w, (H - 48) / L.h)));
      ctx.drawImage(L.img, L.x0, L.y0, L.w, L.h, Math.round(W / 2 - L.w * s / 2), Math.round(H / 2 - L.h * s / 2) - 8, L.w * s, L.h * s);
    } else {                                        // no title capture (Wario Land 2 Link): the name in the card's font
      var sc = W >= 13 * 16 + 16 ? 2 : 1;
      G.textC(ctx, 'WARIO LAND II', W / 2, Math.round(H / 2 - 4 * sc) - 8, C.paper, sc);
      if (RA) textC('LINK', W / 2, Math.round(H / 2 + 4 * sc), C.rollL);
    }
    ffTab();
  }

  // ------------------------------------------------------------------ Wario Land 2 Link: what stops the link, and setup
  var RA_WHY = { norom: ['PICK YOUR WARIO LAND II ROM', 'FOR THE MAP AND STAGE NAMES'],
                 badrom: ['THAT ROM IS NOT WARIO LAND II', 'PICK THE USA, EUROPE ROM'],
                 noreply: ['NO REPLY FROM RETROARCH', 'IS IT RUNNING ON THIS DEVICE?'],
                 nogame: ['RETROARCH: NO GAME RUNNING', 'LOAD WARIO LAND II'],
                 wrong: ['RETROARCH RUNS ANOTHER GAME', 'LOAD WARIO LAND II (USA, EUROPE)'],
                 nomap: ['THIS CORE HAS NO MEMORY MAP', 'USE THE GAMBATTE CORE'] };
  /** Link 0.2 (the user: the launcher's pixel art island behind the setup screen only): the Dual's menu/scene.js, which the
   *  Link's build adds to the page. Wide screens: the name across the top over the sea, the scroll on the left, the island
   *  on the right. Tall ones: the island between the name and the scroll. Without scene.js (the Dual) the plain screen. */
  function raIdleScene(s, why) {
    var lh = 11, tall = W < H * 1.15, sc = W >= 13 * 16 + 16 ? 2 : 1, ty = 6;
    var sw = tall ? W - 12 : Math.min(W - 12, Math.max(196, Math.round(W * 0.6)));
    var n = Math.floor((sw - 16) / 8);
    function wrapName(t) {                                  // never break "WARIO LAND II" before its II
      return wrap(String(t).replace(/LAND II/g, 'LAND~II'), n).map(function (l) { return l.replace(/~/g, ' '); });
    }
    var lines = wrapName(why[0]).map(function (t) { return [t, s.problem && s.problem !== 'norom' ? C.red : C.ink]; });
    var second = window.raRomMsg && /rom/.test(s.problem) ? [window.raRomMsg, C.red] : why[1] ? [why[1], C.inkL] : null;
    if (second) wrapName(second[0]).forEach(function (t) { lines.push([t, second[1]]); });
    var steps = [['USE RETROARCH NIGHTLY', C.roll], ['1 SETTINGS > NETWORK >', C.ink], ['  NETWORK COMMANDS: ON', C.ink],
                 ['2 COMMAND PORT 55355', C.ink], ['3 CORE: GAMBATTE', C.ink], ['4 LOAD WARIO LAND II', C.ink]];
    var foot = s.version ? ['RETROARCH ' + s.version, 'LINK V' + N.version()] : ['LINK V' + N.version()];
    if (foot.length > 1 && (foot[0] + '   ' + foot[1]).length <= n) foot = [foot[0] + '   ' + foot[1]];
    var bh = Math.max(14, Math.round(14 * BIG)), top = ty + 8 * sc + 8;
    var need = 10 + 14 + lines.length * lh + 6 + steps.length * lh + 6 + bh + 4 + foot.length * 10 + 10;
    var sh = Math.min(H - top - 6, need), sx = 6, sy = tall ? H - 6 - sh : top + ((H - top - 6 - sh) >> 1);
    var box = tall ? { x: 0, y: top, w: W, h: Math.max(20, sy - top - 2) } : { x: sx + sw + 2, y: top, w: W - sw - 8, h: H - top };
    WScene.draw(ctx, W, H, Math.floor(tick * 2 / 3), box);  // the scene runs at 20 steps a second, the page at 30
    G.textC(ctx, 'WARIO LAND II', W / 2 + 1, ty + 1, C.rollD, sc);
    G.textC(ctx, 'WARIO LAND II', W / 2, ty, C.roll, sc);
    scroll(sx, sy, sw, sh);
    var cx = sx + sw / 2, y = sy + 10;
    textC('LINK FOR RETROARCH', cx, y, C.inkL); y += 14;
    lines.forEach(function (l) { textC(l[0], cx, y, l[1]); y += lh; });
    y += 6;
    var by = sy + sh - 10 - foot.length * 10 - 4 - bh, bw = Math.min(120, sw - 24);
    var x = Math.round(cx - 11 * 8);
    steps.forEach(function (l) { if (y + 8 <= by - 4) { text(l[0], x, y, l[1]); y += lh; } });
    btn(Math.round(cx - bw / 2), by, bw, bh, s.rom ? 'NEW ROM' : 'PICK ROM', 'off');
    tap(Math.round(cx - bw / 2), by, bw, bh, function () { N.pickRom(); }, 'pickrom');
    foot.forEach(function (f, i) { textC(fit(f, n), cx, by + bh + 4 + i * 10, C.inkL); });
  }
  function raIdle(s) {
    var why = RA_WHY[s.problem] || ['WAITING FOR THE GAME', ''], y = 8, lh = 11;
    if (window.WScene) return raIdleScene(s, why);
    rect(0, 0, W, H, C.bg);
    scroll(6, 4, W - 12, H - 8);
    y = 14;
    G.textC(ctx, 'WARIO LAND II', W / 2, y, C.roll, W >= 232 ? 2 : 1); y += W >= 232 ? 20 : 12;
    textC('LINK FOR RETROARCH', W / 2, y, C.inkL); y += 16;
    textC(fit(why[0], Math.floor((W - 24) / 8)), W / 2, y, s.problem && s.problem !== 'norom' ? C.red : C.ink); y += lh;
    if (window.raRomMsg && /rom/.test(s.problem)) { textC(fit(window.raRomMsg, Math.floor((W - 24) / 8)), W / 2, y, C.red); y += lh; }
    else if (why[1]) { textC(fit(why[1], Math.floor((W - 24) / 8)), W / 2, y, C.inkL); y += lh; }
    y += 6;
    var x = Math.max(14, Math.floor((W - 30 * 8) / 2));
    [['USE RETROARCH NIGHTLY', C.roll], ['1 SETTINGS > NETWORK >', C.ink], ['  NETWORK COMMANDS: ON', C.ink],
     ['2 COMMAND PORT 55355', C.ink], ['3 CORE: GAMBATTE', C.ink], ['4 LOAD WARIO LAND II', C.ink]]
      .forEach(function (l) { if (y < H - 52) { text(l[0], x, y, l[1]); y += lh; } });
    var bh = Math.max(14, Math.round(14 * BIG)), bw = Math.min(120, Math.floor((W - 24) / 2)), by = H - 26 - bh;
    btn(W / 2 - bw / 2, by, bw, bh, s.rom ? 'NEW ROM' : 'PICK ROM', 'off');
    tap(W / 2 - bw / 2, by, bw, bh, function () { N.pickRom(); }, 'pickrom');
    var foot = s.version ? 'RETROARCH ' + s.version + '   LINK V' + N.version() : 'LINK V' + N.version();
    textC(fit(foot, Math.floor((W - 24) / 8)), W / 2, H - 21, C.inkL);
  }
  // the freeze report (Shantae Link 0.9): what had stalled last time, shown once
  var hangMsg = RA && N.lastHang ? (N.lastHang() || '') : '';
  function hangBar() {
    if (!hangMsg) return;
    rect(0, 0, W, 22, C.rollD);
    textC('THE APP FROZE LAST TIME: TAP', W / 2, 2, C.white);
    textC(fit(String(hangMsg).toUpperCase(), Math.floor(W / 8)), W / 2, 12, C.gold);
    tap(0, 0, W, 22, function () { hangMsg = ''; }, 'hang');
  }

  // ------------------------------------------------------------------ the FF tab (bottom right) and the tab bar
  var ffOn = false;
  function oneTab(x, y, w, h, s, on, lit) {
    rect(x, y, w, h, on ? U.cream : lit ? U.gold : U.tab); rect(x, y, w, on ? 2 : 1, on ? U.gold : U.tabL);
    textC(s, x + w / 2, y + Math.round((h - 7) / 2) + 1, on || lit ? U.ink : U.onHead);
  }
  function ffTab() {
    if (!N || !N.ff) return;
    var w = big(32), h = big(21), x = W - 2 - w, y = H - 2 - h;
    if (tick % 10 === 0) ffOn = N.ff(-1);
    oneTab(x, y, w, h, 'FF', false, ffOn);
    tap(x - 2, y - 1, w + 4, h + 3, function () { ffOn = N.ff(2); }, 'ff');
  }
  var TABS = [['map', 'MAP'], ['stage', 'STAGE'], ['options', 'OPTIONS']];
  function tabBar() {
    var h = big(21), y = H - 2 - h, fw = N && N.ff ? big(32) + 2 : 0, w = (W - 4 - fw) / 3;
    TABS.forEach(function (t, i) {
      var x = 2 + Math.round(i * w), x1 = 2 + Math.round((i + 1) * w) - (i < 2 ? 2 : 0);
      oneTab(x, y, x1 - x, h, w < 60 && t[0] === 'options' ? 'OPT.' : t[1], tab === t[0]);
      tap(x, y - 1, x1 - x + 2, h + 3, function () { setTab(t[0]); }, 'tab' + t[0]);
    });
    ffTab();
  }
  /** Where a page's panel ends, over the tabs */
  function bottom() { return H - big(21) - 4; }

  // ------------------------------------------------------------------ MAP: the stage drawn from its own tiles
  // Each block's 2 x 2 tiles (the tables at $C400 and bank 4 $D400) in live VRAM, coloured as the core shows them. The
  // section Wario is in is drawn when he arrives and every 2 s (coins taken, blocks broken); a half-size copy is kept for
  // the stage, so ALL shows every place he has been, each in its own colours (each place has its own palettes). Only
  // places he has been: a stage 48 blocks tall leaves other data in the map's lower rows, and the rest would be spoilers.
  var zoom = load('mapZoom', 2);                       // 1: x1 (a game pixel a page pixel), 2: x1/2 (the default, 0.7), 0: ALL
  if ([0, 1, 2].indexOf(zoom) < 0) zoom = 1;
  var builtFrom = null, blocks = null, blocks2 = null;  // per video snapshot: 128 blocks, 16 x 16 and 8 x 8, as pixels
  var cur = null, pics = {}, picsStage = -1, viewX = null, viewY = null, panX = 0, panY = 0, panAt = 0;
  function cycleZoom() { zoom = zoom === 1 ? 2 : zoom === 2 ? 0 : 1; store('mapZoom', zoom); viewX = null; panX = panY = 0; }
  function buildBlocks() {
    if (builtFrom === video && blocks) return;
    builtFrom = video;
    var lcdc = video[0x4120], lut = new Uint32Array(32), b = new Uint32Array(128 * 256), b2 = new Uint32Array(128 * 64);
    for (var i = 0; i < 32; i++) { var o = 0x4125 + i * 3; lut[i] = (0xFF000000 | video[o + 2] << 16 | video[o + 1] << 8 | video[o]) >>> 0; }
    for (var bl = 0; bl < 128; bl++) for (var q = 0; q < 4; q++) {
      var t = tables[bl * 4 + q], a = tables[512 + bl * 4 + q], pb = (a & 7) * 4, qx = (q & 1) * 8, qy = (q >> 1) * 8;
      var off = (lcdc & 16 ? t * 16 : 0x1000 + ((t ^ 0x80) - 0x80) * 16) + (a & 8 ? 0x2000 : 0);
      for (var y = 0; y < 8; y++) {
        var ry = a & 64 ? 7 - y : y, lo = video[off + ry * 2], hi = video[off + ry * 2 + 1];
        for (var x = 0; x < 8; x++) {
          var rx = a & 32 ? 7 - x : x;
          b[bl * 256 + (qy + y) * 16 + qx + x] = lut[pb + (((lo >> (7 - rx)) & 1) | (((hi >> (7 - rx)) & 1) << 1))];
        }
      }
    }
    for (var k = 0; k < 128; k++) for (var yy = 0; yy < 8; yy++) for (var xx = 0; xx < 8; xx++) {   // each 2 x 2 averaged
      var R = 0, Gn = 0, B = 0;
      for (var dy = 0; dy < 2; dy++) for (var dx = 0; dx < 2; dx++) {
        var cc = b[k * 256 + (yy * 2 + dy) * 16 + xx * 2 + dx]; R += cc & 255; Gn += (cc >>> 8) & 255; B += (cc >>> 16) & 255;
      }
      b2[k * 64 + yy * 8 + xx] = (0xFF000000 | (B >> 2) << 16 | (Gn >> 2) << 8 | (R >> 2)) >>> 0;
    }
    blocks = b; blocks2 = b2;
  }
  /** The level in rect (game pixels, whole blocks) as a canvas: a pixel each (sd 1) or at half size (sd 2) */
  function render(rc, sd) {
    var bw = rc.w >> 4, bh = rc.h >> 4, cs = 16 / sd, w2 = bw * cs, h2 = bh * cs, c0 = rc.x >> 4, r0 = rc.y >> 4;
    var c2 = document.createElement('canvas'); c2.width = Math.max(1, w2); c2.height = Math.max(1, h2);
    var x2 = c2.getContext('2d'), id = x2.createImageData(c2.width, c2.height), u = new Uint32Array(id.data.buffer);
    var src = sd === 1 ? blocks : blocks2;
    for (var r = 0; r < bh; r++) for (var c = 0; c < bw; c++) {
      var k = level[(r0 + r) * 160 + c0 + c] & 0x7F, o = r * cs * w2 + c * cs, s0 = k * cs * cs;
      for (var y = 0; y < cs; y++) u.set(src.subarray(s0 + y * cs, s0 + y * cs + cs), o + y * w2);
    }
    x2.putImageData(id, 0, 0);
    return { cv: c2, rect: rc, at: Date.now() };
  }
  function secRect() {
    var s = st.sec, x0 = s.x0 * 256, y0 = s.y0 * 256, x1 = Math.min(s.x1 * 256, 2560), y1 = Math.min(s.y1 * 256, 1536);
    return x1 > x0 && y1 > y0 ? { x: x0, y: y0, w: x1 - x0, h: y1 - y0 } : null;
  }
  function prepMap() {
    if (!level || !tables || !video) return false;
    buildBlocks();
    if (picsStage !== st.stage) { pics = {}; picsStage = st.stage; cur = null; viewX = null; }
    var s = st.sec, key = s.x0 + ',' + s.y0 + ',' + s.x1 + ',' + s.y1, now = Date.now();
    // a picture only from VRAM taken well into play: the app's snapshot can be 10 frames old, from the fade-in's colours
    if (st.play && videoAt > st.since + 300 && (!cur || cur.key !== key || now - cur.at > 2000)) {
      var rc = secRect();
      if (rc) { if (!cur || cur.key !== key) viewX = null; cur = render(rc, 1); cur.key = key; pics[key] = render(rc, 2); }
    }
    return !!cur;
  }
  // ------------------------------------------------------------------ the stage's treasure door and secret exit (MAP's ?)
  // From the ROM (WL2-RAM.md "Doors and exits", tools/re/secrets.py). Each stage's block handlers: a pointer at 20:5700 +
  // 2 * stage to `ld a,(de); rst $28` and 128 handlers, one per block number. 20:4FBE / 20:4FDA: a treasure door (the
  // treasure game, mode 4); 20:4F60: the secret exit (at the clear, 27:4AF7 unlocks the stage in 27:4B1A's table instead of
  // the next one). Only inside the stage's rooms (00:2C98 + 2 * stage -> bank $0A, 60 pointers to records: Y pages, X
  // pages; records past the 10 x 6 page grid are junk). A door's lower block stands for it; per kind, the sites standing on
  // a 47BC block when there are any (1-1's bedroom portraits reuse the door's block number on a wall). Hidden until the
  // player taps ? on the MAP (per stage).
  var romBanks = {}, secrets = {}, reveal = load('reveal', {}), badges = [];   // badges: where the last ? marks went (tests)
  function romBank(b) {
    if (romBanks[b] !== undefined) return romBanks[b];
    var d = N && N.rom ? G.b64(N.rom(b * 0x4000, 0x4000)) : null;
    return (romBanks[b] = d && d.length === 0x4000 ? d : null);
  }
  function findSecrets(stage) {
    if (secrets[stage] !== undefined) return secrets[stage];
    if (lastStage !== stage) return null;                     // the level in hand is another stage's (the new one is coming)
    var b0 = romBank(0), bA = romBank(0x0A), b20 = romBank(0x20), b27 = romBank(0x27);
    if (!b0 || !bA || !b20 || !b27 || !level || stage >= 0x32) return null;
    function wA(a) { return bA[a - 0x4000] | bA[a - 0x3FFF] << 8; }
    function w20(a) { return b20[a - 0x4000] | b20[a - 0x3FFF] << 8; }
    var rooms = [], p = b0[0x2C98 + stage * 2] | b0[0x2C99 + stage * 2] << 8;
    for (var i = 0; i < 60; i++) {
      var q = wA(p + i * 2);
      if (q < 0x4000 || q >= 0x8000 || bA[q - 0x4000] === 0xFF) continue;
      var yy = bA[q - 0x3FFF], xx = bA[q - 0x3FFE], rm = { x0: xx >> 4, y0: yy >> 4, x1: xx & 15, y1: yy & 15 };
      if (rm.x1 > rm.x0 && rm.y1 > rm.y0 && rm.x1 <= 10 && rm.y1 <= 6) rooms.push(rm);
    }
    var disp = w20(0x5700 + stage * 2), KIND = { 0x4FBE: 'T', 0x4FDA: 'T', 0x4F60: 'S' }, DOOR = { 0x4FBE: 1, 0x4FDA: 1, 0x4F60: 1, 0x4F3A: 1 };
    function hnd(c, r) { return w20(disp + 2 + (level[r * 160 + c] & 0x7F) * 2); }
    function inRoom(c, r) {
      for (var k = 0; k < rooms.length; k++) { var m = rooms[k]; if (c >= m.x0 * 16 && c < m.x1 * 16 && r >= m.y0 * 16 && r < m.y1 * 16) return true; }
      return false;
    }
    var marks = [];
    for (var r = 0; r < 95; r++) for (var c = 0; c < 160; c++) {
      var h = hnd(c, r), k = KIND[h];
      if (!k || !inRoom(c, r)) continue;
      var below = hnd(c, r + 1);
      if (DOOR[below]) continue;                                // the door's upper block: the lower one stands for it
      var last = marks[marks.length - 1], floor = below === 0x47BC;
      if (last && last.k === k && last.r === r && last.c + last.w === c) { last.w++; last.floor = last.floor || floor; }
      else marks.push({ k: k, c: c, r: r, w: 1, floor: floor });
    }
    var keep = [];
    ['T', 'S'].forEach(function (k) {
      var all = marks.filter(function (m) { return m.k === k; }), on = all.filter(function (m) { return m.floor; });
      keep = keep.concat(on.length ? on : all);
    });
    var nt = NOTES[stage];                                     // a secret way out that is an object, not a block (2-4, ?3-4)
    if (nt && nt.mark) keep.push({ k: 'S', c: nt.mark[0], r: nt.mark[1], w: nt.mark[2], floor: true });
    var e = b27[0x4B1A - 0x4000 + stage * 2] | b27[0x4B1B - 0x4000 + stage * 2] << 8, route = null;
    if (e >= 0x4000 && e < 0x8000 && b27[e - 0x4000] === 0x3E) route = b27[e - 0x3FFF];   // `ld a,NN`: the secret route's stage
    return (secrets[stage] = { marks: keep, route: route });
  }
  // ALT ROUTE NOTES (SETTINGS > GAMEPLAY, off by default, N.routeNotes()): how each stage that can lead to another chapter
  // gets there, in words on STAGE (0.13; 0.10-0.12 put it over the MAP) (WL2-RAM.md "Endings and secret routes"). route: the stage that route opens
  // (the note's ink greys once it is open). How sure each one is:
  //   1-1   checked on the PC: left in bed, about 5 s in the game sets the secret route ($C6A7 = $C2, 24:4195).
  //   1-5, 4-4, 4-5   the secret exit block (20:4F60) is in the ROM, at the MAP's S; the way to it is the guides'.
  //   2-4   checked on the PC: the skull block (object type $4B, 34:60F5) in the floor of the room at block 43,46; a
  //         shoulder bash from the side knocks it away and leaves a type $41, which ends the stage on the secret route
  //         ($C6A7 = 2 at 34:6206). The stage's other end (type $07, the far right) writes 1 (30:63AD).
  //   ?3-4  from the ROM: its boss (type $3C, 33:6372, the room at pages 8-9 x 0-1) sets the secret route when its hits
  //         run out ($12 at 33:649D); its exit door (block) goes on to ?3-5.
  //   ?2-5  from the ROM: no exit block, only its boss (type $3D, 33:68CB), which sets the route ($12 at 33:6C99): it
  //         always goes back to 3-1. A note, not a choice.
  // Object types per room: tools/re/roomrecs.py, roomlists.py, objmap.py (WL2-RAM.md "Objects"). mark: the MAP's S for a
  // way out that is an object (block column, row, width), shown with the stage's other secrets under ?.
  // text: sentences (the app's font has . ? and / drawn in; RomGfx EXTRA). Shown on STAGE, with ROUTES for the chart.
  var NOTES = {
    0x00: { route: 0x19, text: ['STAY IN BED: PRESS NOTHING AT THE START AND WARIO SLEEPS IN.', 'THAT LEADS TO SECRET CHAPTER ?1.'] },
    0x04: { route: 0x1E, text: ['A SECRET EXIT LEADS TO SECRET CHAPTER ?2.', 'GROUND POUND WHERE THE COINS POINT DOWN, THEN GO UP AND RIGHT TO A DOOR.'] },
    0x08: { route: 0x23, mark: [42, 45, 2], text: ['A SKULL BLOCK SITS IN THE FLOOR OF A ROOM AT THE BOTTOM LEFT.', 'SHOULDER BASH IT FROM THE SIDE: THE STAGE ENDS AND LEADS TO SECRET CHAPTER ?3.'] },
    0x12: { route: 0x2D, text: ['IN THE SECOND ROOM GO STRAIGHT DOWN AND GROUND POUND THE PURPLE BLOCKS.', 'ONE BREAKS. BELOW IT A SECRET EXIT LEADS TO SECRET CHAPTER ?4.'] },
    0x13: { route: 0x28, text: ['THROW AN ENEMY AT THE WALL BESIDE THE BOSS DOOR.', 'IT HIDES A SECRET EXIT TO SECRET CHAPTER ?5.'] },
    0x22: { route: 0x0A, text: ['BEATING THE BOSS HERE TAKES YOU BACK TO CHAPTER 3.'] },
    0x26: { route: 0x0F, mark: [155, 30, 2], text: ['THIS STAGE HAS A BOSS AS WELL AS AN EXIT.', 'BEAT THE BOSS TO GO TO CHAPTER 4. THE EXIT GOES ON TO ?3-5.'] }
  };
  var notesOn = false, notesAt = 0;
  function routeNotesOn() {                                // asked of the app once a second
    var t = Date.now();
    if (t - notesAt > 1000) { notesAt = t; try { notesOn = !!(N && N.routeNotes && N.routeNotes()); } catch (e) { notesOn = false; } }
    return notesOn;
  }
  function secretsShown() { return !!reveal[st.stage]; }
  function toggleSecrets() { if (reveal[st.stage]) delete reveal[st.stage]; else reveal[st.stage] = 1; store('reveal', reveal); }
  /** Draws the stage's treasure door (T) and secret exit (S) at their places, or at the map's edge pointing the way. */
  function drawSecrets(place, mx, my, mw, mh, z) {
    var S = findSecrets(st.stage);
    if (!S) return;
    badges = [];
    S.marks.forEach(function (m) {
      var done = m.k === 'T' ? bit(st.treasures, st.stage) || st.found : S.route !== null && bit(st.unlocked, S.route);
      var q = place((m.c + m.w / 2) * 16, m.r * 16), x = Math.round(q[0]), y = Math.round(q[1]);
      var inside = x >= mx && x < mx + mw && y >= my && y < my + mh;
      var bx = Math.max(mx + 1, Math.min(mx + mw - 11, x - 5)), by = Math.max(my + 1, Math.min(my + mh - 11, y - 5));
      badges.push(m.k + ' ' + x + ',' + y + (inside ? '' : ' edge'));
      ctx.globalAlpha = done ? 0.45 : 1;
      box(bx, by, 10, 10, m.k === 'T' ? C.gold : C.rollL, '#000');
      G.text(ctx, m.k, bx + 1, by + 1, C.ink);
      if (!inside) {                                           // off the view: a short stub from the badge toward it
        var dx = x < mx ? -1 : x >= mx + mw ? 1 : 0, dy = y < my ? -1 : y >= my + mh ? 1 : 0, cx = bx + 5, cy = by + 5;
        ctx.fillStyle = m.k === 'T' ? C.gold : C.rollL;
        for (var t = 6; t <= 9; t++) ctx.fillRect(cx + dx * t - 1, cy + dy * t - 1, 2, 2);
      }
      ctx.globalAlpha = 1;
    });
  }

  /** The part of rect to show at zoom z in a pw x ph box: around the camera (or where it was dragged), held inside rect */
  function viewport(rc, pw, ph, z) {
    var vw = Math.min(rc.w, Math.floor(pw / z)), vh = Math.min(rc.h, Math.floor(ph / z));
    if (!drag && (panX || panY) && Date.now() - panAt > 4000) {   // drift back to Wario a while after a drag
      panX = Math.round(panX * 0.6); panY = Math.round(panY * 0.6); if (Math.abs(panX) + Math.abs(panY) < 3) panX = panY = 0;
    }
    var cx = st.camX + 80 + panX, cy = st.camY + 72 + panY;
    var x0 = Math.max(rc.x, Math.min(rc.x + rc.w - vw, Math.round(cx - vw / 2))), y0 = Math.max(rc.y, Math.min(rc.y + rc.h - vh, Math.round(cy - vh / 2)));
    if (panX || panY) { panX = x0 + vw / 2 - (st.camX + 80); panY = y0 + vh / 2 - (st.camY + 72); }   // no dragging past the edge
    if (!drag && viewX !== null && Math.abs(viewX - x0) < vw && Math.abs(viewY - y0) < vh) {       // glide, not jump
      x0 = Math.round(viewX + (x0 - viewX) * 0.5); y0 = Math.round(viewY + (y0 - viewY) * 0.5);
    }
    if (z < 1) { x0 &= ~1; y0 &= ~1; }
    viewX = x0; viewY = y0;
    return { x0: x0, y0: y0, vw: vw, vh: vh, z: z };
  }
  /** What this stage still holds: its treasure, picture piece and clear */
  function got() { var s = st.stage; return { t: !!(bit(st.treasures, s) || st.found), p: !!bit(st.pieces, s), c: !!bit(st.cleared, s) }; }
  /** The strip under the map: coins, then a tick box each (the words only where all three fit) */
  function strip(y, h) {
    var g = got(), cy = y + Math.round(h / 2), it = [['chest', 'TREASURE', g.t], ['pic', 'PICTURE', g.p], ['flag', 'CLEARED', g.c]];
    rect(2, y, W - 4, h, U.cream);
    var cw = 14 + tw('000') + 6, need = cw, words = true;
    it.forEach(function (i) { need += 16 + tw(i[1]) + 14 + 8; });
    if (need > W - 10) { words = false; need = cw + 3 * 40; }
    var gap = Math.min(words ? 9 : 24, Math.floor((W - 10 - need) / 3)), x = words ? 8 : Math.round((W - need - gap * 3) / 2);
    icon('coin', x, cy - 5, U.ink); text(st.coins, x + 14, cy - 3); x += cw + gap / 2;
    it.forEach(function (i) {
      rect(Math.round(x), y + 6, 1, h - 12, U.line); x = Math.round(x + 5 + gap / 2);
      icon(i[0] + (i[2] ? '' : '0'), x, cy - 5, i[2] ? U.ink : U.dim); x += 16;
      if (words) { text(i[1], x, cy - 3, i[2] ? U.ink : U.dim); x += tw(i[1]) + 3; }
      check(x, cy - 5, i[2]); x += 13 + gap / 2;
    });
  }
  /** MAP: the header (number, name, ?, size), the map, the strip */
  function drawMap() {
    var hh = big(22), nm = readNames(), no = stageNo(st.stage), name = nm && nm[st.stage] && st.stage < 50 ? nm[st.stage].story.toUpperCase() : '';
    var x = W - 7, bh = big(16), by = 2 + Math.round((hh - bh) / 2), zl = zoom === 0 ? 'ALL' : zoom === 2 ? 'X1/2' : 'X1', zw = big(46), qw = big(20), nw = 0;
    header(hh);
    x -= zw; btn(x, by, zw, bh, zl, 'on'); tap(x - 1, 0, zw + 8, hh + 3, cycleZoom, 'zoom');
    if (st.stage < 0x32) {                                  // ?: this stage's treasure door and secret exit, hidden until asked
      x -= qw + 3; btn(x, by, qw, bh, '?', secretsShown() ? 'gold' : 'on'); tap(x - 4, 0, qw + 6, hh + 3, toggleSecrets, 'secrets');
      nw = tw(no) + 14; rect(7, by + 1, nw, bh - 2, U.gold); textC(no, 7 + nw / 2, by + Math.round((bh - 7) / 2));
    } else name = no;
    // the whole name between the number and the buttons, or on its own lines under them where a word is too long for that
    var tx = 7 + nw + 8, room = Math.floor((x - tx - 5) / 8), L = wrap(name, Math.max(1, room));
    if (L.length > (hh < 32 ? 2 : 3) || L.some(function (l) { return l.length > room; })) {
      L = wrap(name, chars(W - 20)); rect(2, 2 + hh, W - 4, L.length * 9 + 3, U.head);
      L.forEach(function (l, i) { text(l, 9, 2 + hh + 1 + i * 9, U.onHead); });
      hh += L.length * 9 + 3;
    } else L.forEach(function (l, i) { text(l, tx, 2 + Math.round((hh - (L.length * 9 - 2)) / 2) + i * 9, U.onHead); });
    var sh = st.stage < 50 ? 26 : 0, top = 2 + hh, bot = bottom();
    drawMapCore(2, top, W - 4, bot - top - sh, secretsShown());
    if (sh) strip(bot - sh, sh);
  }
  function drawMapCore(px, py, pw, ph, shown) {
    box(px, py, pw, ph, '#000', C.rollD);
    px++; py++; pw -= 2; ph -= 2;
    if (!prepMap()) { textC('READING THE LEVEL...', px + pw / 2, py + Math.floor(ph / 2) - 4, C.paperD); return; }
    var mx, my, mw, mh, place, z;
    if (zoom === 0) {                                      // ALL: every place visited, fitted (half size at most)
      var sr = null;
      for (var k0 in pics) {
        var q = pics[k0].rect;
        if (!sr) sr = { x: q.x, y: q.y, x1: q.x + q.w, y1: q.y + q.h };
        else { sr.x = Math.min(sr.x, q.x); sr.y = Math.min(sr.y, q.y); sr.x1 = Math.max(sr.x1, q.x + q.w); sr.y1 = Math.max(sr.y1, q.y + q.h); }
      }
      var SS = shown && findSecrets(st.stage);
      if (SS) SS.marks.forEach(function (m) {                 // with ? on, the frame takes in the treasure door and exit too
        sr.x = Math.min(sr.x, m.c * 16 - 32); sr.x1 = Math.max(sr.x1, (m.c + m.w) * 16 + 32);
        sr.y = Math.min(sr.y, m.r * 16 - 48); sr.y1 = Math.max(sr.y1, m.r * 16 + 32);
      });
      sr.w = sr.x1 - sr.x; sr.h = sr.y1 - sr.y;
      z = Math.min(0.5, pw / sr.w, ph / sr.h);
      mw = Math.round(sr.w * z); mh = Math.round(sr.h * z); mx = px + ((pw - mw) >> 1); my = py + ((ph - mh) >> 1);
      ctx.imageSmoothingEnabled = z < 0.5;
      try { ctx.imageSmoothingQuality = 'high'; } catch (e) {}
      for (var k in pics) {
        var p = pics[k], r = p.rect;
        ctx.drawImage(p.cv, Math.round(mx + (r.x - sr.x) * z), Math.round(my + (r.y - sr.y) * z), Math.round(r.w * z), Math.round(r.h * z));
      }
      ctx.imageSmoothingEnabled = false;
      place = function (X, Y) { return [mx + (X - sr.x) * z, my + (Y - sr.y) * z]; };
      var cr = cur.rect, a0 = place(cr.x, cr.y);                 // the section Wario is in
      ctx.strokeStyle = C.gold; ctx.lineWidth = 1; ctx.strokeRect(Math.round(a0[0]) + 0.5, Math.round(a0[1]) + 0.5, Math.max(2, Math.round(cr.w * z) - 1), Math.max(2, Math.round(cr.h * z) - 1));
    } else {                                               // x1 / x1/2: the section around the camera
      z = zoom === 2 ? 0.5 : 1;
      var L = viewport(cur.rect, pw, ph, z);
      mw = Math.round(L.vw * z); mh = Math.round(L.vh * z); mx = px + ((pw - mw) >> 1); my = py + ((ph - mh) >> 1);
      ctx.imageSmoothingEnabled = z < 1;
      ctx.drawImage(cur.cv, L.x0 - cur.rect.x, L.y0 - cur.rect.y, L.vw, L.vh, mx, my, mw, mh);
      ctx.imageSmoothingEnabled = false;
      place = function (X, Y) { return [mx + (X - L.x0) * z, my + (Y - L.y0) * z]; };
    }
    ctx.save(); ctx.beginPath(); ctx.rect(mx, my, mw, mh); ctx.clip();
    var cam = place(st.camX, st.camY);                     // what the Game Boy's screen shows
    ctx.strokeStyle = 'rgba(248,248,240,0.75)'; ctx.lineWidth = 1;
    ctx.strokeRect(Math.round(cam[0]) + 0.5, Math.round(cam[1]) + 0.5, Math.max(3, Math.round(160 * z) - 1), Math.max(3, Math.round(144 * z) - 1));
    var wp = place(st.wx, st.wy - 14), rad = Math.max(2, Math.round(5 * Math.min(1, z * 2)));   // Wario: a steady gold ring (0.23)
    var wx = Math.round(wp[0]), wy = Math.round(wp[1]);
    ctx.strokeStyle = '#000'; ctx.lineWidth = 3; ctx.strokeRect(wx - rad + 0.5, wy - rad + 0.5, rad * 2, rad * 2);
    ctx.strokeStyle = C.gold; ctx.lineWidth = 1; ctx.strokeRect(wx - rad + 0.5, wy - rad + 0.5, rad * 2, rad * 2);
    ctx.restore();
    if (shown) drawSecrets(place, mx, my, mw, mh, z);
    tap(px, py, pw, ph, cycleZoom, 'map', zoom === 0 ? null : function (dx, dy) {
      panX -= dx / z; panY -= dy / z; panAt = Date.now(); viewX = null;
    });
  }

  // ------------------------------------------------------------------ TIME ATTACK: the run's splits and the best (stage $32)
  // The game's own clock ($D542-$D544, minutes / seconds / frames in BCD) starts at 0:00 as play begins after the card and
  // stops at the clear. A split is each new room ($D535 changes at every door). A run starts with the card, or when the
  // clock goes back (a state loaded); it ends at the clear ($C6F2 $5x), when its time and splits are kept if they beat the
  // best (w2.ta: best total, its splits, the best of each segment).
  var ta = load('ta', { best: 0, splits: [], seg: [] }), run = null;
  function timeAttack() {
    if (st.stage !== 0x32 || st.mode !== 3) return;
    if (st.screen === 0x0B || (run && st.clock < run.last && !run.done)) run = null;
    if (st.play && (!run || run.done) && st.clock < 120 && (!run || st.clock < run.last)) run = null;   // a fresh start
    if (st.play) {
      if (!run) run = { splits: [], room: st.room, last: st.clock, done: false, best: false };
      if (!run.done) {
        if (st.room !== run.room) { run.splits.push(st.clock); run.room = st.room; }
        run.last = st.clock;
      }
    }
    if (run && !run.done && st.screen >= 0x50) {            // the clear: the clock has stopped
      run.done = true; run.final = st.clock;
      for (var i = 0; i < run.splits.length; i++) {
        var seg = run.splits[i] - (i ? run.splits[i - 1] : 0);
        if (!ta.seg[i] || seg < ta.seg[i]) ta.seg[i] = seg;
      }
      if (!ta.best || run.final < ta.best) { ta.best = run.final; ta.splits = run.splits.slice(); run.best = true; }
      store('ta', ta);
    }
  }
  /** frames -> "1:02.35" (the clock counts 60 frames a second; hundredths shown) */
  function clockText(f) {
    var s = Math.floor(f / 60), cs = Math.floor((f % 60) * 100 / 60);
    return Math.floor(s / 60) + ':' + (s % 60 < 10 ? '0' : '') + (s % 60) + '.' + (cs < 10 ? '0' : '') + cs;
  }
  function deltaText(d) { var a = Math.abs(d), s = Math.floor(a / 60), cs = Math.floor((a % 60) * 100 / 60); return (d < 0 ? '-' : '+') + s + '.' + (cs < 10 ? '0' : '') + cs; }
  function drawTimeAttack() {
    var l = 11, r = W - 11, top = 24, bot = bottom(), cx = W / 2, y = top + 9, ph = 24;
    header(22); text('TIME ATTACK', l, 10, U.onHead);
    if (run && run.done) textR(run.best ? 'NEW BEST!' : 'FINISHED', r, 10, run.best ? U.gold : U.onHead);
    rect(2, top, W - 4, bot - top, U.cream);
    textC(clockText(run ? (run.done ? run.final : run.last) : st.clock), cx, y, run && run.best ? U.mar : U.ink, 3); y += 32;
    rect(l, y, r - l, 1, U.line); y += 7;
    var sp = run ? run.splits : [], rows = Math.max(1, Math.floor((bot - ph - 3 - y) / 11)), from = Math.max(0, sp.length - rows);
    if (!sp.length) textC('SPLITS AT EACH DOOR', cx, y, U.dim);
    for (var i = from; i < sp.length; i++) {
      text('ROOM ' + (i + 1), l, y, U.dim); textR(clockText(sp[i]), Math.min(cx + 40, r - 60), y);
      if (ta.splits[i]) { var d = sp[i] - ta.splits[i]; textR(deltaText(d), r, y, d <= 0 ? C.blue : C.red); }   // ahead blue, behind red
      y += 11;
    }
    var sob = ta.seg.length ? ta.seg.reduce(function (a, b) { return a + (b || 0); }, 0) : 0, by = bot - ph;
    rect(2, by, W - 4, ph, U.pink); rect(2, by, W - 4, 1, U.line);
    text('BEST', l, by + 9, U.dim); textR(ta.best ? clockText(ta.best) : '-', cx - 8, by + 9, U.mar);
    if (sob && ta.best) { text('SUM', cx + 8, by + 9, U.dim); textR(clockText(sob), r, by + 9); }
  }

  // ------------------------------------------------------------------ REPORT CARD (an ending's first clear)
  // The game's three completion counters (stages cleared, treasures, picture pieces: 50 each), the endings seen ($D521),
  // the coin bank and the date, with a signature drawn with a finger. SAVE keeps the card (the signature as a small PNG) in
  // the app's cards.json (0.23: the launcher's SETTINGS > SIGNED CARDS shows them; before, and still on Link, w2.cards). It opens by itself when the game records an ending for the first time
  // while the page watches. The game's five endings (WL2-RAM.md "Endings", tools/re/clearroutes.py): at a stage's clear
  // (27:4948) the game marks the stage cleared, then 27:4AF7's route table (27:4B1A by stage) sets $C723 to the ending and
  // bit $C723 - 1 of $D521, in the same frame: 5-5 bit 0, ?1-5 bit 1, ?3-5 bit 2, ?4-5 bit 3, ?5-5 bit 4. ?2-5 is not an
  // ending (its boss opens 3-1): 0.4-0.8 watched the stages' cleared bits and listed it. Time Attack's finish takes
  // ending 6, which sets no bit (its own clock and splits are on STAGE).
  var ENDING_STAGES = [0x18, 0x1D, 0x27, 0x2C, 0x31];          // by $D521 bit
  var card = null, cards = loadCards(), cardPick = -1, sig = null, cardImgs = {};
  /** The signed cards: the app's file; the first time, the ones kept in the page before 0.23 go into it */
  function loadCards() {
    var a = null;
    if (N && N.cards) { try { var t = N.cards(); if (t) a = JSON.parse(t); } catch (e) { a = null; } }
    if (!Array.isArray(a)) { a = load('cards', []); if (N && N.saveCards && a.length) N.saveCards(JSON.stringify(a)); }
    return a;
  }
  function watchEndings(prev) {
    if (!prev || !prev.trusted || !st.trusted) return;
    var fresh = st.endings & ~prev.endings & 0x1F;
    for (var i = 0; i < 5; i++) if ((fresh >> i) & 1) { openCard(ENDING_STAGES[i]); return; }
  }
  function openCard(ending) {
    var now = new Date(), pad2 = function (v) { return (v < 10 ? '0' : '') + v; };
    card = { date: now.getFullYear() + '-' + pad2(now.getMonth() + 1) + '-' + pad2(now.getDate()), clock: pad2(now.getHours()) + ':' + pad2(now.getMinutes()),
             stages: count(st.cleared, 50), treasures: count(st.treasures, 50), pieces: count(st.pieces, 50),
             endings: count([st.endings], 5), bank: st.bank, ending: ending, dev: !!(N && N.devUsed && N.devUsed()), saved: false };
    card.done = Math.floor((card.stages + card.treasures + card.pieces) * 2 / 3);
    sig = null; cardPick = -1;
  }
  // 0.21, SINGLE SCREEN (the user: "after signing in single screen mode, only the signature and time and date are shown,
  // leaving the majority of the game screen visible"): SAVE shrinks the panel to a small box at the screen's right edge
  // (N.panelCompact, MainActivity: 30% of the height, 4:3) with only the date, the time and the signature, so the credits
  // show. A tap on the box brings the whole card back; shutting the panel shuts the card (onPanelShut).
  var compact = false;
  function setCompact(on) {
    if (compact === on) return;
    compact = on;
    if (N && N.panelCompact) N.panelCompact(on);
  }
  function closeCard() { card = null; sig = null; cardPick = -1; setCompact(false); }
  window.onPanelShut = function () { if (compact) { compact = false; closeCard(); draw(); } };
  /** The signed card, small: the date and time over the signature, as large as the box allows. */
  function drawCompact() {
    var c = card;
    rect(0, 0, W, H, C.bg);
    box(4, 4, W - 8, H - 8, C.paper, C.rollD);
    rect(5, 5, W - 10, 2, C.roll);
    // the time as large as fits, the date under it (one line of both at 2x was too small to read on a 3:2 handheld,
    // where the box shows the page at 0.8 of its size)
    var ts = Math.max(1, Math.min(6, Math.floor((W - 24) / (c.clock.length * 8))));
    var ds = Math.max(1, Math.min(3, Math.floor((W - 24) / (c.date.length * 8))));
    G.textC(ctx, c.clock, W / 2, 14, C.ink, ts);
    G.textC(ctx, c.date, W / 2, 14 + 8 * ts + 6, C.roll, ds);
    var top = 14 + 8 * ts + 6 + 8 * ds + 6, bh = H - top - 14, bw = W - 24;
    var im = c.sigImg;
    if (im && im.complete && im.width) {
      var k = Math.max(1, Math.min(4, Math.floor(Math.min(bw / im.width, bh / im.height))));
      if (bw / im.width < 1 || bh / im.height < 1) k = Math.min(bw / im.width, bh / im.height);
      var iw = Math.round(im.width * k), ih = Math.round(im.height * k);
      ctx.imageSmoothingEnabled = false;
      var ix = Math.round((W - iw) / 2), iy = Math.round(top + (bh - ih) / 2);
      // twice over, a pixel apart: the 1 px pen line stays whole when a small box is shown smaller than the page
      for (var d = 0; d < 4; d++) ctx.drawImage(im, ix + (d & 1), iy + (d >> 1), iw, ih);
    }
    rect(16, H - 14, W - 32, 1, C.paperD);
    tap(0, 0, W, H, function () { setCompact(false); }, 'cardsmall');
  }
  function drawCard() {
    var c = cardPick >= 0 ? cards[cardPick] : card;
    if (!c) { closeCard(); return; }
    var l = 11, r = W - 11, cx = W / 2, y = 32, nm = readNames(), dt = c.date + ' ' + c.clock;
    var hd = cardPick >= 0 ? 'SIGNED ' + (cardPick + 1) + ' OF ' + cards.length : card.saved ? 'CARD SAVED' : 'REPORT CARD';
    page(); header(22);
    text(hd, l, 10, U.onHead); textR(tw(hd) + tw(dt) + 12 <= r - l ? dt : c.date, r, 10, U.onHead);
    rect(2, 24, W - 4, H - 26, U.cream);
    if (c.ending !== null && c.ending !== undefined) {
      wrap('THE END: ' + stageNo(c.ending) + (nm && nm[c.ending] ? ' ' + nm[c.ending].story.toUpperCase() : ''), chars(r - l)).forEach(function (t) { textC(t, cx, y, U.mar); y += 10; });
      y += 3;
    }
    var h2 = Math.min(100, Math.floor((r - l - 10) / 2)), h1 = Math.min(r - l - 10 - h2, 140);     // the right column is the shorter
    [['STAGES', c.stages + '/50'], ['ENDINGS', c.endings + '/5'], ['TREASURES', c.treasures + '/50'], ['BANK', c.bank], ['PICTURES', c.pieces + '/50'], ['DONE', c.done + '%']].forEach(function (q, i) {
      var x = i & 1 ? r - h2 : l, hw = i & 1 ? h2 : h1;
      text(q[0], x, y, U.dim); textR(q[1], x + hw, y, q[0] === 'DONE' ? U.mar : U.ink); if (i & 1) y += 11;
    });
    if (c.dev) { textC('PLAYTEST CODES USED', cx, y, C.red); y += 11; }
    y += 2;
    // the signature: drawn here with a finger, kept as a picture once saved
    var bb = big(18), bt = H - 7 - bb, bx = l, bw = r - l, by = y, bh = Math.max(24, bt - 6 - y);
    box(bx, by, bw, bh, U.card, U.line);
    rect(bx + 6, by + bh - 7, bw - 12, 1, U.pink);
    if (cardPick >= 0) {
      var im = cardImgs[c.sig]; if (!im && c.sig) { im = cardImgs[c.sig] = new Image(); im.onload = draw; im.src = c.sig; }
      if (im && im.complete && im.width) {                    // one signed on a larger page is made to fit
        var k = Math.min(1, (bw - 4) / im.width, (bh - 4) / im.height), iw = im.width * k, ih = im.height * k;
        ctx.drawImage(im, bx + Math.floor((bw - iw) / 2), by + Math.floor((bh - ih) / 2), iw, ih);
      }
    } else {
      if (!sig || (!card.saved && (sig.w !== bw || sig.h !== bh))) sig = { w: bw, h: bh, px: new Uint8Array(bw * bh) };
      ctx.fillStyle = U.ink;
      for (var q = 0; q < sig.px.length; q++) if (sig.px[q]) ctx.fillRect(bx + (q % sig.w), by + Math.floor(q / sig.w), 1, 1);
      if (!card.saved) {
        if (!sig.px.some(function (v) { return v; })) textC('SIGN HERE', cx, by + Math.floor(bh / 2) - 4, U.line);
        tap(bx, by, bw, bh, function () {}, 'sign', function (dx, dy, px, py) { sigLine(px - dx, py - dy, px, py, bx, by); });
      }
    }
    // the buttons. The signed cards are in the launcher's SETTINGS (0.23); Link has no launcher, so NEXT / SIGNED stay there
    var B = [];
    if (cardPick < 0 && !card.saved) B.push(['CLEAR', function () { if (sig) sig.px.fill(0); }, 'on'], ['SAVE', saveCard, 'off']);
    if (RA && cards.length) B.push([cardPick >= 0 ? 'NEXT' : 'SIGNED', function () { cardPick = cardPick < 0 ? cards.length - 1 : (cardPick + cards.length - 1) % cards.length; }, 'on']);
    B.push(['CLOSE', closeCard, 'on']);
    var w1 = Math.floor((bw - 4 * (B.length - 1)) / B.length);
    B.forEach(function (q, i) {
      var x = l + i * (w1 + 4); btn(x, bt, w1, bb, q[0], q[2]); tap(x, bt, w1, bb + 5, q[1], 'card' + q[0].toLowerCase());
    });
  }
  function sigLine(x0, y0, x1, y1, bx, by) {              // a 1 px pen, Bresenham, in page pixels
    if (!sig) return;
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    var dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1, err = dx + dy;
    for (var n = 0; n < 2000; n++) {
      var px = x0 - bx, py = y0 - by;
      if (px >= 1 && py >= 1 && px < sig.w - 1 && py < sig.h - 1) sig.px[py * sig.w + px] = 1;
      if (x0 === x1 && y0 === y1) break;
      var e2 = 2 * err;
      if (e2 >= dy) { err += dy; x0 += sx; }
      if (e2 <= dx) { err += dx; y0 += sy; }
    }
  }
  function saveCard() {
    if (!card || !sig || !sig.px.some(function (v) { return v; })) return;
    var minX = sig.w, maxX = 0, minY = sig.h, maxY = 0;                   // the signature cropped to its ink
    for (var k = 0; k < sig.px.length; k++) if (sig.px[k]) { var x = k % sig.w, y = Math.floor(k / sig.w);
      if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y; }
    var oc = document.createElement('canvas'); oc.width = maxX - minX + 1; oc.height = maxY - minY + 1;
    var ox = oc.getContext('2d'); ox.fillStyle = U.ink;
    for (var q = 0; q < sig.px.length; q++) if (sig.px[q]) ox.fillRect(q % sig.w - minX, Math.floor(q / sig.w) - minY, 1, 1);
    var keep = {}; for (var kk in card) if (kk !== 'saved') keep[kk] = card[kk];
    keep.sig = oc.toDataURL('image/png');
    var nm = readNames(); if (nm && nm[keep.ending]) keep.story = nm[keep.ending].story;      // the launcher has no names
    cards = loadCards(); cards.push(keep); cards = cards.slice(-20); store('cards', cards);
    if (N && N.saveCards) N.saveCards(JSON.stringify(cards));
    card.saved = true;
    card.sigImg = new Image(); card.sigImg.onload = draw; card.sigImg.src = keep.sig;
    if (N && N.panelCompact && N.panelOn && N.panelOn()) setCompact(true);     // SINGLE SCREEN: out of the game's way
  }

  // ------------------------------------------------------------------ STAGE: the story, what the stage holds, the whole game
  // ROUTES (with ALT ROUTE NOTES on): a chart of where each chapter leads. Chapters as boxes (first stage, label), the
  // ways between them as lines from the stage that takes them (27:4B1A's table; WL2-RAM.md "Endings and secret routes").
  // Columns 0-5 (chapters 1-5, then the endings), rows 0-4 (1 the main line). Gold: this stage's chapter and its way.
  var stageView = 'main';
  var CHAP = [
    { s: 0, c: 0, r: 2 }, { s: 5, c: 1, r: 2 }, { s: 10, c: 2, r: 2 }, { s: 15, c: 3, r: 2 }, { s: 20, c: 4, r: 2 },
    { s: 25, c: 1, r: 0 }, { s: 30, c: 1, r: 1 }, { s: 35, c: 2, r: 3 }, { s: 45, c: 4, r: 1 }, { s: 40, c: 4, r: 3 }
  ];
  function chapOf(s) { return s < 25 ? Math.floor(s / 5) : 5 + [0, 1, 2, 4, 3][Math.floor((s - 25) / 5)]; }   // CHAP index
  function drawRoutes(x0, y0, w, h) {
    header(22); text('WHERE EACH CHAPTER LEADS', 11, 10, U.onHead); rect(x0, 24, w, h - 22, U.cream);
    var pitch = Math.min(54, Math.floor((w - 20) / 6)), nw = 20, ew = 28, nh = 13, gx = x0 + 10 + nw / 2 + Math.floor((w - 20 - pitch * 5 - nw) / 2);
    var bh = big(16), rp = Math.min(31, Math.floor((h - 60 - bh) / 4)), gy = y0 + 38;
    function cx(c) { return gx + c * pitch; }
    function cy(r) { return gy + r * rp; }
    var here = chapOf(st.stage), note = NOTES[st.stage];
    function hl(s) { return note && st.stage === s; }       // the way out of this stage
    function hline(xa, xb, y, on) { rect(Math.min(xa, xb), y, Math.abs(xb - xa) + 1, on ? 2 : 1, on ? C.gold : C.inkL); }
    function vline(x, ya, yb, on) { rect(x, Math.min(ya, yb), on ? 2 : 1, Math.abs(yb - ya) + 1, on ? C.gold : C.inkL); }
    function head(x, y, dir, on) {                          // an arrowhead at (x, y) pointing right, up or down
      ctx.fillStyle = on ? C.gold : C.inkL;
      for (var i = 0; i < 3; i++) {
        if (dir === 'r') ctx.fillRect(x - i, y - i, 1, 2 * i + 1 + (on ? 1 : 0));
        else if (dir === 'u') ctx.fillRect(x - i, y + i, 2 * i + 1 + (on ? 1 : 0), 1);
        else ctx.fillRect(x - i, y - i, 2 * i + 1 + (on ? 1 : 0), 1);
      }
    }
    function label(s, x, y) { text(s, x, y, C.roll); }
    function word(s, x, y) { if (pitch >= 46) label(s, x, y); }   // BOSS / EXIT: only where the columns have room
    // a branch: from chapter column c up or down (at cx(c) + 16) to row r, then right into the box in column c + 1
    function branch(c, r, lab, on) {
      var x = cx(c) + nw / 2 + 2, y = cy(r), x1 = cx(c + 1) - nw / 2 - 1;
      vline(x, cy(2), y, on); hline(x, x1, y, on); head(x1, y, 'r', on);
      label(lab, x + 3, y - 15);
    }
    // the main line, 1 to 5 to the first ending
    for (var c = 0; c < 4; c++) { hline(cx(c) + nw / 2, cx(c + 1) - nw / 2 - 1, cy(2), false); head(cx(c + 1) - nw / 2 - 1, cy(2), 'r', false); }
    hline(cx(4) + nw / 2, cx(5) - ew / 2 - 1, cy(2), false); head(cx(5) - ew / 2 - 1, cy(2), 'r', false);
    branch(0, 0, '1-1', hl(0)); branch(0, 1, '1-5', hl(4));
    branch(1, 3, '2-4', hl(8));
    branch(3, 1, '4-4', hl(18)); branch(3, 3, '4-5', hl(19));
    // ?1 -> an ending; ?2's boss -> chapter 3; ?3's boss -> chapter 4, its exit -> ?3-5 and an ending; ?4, ?5 -> endings
    hline(cx(1) + nw / 2, cx(2) - ew / 2 - 1, cy(0), false); head(cx(2) - ew / 2 - 1, cy(0), 'r', false);
    var on2 = hl(34);
    hline(cx(1) + nw / 2, cx(2), cy(1), on2); vline(cx(2), cy(1), cy(2) - nh / 2 - 1, on2); head(cx(2), cy(2) - nh / 2 - 1, 'd', on2);
    word('BOSS', cx(1) + nw / 2 + 3, cy(1) - 15);
    var on3 = hl(38);
    hline(cx(2) + nw / 2, cx(3), cy(3), on3); vline(cx(3), cy(3), cy(2) + nh / 2 + 1, on3); head(cx(3), cy(2) + nh / 2 + 1, 'u', on3);
    word('BOSS', cx(2) + nw / 2 + 3, cy(3) - 15);
    vline(cx(2), cy(3) + nh / 2, cy(4), false); hline(cx(2), cx(3) - ew / 2 - 1, cy(4), false); head(cx(3) - ew / 2 - 1, cy(4), 'r', false);
    word('EXIT', cx(2) + 4, cy(4) - 15);
    [1, 3].forEach(function (r) { hline(cx(4) + nw / 2, cx(5) - ew / 2 - 1, cy(r), false); head(cx(5) - ew / 2 - 1, cy(r), 'r', false); });
    // the boxes
    function node(c, r, lab, open, cur, bw) {
      bw = bw || nw;
      var x = cx(c) - bw / 2, y = cy(r) - Math.floor(nh / 2);
      box(x, y, bw, nh, cur ? C.gold : open ? U.card : U.pink, cur ? C.ink : open ? C.rollD : C.inkL);
      textC(lab, cx(c), y + 3, open || cur ? C.ink : C.inkL);
    }
    CHAP.forEach(function (k, i) {
      node(k.c, k.r, i < 5 ? String(i + 1) : stageNo(k.s).replace(/-.*/, ''), bit(st.unlocked, k.s), i === here);
    });
    [[5, 2], [2, 0], [5, 1], [3, 4], [5, 3]].forEach(function (p) { node(p[0], p[1], 'END', true, false, ew); });
    var by = y0 + h - bh - 5;
    if (note) { var GL = wrap('GOLD: THE WAY OUT OF ' + stageNo(st.stage) + '.', chars(w - 90)); GL.forEach(function (l, i) { text(l, x0 + 80, by + Math.round((bh - GL.length * 9) / 2) + 1 + i * 9, U.dim); }); }
    btn(x0 + 8, by, 64, bh, 'BACK', 'off');
    tap(x0 + 8, by, 64, bh, function () { stageView = 'main'; }, 'routesback');
  }
  function drawStage() {
    if (stageView === 'routes' && routeNotesOn()) { drawRoutes(2, 2, W - 4, bottom() - 2); return; }
    var nm = readNames(), s = st.stage, card = nm && nm[s], g = got(), l = 11, r = W - 11, top = 24, bot = bottom(), room = bot - top;
    var hd = (card && card.final ? 'FINAL CHAPTER' : 'CHAPTER ' + stageNo(s).replace(/-.*/, '')) + '  /  STORY ' + (s % 5 + 1), ch = card ? card.chapter.toUpperCase() : '';
    header(22);
    if (tw(hd) + tw(ch) + 14 > r - l) hd = card && card.final ? 'FINAL-' + (s % 5 + 1) : 'CH.' + stageNo(s);
    text(hd, l, 10, U.onHead);
    var CL = wrap(ch, chars(r - l - tw(hd) - 10)).slice(0, 2);        // the chapter's whole name, on two lines if it has to be
    CL.forEach(function (t, i) { textR(t, r, CL.length > 1 ? 5 + i * 9 : 10, U.onHead); });
    rect(2, top, W - 4, room, U.cream);
    var notes = routeNotesOn(), note = notes && NOTES[s], nl = [], B = [];
    if (note) note.text.forEach(function (t) { nl = nl.concat(wrap(t, chars(r - l - 8))); });
    if (notes) B.push(['ROUTES', function () { stageView = 'routes'; }, 'routes']);        // the chapters chart
    if (RA && cards.length) B.push(['SIGNED CARDS', function () { cardPick = cards.length - 1; }, 'signed']);   // Link has no launcher
    // the parts' heights, made smaller in turn until all of it fits
    var z = 1.5, p = 18, q = 14, bh = B.length ? big(18) : 0, title = 19, L;
    function total() {
      L = wrap(card ? card.story.toUpperCase() : '', chars(r - l, z));
      return L.length * (7 * z + 4) + 14 + 3 * p + 12 + title + (nl.length ? nl.length * 9 + 8 : 3 * q) + (bh ? bh + 5 : 0) + 4;
    }
    if (total() && L.length > 2) z = 1;
    while (total() > room && p > 13) p--;
    while (total() > room && q > 10) q--;
    if (total() > room) z = 1;
    while (total() > room && bh > 16) bh--;
    if (total() > room && nl.length) title = 0;
    while (total() > room && p > 11) p--;
    if (total() > room && nl.length) { nl = []; title = 19; q = 10; }
    while (total() + 6 <= room && p < 26) { p++; if (!nl.length && q < 20 && total() + 3 <= room) q++; }
    over = Math.max(0, total() - room);
    var y = top + 9, th = L.length * (7 * z + 4) + 14;
    L.forEach(function (t) { text(t, l, y, U.ink, z); y += 7 * z + 4; });
    y = top + th; rect(l, y - 1, r - l, 1, U.line); y += 3;
    var mid = Math.round(W * 0.51), cy = y;
    [['chest', 'TREASURE', g.t], ['pic', l + 22 + tw('PICTURE PIECE') + 4 > mid - 23 ? 'PICTURE' : 'PICTURE PIECE', g.p], ['flag', 'CLEARED', g.c]].forEach(function (i) {
      var c = i[2] ? U.ink : U.dim, m = cy + Math.round(p / 2);
      icon(i[0] + (i[2] ? '' : '0'), l + 1, m - 5, c); text(i[1], l + 22, m - 3, c); check(mid - 23, m - 5, i[2]); cy += p;
    });
    rect(mid, y + 2, 1, 3 * p - 4, U.line);
    var a = y + Math.round(p * 0.85), b = y + Math.round(p * 2.15);
    icon('coin', mid + 14, a - 5, U.ink); text('COINS', mid + 30, a - 3, U.dim); textR(st.coins, r, a - 3);
    text('BANK', mid + 14, b - 3, U.dim); textR(st.bank, r, b - 3);
    y += 3 * p + 1;
    // the whole game's progress, or how this stage leads to another chapter (ALT ROUTE NOTES)
    rect(2, y, W - 4, bot - y, U.pink); rect(2, y, W - 4, 1, U.line); y += 8;
    var nc = count(st.cleared, 50), nt = count(st.treasures, 50), np = count(st.pieces, 50);
    if (title) { text('OVERALL PROGRESS', l, y + 2, U.mar); textR(Math.floor((nc + nt + np) * 2 / 3) + '%', r, y, U.mar, 1.5); y += title; }
    if (nl.length) {
      box(l, y - 1, r - l, nl.length * 9 + 4, U.card, U.line);
      nl.forEach(function (t, i) { text(t, l + 4, y + 2 + i * 9, bit(st.unlocked, note.route) ? U.mar : U.ink); });   // maroon once that chapter is open
    } else [['STAGES', nc], ['TREASURES', nt], ['PICTURES', np]].forEach(function (i) {
      var bx = l + tw('TREASURES') + 9, bw = r - tw('50/50') - 10 - bx;
      text(i[0], l, y); rect(bx, y + 1, bw, 6, U.line); rect(bx, y + 1, Math.round(bw * i[1] / 50), 6, i[1] >= 50 ? U.gold : U.head); textR(i[1] + '/50', r, y); y += q;
    });
    B.forEach(function (o, i) {
      var w = tw(o[0]) + 20, x = i ? r - w : l; btn(x, bot - bh - 5, w, bh, o[0], 'off'); tap(x, bot - bh - 5, w, bh + 4, o[1], o[2]);
    });
  }

  // ------------------------------------------------------------------ OPTIONS: SAVE STATES (Dual Playbook 12-save-states.md)
  var arm = null, stMsg = '', stMsgAt = 0, thumbs = {}, slotList = [];
  var MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
  function when(t) {
    var d = new Date(t), now = new Date(), day0 = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
    var day = t >= day0 ? 'TODAY' : t >= day0 - 864e5 ? 'YESTERDAY' : MON[d.getMonth()] + ' ' + d.getDate();
    return [day, d.getHours() + ':' + (d.getMinutes() < 10 ? '0' : '') + d.getMinutes()];
  }
  function slots() { try { slotList = JSON.parse(N.slots()); } catch (e) { slotList = []; } }
  function slotTime(n) { var s = slotList.filter(function (q) { return q.n === n; })[0]; return s && s.time ? s.time : 0; }
  function stTap(n, what) {
    if (what === 'load' && !slotTime(n)) { arm = null; return; }
    if ((what === 'load' || slotTime(n)) && !(arm && arm.n === n && arm.what === what)) { arm = { n: n, what: what, t: Date.now() }; stMsg = ''; return; }
    arm = null;
    if (what === 'save') { var ok = N.saveSlot(n); delete thumbs[n]; slots(); stMsg = ok ? 'SAVED TO SLOT ' + n : 'SAVE FAILED'; stMsgAt = Date.now(); }
    else {
      var ok2 = N.loadSlot(n);
      stMsg = ok2 ? '' : 'LOAD FAILED'; stMsgAt = Date.now();
      if (ok2) { if (N.panelOn && N.panelOn()) N.panel(false); else if (N.overlay && N.overlay()) N.close(); }
    }
  }
  function pic(n, x, y, w, h) {
    if (!slotTime(n)) { box(x, y, w, h, C.paperD, C.inkL); textC('EMPTY', x + w / 2, y + Math.floor(h / 2) - 4, C.inkL); return; }
    var im = thumbs[n];
    if (im === undefined) {
      thumbs[n] = null;
      var url = N.thumb ? N.thumb(n) : '';
      if (!url) thumbs[n] = false;
      else (function (k) { var img = new Image(); img.onload = function () { thumbs[k] = img; draw(); };
                           img.onerror = function () { thumbs[k] = false; draw(); }; img.src = url; })(n);
      im = thumbs[n];
    }
    rect(x, y, w, h, '#000');
    if (im) {
      var s = Math.min(w / im.width, h / im.height), dw = Math.max(1, Math.round(im.width * s)), dh = Math.max(1, Math.round(im.height * s));
      ctx.drawImage(im, x + Math.round((w - dw) / 2), y + Math.round((h - dh) / 2), dw, dh);
    } else if (im === false) {
      var L = makeLogo();
      if (L) { var sc = Math.min(w / L.w, h / L.h); ctx.drawImage(L.img, L.x0, L.y0, L.w, L.h, x + (w - L.w * sc) / 2, y + (h - L.h * sc) / 2, L.w * sc, L.h * sc); }
    }
  }
  /** A slot's picture filling its frame (cut top and bottom) */
  function shot(n, x, y, w, h) {
    pic(n, x, y, w, h);
    var im = thumbs[n]; if (!im) return;
    var s = w / im.width, sh = Math.min(im.height, h / s); rect(x, y, w, h, '#000');
    ctx.drawImage(im, 0, (im.height - sh) / 2, im.width, sh, x, y + (h - sh * s) / 2, w, sh * s);
  }
  function button(n, what, x, y, w, h, label) {
    var armed = !!(arm && arm.n === n && arm.what === what);
    btn(x, y, w, h, armed ? 'SURE?' : label || what.toUpperCase(), armed ? 'armed' : what === 'load' ? 'off' : 'on');
    tap(x, y, w, h, function () { stTap(n, what); }, what + n);
  }
  function drawOptions() {
    if (!DUAL && !RA) { textC('START A GAME IN WARIO LAND 2 DUAL', W / 2, H / 2, C.paper); return; }
    if (tick % 30 === 0 || !slotList.length) slots();
    var top = 24, bot = bottom(), g = 4, l = 8, fw = W - 16, ph = Math.min(big(19), 29), sb = RA ? Math.min(big(16), 24) + 4 : 0;
    var cw = Math.floor((fw - g) / 2), ch = Math.min(120, Math.floor((bot - top - ph - 17 - g - sb) / 2));
    header(22); text('SAVE STATES', 11, 10, U.onHead); textR('V' + (N.version ? N.version() : ''), W - 11, 10, U.onHead);
    rect(2, top, W - 4, bot - top, U.cream);
    // the buttons grow with LINK BUTTONS while a picture still fits over them; at the largest the picture gives way
    var bh = Math.min(big(18), Math.max(18, ch - 37)), small = ch - bh - 23 < 14;
    if (small) bh = Math.min(big(18), ch - 23);
    for (var n = 1; n <= 4; n++) {
      var x = l + ((n - 1) % 2) * (cw + g), y = top + 5 + ((n - 1) >> 1) * (ch + g), t = slotTime(n), d = t ? when(t) : null, by = y + ch - bh - 4;
      box(x, y, cw, ch, t ? U.card : U.pink, t ? U.edge : U.line); text('SLOT ' + n, x + 6, y + 6, U.mar);
      if (!t) {
        if (small) textR('EMPTY', x + cw - 6, y + 6, U.dim); else textC('EMPTY', x + cw / 2, y + 13 + Math.round((by - y - 13) / 2) - 5, U.dim);
        button(n, 'save', x + 5, by, cw - 10, bh, 'SAVE HERE'); continue;
      }
      var pw = Math.round(cw * 0.47), ih = by - y - 19, cx = x + 5 + pw + (cw - pw - 5) / 2, side = cw - pw - 8, z = tw(d[1], 1.5) <= side ? 1.5 : 1;
      var short = MON[new Date(t).getMonth()] + ' ' + new Date(t).getDate(), up = cw - tw('SLOT 1') - 18;
      if (small) textR(d[0] === 'TODAY' ? d[1] : short, x + cw - 6, y + 6, U.ink);
      else {
        shot(n, x + 5, y + 16, pw, ih);
        if (ih < 24) {                                        // the date beside the slot's name, the time beside the picture
          textR(tw(d[0]) > up ? short : d[0], x + cw - 6, y + 6, U.dim); textC(d[1], cx, y + 16 + Math.round((ih - 7 * z) / 2), U.ink, z);
        } else { var m = y + 16 + Math.round((ih - 22) / 2); textC(tw(d[0]) > side ? short : d[0], cx, m, U.dim); textC(d[1], cx, m + 11, U.ink, z); }
      }
      var hw = Math.floor((cw - 14) / 2);
      button(n, 'save', x + 5, by, hw, bh); button(n, 'load', x + 9 + hw, by, cw - 14 - hw, bh);
    }
    var fy = bot - ph - 5, hw2 = (fw - g) / 2;
    if (RA) {                                                  // ALT ROUTE NOTES and LINK BUTTONS (the Dual's SETTINGS)
      var sy = fy - sb, on = N.routeNotes(), b0 = N.buttons();
      btn(l, sy, hw2, sb - 4, on ? 'NOTES ON' : 'NOTES OFF', on ? 'gold' : 'on');
      tap(l, sy, hw2, sb - 2, function () { N.setRouteNotes(!N.routeNotes()); notesAt = 0; }, 'notes');
      btn(l + hw2 + g, sy, hw2, sb - 4, 'BUTTONS ' + (b0 >= 200 ? 200 : b0 >= 150 ? 150 : 100) + '%', 'on');
      tap(l + hw2 + g, sy, hw2, sb - 2, function () { var b = N.buttons(); N.setButtons(b >= 200 ? 100 : b + 50); }, 'buttons');
    }
    // the bottom row: what the second tap will do, or what the last one did; else PAUSE GAME and the way back
    var panel = N.panelOn && N.panelOn(), back = panel || (N.overlay && N.overlay()), msg = '';
    if (arm) msg = arm.what === 'save' ? 'TAP AGAIN TO SAVE OVER SLOT ' + arm.n + '.' : 'TAP AGAIN TO LOAD SLOT ' + arm.n + '. PLAY SINCE THEN IS LOST.';
    else if (stMsg && Date.now() - stMsgAt < 3000) msg = stMsg;
    if (msg) {
      var ML = wrap(msg, chars(fw)).slice(0, 2);
      ML.forEach(function (t, i) { textC(t, W / 2, fy + Math.round((ph - ML.length * 9) / 2) + i * 9 + 1, U.mar); });
      return;
    }
    btn(l, fy, back ? hw2 : fw, ph, RA ? 'RETROARCH MENU' : 'PAUSE GAME', 'off'); tap(l, fy, back ? hw2 : fw, ph + 3, function () { if (N.menu) N.menu(); }, 'pause');
    if (back) { btn(l + hw2 + g, fy, hw2, ph, 'BACK TO GAME', 'on'); tap(l + hw2 + g, fy, hw2, ph + 3, function () { if (panel) N.panel(false); else N.close(); }, 'back'); }
  }

  // ------------------------------------------------------------------ frame
  function draw() {
    hit = [];
    if (RA && N.beat) N.beat(tab);
    if (RA && N.mapOn) N.mapOn(tab === 'map' && !!st && st.inStage);
    drawPage();
    hangBar();
    // the small signed card (0.21) stays plain: there is no room for a pattern, and its time has to be read
    if (LOOK) { if (compact && card) LOOK.hide(); else LOOK.show(cv, W, H); }
  }
  function page() { rect(0, 0, W, H, U.edge); }
  function drawPage() {
    if (st && (card || cardPick >= 0)) {                    // the report card has the page (an ending's scenes run outside a stage)
      if (compact && card && cardPick < 0) drawCompact(); else drawCard();
      return;
    }
    if (!st && RA) { var rs = N.raStatus(); if (rs.problem) { raIdle(rs); return; } }
    if (!st || !st.inStage) { quiet(); return; }
    page(); tabBar();
    if (tab === 'map') drawMap();
    else if (tab === 'stage') { if (st.stage === 0x32) drawTimeAttack(); else drawStage(); }
    else drawOptions();
  }
  /** The game's font, once the first start has read it (the page can load before the capture is done: 0.1 kept a
   *  system font until the app restarted) */
  function loadFont() { if (N && N.font) { var f = G.b64(N.font()); if (f.length >= 0x800) G.setFont(f); } }
  window.onSession = window.onRom = window.onAssets = function () {
    logo = null; names = null; level = null; tables = null; video = null; builtFrom = null; blocks = null; cur = null; pics = {}; picsStage = -1;
    secrets = {}; romBanks = {}; lastStage = -1;
    loadFont();
    draw();
  };
  window.onDev = function () { lastStage = -1; };
  window._openCard = function (s) { if (st) { openCard(s === undefined ? null : s); draw(); } };   // tests
  // tests: what the page shows
  window._linkState = function () {
    return { tab: tab, play: !!(st && st.play), inStage: !!(st && st.inStage), stage: st && st.stage, names: !!names, level: !!level,
             map: !!cur, zoom: zoom, places: Object.keys(pics).length, view: [viewX, viewY], W: W, H: H,
             timeAttack: run ? { splits: run.splits.length, done: run.done, last: run.last } : null, card: !!card, cards: cards.length, compact: compact, over: over,
             secrets: st ? (function () { var s = findSecrets(st.stage); return s ? s.marks.map(function (m) { return m.k + ' ' + m.c + ',' + m.r + (m.w > 1 ? 'x' + m.w : ''); }).concat(s.route !== null ? ['route ' + s.route] : []) : null; })() : null,
             badges: badges, buttons: hit.map(function (b) { return [b.id, Math.round(b.x), Math.round(b.y), Math.round(b.w), Math.round(b.h)]; }) };
  };

  window._linkCard = function () { return card; };             // tests (tests/endingglitch.js)
  window._closeCard = function () { closeCard(); };
  window._stageView = function (v) { stageView = v; draw(); };  // tests: STAGE's ROUTES chart
  window._tab = function (t) { setTab(t); draw(); };           // tests/linklayouttest.py
  window._redraw = draw;
  window._linkCur = function () {                             // tests (tests/roomsweep.py): the MAP's picture of this section
    return cur ? { rect: cur.rect, key: cur.key, png: cur.cv.toDataURL() } : null;
  };

  loadFont();
  resize();
  setInterval(function () {
    tick++;
    if (tick % 3 === 0) poll();
    if (tick % 30 === 0 && !G.hasFont()) loadFont();     // and once a second until it's there
    if (arm && Date.now() - arm.t >= 3000) arm = null;
    draw();
  }, 33);
})();
