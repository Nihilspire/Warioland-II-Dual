/* ra.js - Wario Land 2 Link (RetroArch): builds the window.Native that the Link page uses in Wario Land 2 Dual, on top of
 * window.RA (linkapp MainActivity.Bridge: RetroArch network commands, the player's ROM). The build puts it before every
 * other script of the page. In the Dual there is no window.RA and it does nothing.
 *
 * What READ_CORE_MEMORY reaches with the Gambatte core (checked on RetroArch 1.22.2, Dec 4 2026; tests/mock_ra.py):
 *   8000-9FFF VRAM bank 0 | A000-BFFF save RAM bank 0 | C000-CFFF WRAM 0 | D000-DFFF WRAM 1 (always bank 1)
 *   FE00-FE1F OAM (first 8 sprites) | FF00-FF7F I/O | FF80-FFFE HRAM | 10000-11FFF WRAM 2-3 | 14000-15FFF WRAM 6-7
 * Out of reach, and what stands in (WL2-RAM.md "Wario Land 2 Link (RetroArch)"):
 *   level map (save RAM banks 1-3)   unpacked from the ROM as the game does (00:2249) from the stage's record
 *                                    (0A:4195 + 2 * stage), then kept up to date from the BG map around Wario (coins
 *                                    taken, blocks broken: the BG map holds world tile (x, y) at (y & 31) * 32 + (x & 31))
 *   block attributes (bank 4 $D400)  the ROM table the game copied them from: bank $3C at the pointer in $C760/$C761
 *   palette RAM                      the game's own copies: BG at $C780, OBJ at $C7C0 (equal to palette RAM in every
 *                                    corpus dump in play)
 *   VRAM bank 1                      not needed: no block of any stage uses bank-1 tiles (tools/re/link_tables.py)
 *   the font                         taken from VRAM bank 0 when a stage card that reads CHAPTER is on (as the Dual's
 *                                    first start does on the Chapter 1 card), kept in this app's storage
 *   the title screen (quiet logo)    not available: the quiet screen shows the name in the font instead
 */
(function () {
  'use strict';
  var R = window.RA;
  if (!R) return;
  var CRC = 0x047BDF80;
  var LS = 'w2l.';
  function lsGet(k, d) { try { var v = localStorage.getItem(LS + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }
  function lsSet(k, v) { try { localStorage.setItem(LS + k, JSON.stringify(v)); } catch (e) {} }

  // ------------------------------------------------------------------ RetroArch addresses
  var REGIONS = [[0x8000, 0xA000], [0xA000, 0xC000], [0xC000, 0xD000], [0xD000, 0xE000], [0xFE00, 0xFE20],
                 [0xFF00, 0xFF80], [0xFF80, 0xFFFF], [0x10000, 0x12000], [0x14000, 0x16000]];
  // HRAM is read as FF80-FFFE: mGBA's HRAM descriptor is 127 bytes, and RetroArch stops a read at a descriptor's end
  function region(a) { for (var i = 0; i < REGIONS.length; i++) if (a >= REGIONS[i][0] && a < REGIONS[i][1]) return REGIONS[i]; return null; }
  /** WRAM bank n, offset 0-FFF -> RetroArch address; -1 for banks 4 and 5 (Gambatte's map leaves them out). */
  function wram(bank, off) {
    bank &= 7; off &= 0xFFF;
    if (bank === 0) return 0xC000 + off;
    if (bank === 1) return 0xD000 + off;
    return bank <= 3 ? 0x10000 + (bank - 2) * 0x1000 + off : bank >= 6 ? 0x14000 + (bank - 6) * 0x1000 + off : -1;
  }
  /** A CPU address as the page means it. $D000-$DFFF is bank 1: the game's progress and Wario live there (the Dual reads
   *  them through the CPU, where the game keeps bank 1 in play). */
  function cpu(a) {
    a &= 0xFFFF;
    if (a >= 0xE000 && a < 0xFE00) a -= 0x2000;          // echo RAM
    if (a >= 0x8000 && a < 0xE000) return a;
    if ((a >= 0xFE00 && a < 0xFE20) || (a >= 0xFF00 && a < 0xFFFF)) return a;
    return -1;
  }
  /** The block (256-byte page clipped to its region) an address is read in: [start, length]. */
  function blockOf(a) {
    var r = region(a); if (!r) return null;
    var p = a & ~0xFF, s = Math.max(r[0], p), e = Math.min(r[1], p + 0x100);
    return [s, e - s];
  }
  function hexToBytes(h) { var n = h.length >> 1, o = new Uint8Array(n); for (var i = 0; i < n; i++) o[i] = parseInt(h.substr(i * 2, 2), 16); return o; }
  /** Reads RetroArch addresses (any order); null when any of them isn't cached yet or can't be read. */
  function readAddrs(list) {
    var want = {}, order = [];
    for (var i = 0; i < list.length; i++) {
      if (list[i] < 0) return null;
      var b = blockOf(list[i]); if (!b) return null;
      if (!(b[0] in want)) { want[b[0]] = b[1]; order.push(b[0]); }
    }
    var got = R.read(order.map(function (s) { return s.toString(16) + ':' + want[s]; }).join(',')).split(','), data = {};
    for (i = 0; i < order.length; i++) { if (!got[i] || got[i].length < want[order[i]] * 2) return null; data[order[i]] = hexToBytes(got[i]); }
    var out = new Uint8Array(list.length);
    for (i = 0; i < list.length; i++) { var bs = blockOf(list[i])[0]; out[i] = data[bs][list[i] - bs]; }
    return out;
  }
  function range(a, n) { var l = new Array(n); for (var i = 0; i < n; i++) l[i] = a + i; return l; }
  function readRange(a, n) { return readAddrs(range(a, n)); }
  var HX = '0123456789abcdef';
  function toHex(b) { var s = ''; for (var i = 0; i < b.length; i++) s += HX[b[i] >> 4] + HX[b[i] & 15]; return s; }
  function b64enc(u) { var s = ''; for (var i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); }
  function b64dec(s) { var b = atob(s || ''), a = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a; }

  // ------------------------------------------------------------------ the player's ROM
  var romOk = null, banks = {};
  function romBank(b) {
    if (banks[b]) return banks[b];
    var d = b64dec(R.rom(b * 0x4000, 0x4000));
    return d.length === 0x4000 ? (banks[b] = d) : null;
  }
  function word(bank, a) { var d = romBank(bank); return d ? d[a - 0x4000] | d[a - 0x3FFF] << 8 : -1; }

  // ------------------------------------------------------------------ the level map (save RAM banks 1-3), from the ROM
  // The stage's record: 0A:4195 + 2 * stage on a CGB (0A:41FD on a DMG; $FFFE says which) -> [0] $C642, [1] width,
  // [2] level bank, [3-4] level pointer, [5-6] object map, ..., [15-16] block tiles (bank $06), [17-18] attributes (bank $3C).
  // The level (00:2249): rows of `width` blocks; codes 0 end, n < $80 the next byte n times, n >= $80 n & $7F bytes.
  // tools/re/link_levelrom.py: every corpus stage matches save RAM but for the cells the player changed (239 of 697,440).
  var lv = { stage: -1, base: null, live: null, pend: {}, at: 0 };
  function unpack(stage, cgb) {
    var p = word(0x0A, (cgb ? 0x4195 : 0x41FD) + stage * 2);
    var rec = romBank(0x0A); if (!rec || p < 0x4000 || p >= 0x7FE0) return null;
    rec = rec.subarray(p - 0x4000, p - 0x4000 + 20);
    var width = rec[1], bank = rec[2], src = rec[3] | rec[4] << 8, d = romBank(bank);
    if (!d || !width || src < 0x4000 || src >= 0x8000) return null;
    var out = new Uint8Array(160 * 96), row = 0, col = 0, o = src - 0x4000, guard = 0;
    function put(v) { if (row < 96 && col < 160) out[row * 160 + col] = v; if (++col === width) { col = 0; row++; } }
    while (o < 0x4000 && guard++ < 40000) {
      var n = d[o++];
      if (!n) break;
      if (n & 0x80) { for (var i = 0; i < (n & 0x7F) && o < 0x4000; i++) put(d[o++]); }
      else { var v = d[o++]; for (var j = 0; j < n; j++) put(v); }
    }
    return out;
  }
  /** What the game writes over each block it changes (corpus, 1,530 dumps: always the same block for the same one) */
  var TRANS = { 0x00: 0x78, 0x01: 0x79, 0x03: 0x78, 0x04: 0x78, 0x08: 0x7A, 0x0B: 0x78, 0x0C: 0x78, 0x20: 0x78, 0x21: 0x79,
                0x22: 0x7A, 0x23: 0x7B, 0x25: 0x7D, 0x31: 0x7A, 0x32: 0x7B, 0x33: 0x7A, 0x34: 0x7B, 0x58: 0x78, 0x5C: 0x78,
                0x5D: 0x79, 0x6B: 0x7B, 0x71: 0x7C, 0x7E: 0x78, 0x7F: 0x79 };
  /** Blocks on screen whose BG map tiles changed (a coin taken, a block broken) take the block with those tiles, once
   *  two snapshots agree. Only blocks wholly on screen and above the window (the coin counter at WY 138). */
  function liveBlocks(cgb) {
    var io = readRange(0xFF40, 12), cam = readRange(0xFFAD, 4), tab = readRange(0xC400, 512);
    if (!io || !cam || !tab) return;
    var lcdc = io[0], bgm = readRange((lcdc & 8) ? 0x9C00 : 0x9800, 0x400), cam2 = readRange(0xFFAD, 4);
    if (!bgm || !cam2 || toHex(cam) !== toHex(cam2)) return;
    var camy = cam[0] << 8 | cam[1], camx = cam[2] << 8 | cam[3], wy = (lcdc & 0x20) ? Math.min(io[10], 144) : 144;
    // The game only ever writes blocks $78-$7D into the level (a coin taken, a block broken: 5,364 changed cells over the
    // corpus, tools/re/link_levelrom.py), and many blocks share their tiles (a blank block's tiles match up to 9 blocks
    // with other colours), so only those blocks are taken.
    // $78, $79 and $7D often share their tiles and differ only in colour, so the block the game writes is taken from what
    // was there (TRANS: the same in every corpus stage where that block changed), the tiles deciding only past that.
    var keys = {};
    for (var b = 0x78; b < 0x80; b++) { var k = tab[b * 4] + ',' + tab[b * 4 + 1] + ',' + tab[b * 4 + 2] + ',' + tab[b * 4 + 3]; if (!(k in keys)) keys[k] = b; }
    var seen = {};
    for (var r = (camy + 15) >> 4; r < (camy + wy) >> 4 && r < 96; r++) for (var c = (camx + 15) >> 4; c < (camx + 160) >> 4 && c < 160; c++) {
      var cur = lv.live[r * 160 + c] & 0x7F, t = [0, 1, 2, 3].map(function (q) { return bgm[((2 * r + (q >> 1)) & 31) * 32 + ((2 * c + (q & 1)) & 31)]; });
      if (t[0] === tab[cur * 4] && t[1] === tab[cur * 4 + 1] && t[2] === tab[cur * 4 + 2] && t[3] === tab[cur * 4 + 3]) continue;
      var nb = keys[t.join(',')], tb = TRANS[lv.base[r * 160 + c] & 0x7F];
      if (nb === undefined) continue;                           // an object drawn into the BG map, or a frame in between
      if (tb !== undefined && t[0] === tab[tb * 4] && t[1] === tab[tb * 4 + 1] && t[2] === tab[tb * 4 + 2] && t[3] === tab[tb * 4 + 3]) nb = tb;
      var key = r * 160 + c; seen[key] = 1;
      if (lv.pend[key] === nb) { lv.live[key] = (lv.live[key] & 0x80) | nb; delete lv.pend[key]; }
      else lv.pend[key] = nb;
    }
    for (var p in lv.pend) if (!seen[p]) delete lv.pend[p];
  }
  function level() {
    var h = readAddrs([0xD510, 0xFFFE]);
    if (!h || !romOk) return '';
    var stage = h[0], cgb = h[1] !== 0;
    if (stage > 0x32) return '';
    if (stage !== lv.stage || !lv.base) {
      var base = unpack(stage, cgb);
      if (!base) return '';
      lv = { stage: stage, base: base, live: base.slice(), pend: {}, at: 0 };
    }
    liveBlocks(cgb);
    return b64enc(lv.live);
  }

  // ------------------------------------------------------------------ colours: the core's GBC colour correction
  // Gambatte's "accurate" correction (video_libretro.cpp gbcToRgb32, Pokefan531's) as RetroArch's current Gambatte
  // does it by default: gamma in = 2.2 - front light (central 0.5), 5 bits out, as RGB565. Checked on
  // RetroArch 1.22.2 against its own screenshot in stage $13 (tests/ra_bridge.py, ra_compare.py). The Dual's older
  // core has no front light (2.2 in), so the Dual's colours are a little darker.
  var ccCache = {}, GIN = 1.7;
  function cc(v) {
    if (ccCache[v] !== undefined) return ccCache[v];
    var r = Math.pow((v & 31) / 31, GIN), g = Math.pow((v >> 5 & 31) / 31, GIN), b = Math.pow((v >> 10 & 31) / 31, GIN);
    var rc = 0.94 * (0.82 * r + 0.24 * g - 0.06 * b), gc = 0.94 * (0.125 * r + 0.665 * g + 0.21 * b), bc = 0.94 * (0.195 * r + 0.075 * g + 0.73 * b);
    function f(x) { x = Math.pow(Math.max(0, x), 1 / 2.2); x = Math.min(1, x); return (((x * 31) + 0.5) | 0) & 31; }
    var o = [f(rc), f(gc), f(bc)];
    // RGB565 out: green's 5 bits sit doubled in the 6-bit field, so it widens as x << 3 | x >> 3
    return (ccCache[v] = [o[0] << 3 | o[0] >> 2, o[1] << 3 | o[1] >> 3, o[2] << 3 | o[2] >> 2]);
  }

  // ------------------------------------------------------------------ video snapshot (the Dual's Native.video layout)
  // VRAM bank 0 | bank 1 | BG palettes 64 | OBJ palettes 64 | OAM 160 | LCDC SCY SCX WY WX | 64 colours RGB (0x4125 + 192)
  var vid = '', vidAt = 0, fullMs = 250;
  function video() {
    var now = Date.now();
    if (vid && now - vidAt < fullMs - 10) return vid;
    var v0 = readRange(0x8000, 0x2000), pal = readRange(0xC780, 0x80), io = readRange(0xFF40, 12);
    if (!v0 || !pal || !io) return vid;
    var out = new Uint8Array(0x4125 + 192);
    out.set(v0, 0);
    out.set(pal, 0x4000);
    var oam = readRange(0xFE00, 0x20); if (oam) out.set(oam, 0x4080);
    out[0x4120] = io[0]; out[0x4121] = io[2]; out[0x4122] = io[3]; out[0x4123] = io[10]; out[0x4124] = io[11];
    for (var i = 0; i < 64; i++) { var c = cc(pal[i * 2] | pal[i * 2 + 1] << 8); out[0x4125 + i * 3] = c[0]; out[0x4126 + i * 3] = c[1]; out[0x4127 + i * 3] = c[2]; }
    vid = b64enc(out); vidAt = now;
    return vid;
  }

  // ------------------------------------------------------------------ the font, from a stage card (as the Dual's extract.c)
  // On a card (mode 3, screen $0B) VRAM bank 0 $8000-$97FF holds the bold font, the script font and the scroll frame; the
  // card's BG map row 3, column 5 reads CHAPTER in its tiles. RomGfx.buildFont's arrangement, and its marks drawn here.
  var CHAPTER = [0x5F, 0x48, 0x5D, 0x50, 0x54, 0x45, 0x52];
  var EXTRA = [['.', [0, 0, 0, 0, 0, 0x18, 0x18, 0]], [',', [0, 0, 0, 0, 0, 0x18, 0x18, 0x30]], [':', [0, 0x18, 0x18, 0, 0, 0x18, 0x18, 0]],
    ['?', [0x3C, 0x66, 0x06, 0x0C, 0x18, 0, 0x18, 0]], ['/', [0x02, 0x06, 0x0C, 0x18, 0x30, 0x60, 0x40, 0]],
    ['%', [0x62, 0x66, 0x0C, 0x18, 0x30, 0x66, 0x46, 0]], ['+', [0, 0x18, 0x18, 0x7E, 0x18, 0x18, 0, 0]],
    ['(', [0x0C, 0x18, 0x30, 0x30, 0x30, 0x18, 0x0C, 0]], [')', [0x30, 0x18, 0x0C, 0x0C, 0x0C, 0x18, 0x30, 0]],
    ['=', [0, 0, 0x7E, 0, 0x7E, 0, 0, 0]], ['<', [0x0C, 0x18, 0x30, 0x60, 0x30, 0x18, 0x0C, 0]], ['>', [0x30, 0x18, 0x0C, 0x06, 0x0C, 0x18, 0x30, 0]],
    ['#', [0x24, 0x7E, 0x24, 0x24, 0x7E, 0x24, 0, 0]], ['"', [0x66, 0x66, 0x44, 0, 0, 0, 0, 0]], ['*', [0, 0x66, 0x3C, 0xFF, 0x3C, 0x66, 0, 0]],
    ['_', [0, 0, 0, 0, 0, 0, 0, 0x7E]], ['&', [0x38, 0x6C, 0x38, 0x76, 0xDC, 0xCC, 0x76, 0]],
    [0x0B, [0x3C, 0x7E, 0xDB, 0xDB, 0xDB, 0xDB, 0x7E, 0x3C]], [0x0D, [0x6C, 0xFE, 0xFE, 0xFE, 0x7C, 0x38, 0x10, 0]],
    [0x1D, [0x6C, 0x92, 0x82, 0x82, 0x44, 0x28, 0x10, 0]]];
  function buildFont(v) {
    var out = new Uint8Array(128 * 16);
    function put(c, t) {
      var off = t >= 0x80 ? 0x0800 + (t - 0x80) * 16 : 0x1000 + t * 16;
      for (var y = 0; y < 8; y++) {
        var lo = v[off + y * 2], hi = v[off + y * 2 + 1], nlo = 0, nhi = 0;
        for (var x = 0; x < 8; x++) {
          var p = ((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1), q = p === 3 ? 1 : p === 2 ? 2 : 0;
          nlo |= (q & 1) << (7 - x); nhi |= ((q >> 1) & 1) << (7 - x);
        }
        out[c * 16 + y * 2] = nlo; out[c * 16 + y * 2 + 1] = nhi;
      }
    }
    var c;
    for (c = 0x30; c <= 0x39; c++) put(c, c);
    for (c = 0x44; c <= 0x5A; c++) { put(c, c); put(c + 0x20, c); }
    for (c = 0; c < 3; c++) { put(0x41 + c, 0x5D + c); put(0x61 + c, 0x5D + c); }
    put(0x21, 0x21); put(0x2D, 0x2D); put(0x27, 0x5B);
    put(0x7B, 0x84); put(0x7C, 0x86); put(0x5C, 0x87); put(0x5D, 0x89); put(0x7D, 0x90); put(0x5B, 0x80); put(0x7F, 0x90);
    EXTRA.forEach(function (e) {
      var k = typeof e[0] === 'string' ? e[0].charCodeAt(0) : e[0];
      for (var y = 0; y < 8; y++) { out[k * 16 + y * 2] = e[1][y]; out[k * 16 + y * 2 + 1] = 0; }
    });
    return out;
  }
  var fontB64 = lsGet('font', '') || '';
  function watchCard(mode, screen) {
    if (mode !== 3 || screen !== 0x0B) return;
    var row = readRange(0x9800 + 3 * 32 + 5, 7), v = readRange(0x8000, 0x1800);
    if (!row || !v) return;
    for (var i = 0; i < 7; i++) if (row[i] !== CHAPTER[i]) return;
    var f = b64enc(buildFont(v));
    if (f !== fontB64) {
      var first = !fontB64;
      fontB64 = f; lsSet('font', f);
      if (first && window.onAssets) window.onAssets();
    }
  }

  // ------------------------------------------------------------------ RetroArch state
  var stat = null, statAt = 0, rom = null;
  function status() {
    var now = Date.now();
    if (stat && now - statAt < 250) return stat;
    try { stat = JSON.parse(R.status()); } catch (e) { stat = { linked: false }; }
    try { rom = R.romInfo() ? JSON.parse(R.romInfo()) : null; } catch (e) { rom = null; }
    romOk = !!(rom && rom.ok);
    statAt = now;
    return stat;
  }
  /** What stops the link, or '' when the game can be read: norom, badrom, noreply, nogame, wrong, nomap. */
  function problem() {
    var s = status();
    if (!rom) return 'norom';
    if (!rom.ok) return 'badrom';
    if (!s.linked) return 'noreply';
    if (s.state !== 'PLAYING' && s.state !== 'PAUSED') return 'nogame';
    if (s.crc && parseInt(s.crc, 16) !== CRC) return 'wrong';          // RetroArch writes it without leading zeros
    if (/no memory map|no descriptor/.test(s.memErr || '') && !readRange(0xC000, 1)) return 'nomap';
    return '';
  }

  // ------------------------------------------------------------------ pacing (as Shantae Link 0.10)
  // Hot: the game's state, Wario and the camera (C600, D500, FF80 blocks) every 50-100 ms; the rest (VRAM above all)
  // every 200-300 ms.
  var mapOn = false, moveAt = 0, lastPos = '', pace = '';
  if (R.setHot) R.setHot('c600,d500,ff80');
  function moving() { return Date.now() - moveAt < 1500; }
  setInterval(function () {
    if (problem()) return;
    var h = readAddrs([0xC6F1, 0xC6F2, 0xD53A, 0xD53B, 0xD53C, 0xD53D, 0xFFAD, 0xFFAE, 0xFFAF, 0xFFB0]);
    if (!h) return;
    watchCard(h[0], h[1]);
    var pos = toHex(h.subarray(2));
    if (pos !== lastPos) { lastPos = pos; moveAt = Date.now(); }
    var hotMs = mapOn && moving() ? 50 : 100;
    fullMs = moving() ? 300 : 250;
    if (hotMs + ':' + fullMs !== pace) { pace = hotMs + ':' + fullMs; if (R.setPace) R.setPace(hotMs, fullMs); }
  }, 100);

  // ------------------------------------------------------------------ Native.mem: the same bytes the Dual reads
  /** "addr:len" (CPU), "wN:addr:len" (WRAM bank N), "vN:addr:len" (VRAM bank N) -> hex, '' when anything can't be read.
   *  Bank 4 $D400-$D5FF (the blocks' attributes) comes from the ROM table the game copied it from. */
  function mem(spec) {
    var list = [], fromRom = [], attr = null;
    var parts = spec.split(',');
    for (var k = 0; k < parts.length; k++) {
      var it = parts[k], kind = '', bank = 0;
      if (/^[wv][0-7]:/.test(it)) { kind = it[0]; bank = +it[1]; it = it.substr(3); }
      var p = it.split(':'), a = parseInt(p[0], 16), n = p.length > 1 ? parseInt(p[1], 10) : 1;
      for (var i = 0; i < n; i++) {
        var ad = (a + i) & 0xFFFF;
        if (kind === 'w' && bank === 4 && ad >= 0xD400 && ad < 0xD600) {
          if (!attr) {
            var ptr = readAddrs([0xC760, 0xC761]), d = romBank(0x3C);
            if (!ptr || !d) return '';
            var at = (ptr[0] << 8 | ptr[1]) - 0x4000;
            if (at < 0 || at + 0x200 > 0x4000) return '';
            attr = d.subarray(at, at + 0x200);
          }
          fromRom.push([list.length, attr[ad - 0xD400]]); list.push(0xC000);
        }
        else if (kind === 'w') list.push(wram(bank, ad));
        else if (kind === 'v') list.push(bank ? -1 : 0x8000 + ((ad - 0x8000) & 0x1FFF));
        else list.push(cpu(ad));
      }
    }
    var b = readAddrs(list);
    if (!b) return '';
    for (var j = 0; j < fromRom.length; j++) b[fromRom[j][0]] = fromRom[j][1];
    return toHex(b);
  }

  // ------------------------------------------------------------------ settings this app keeps (the Dual's are in its menu)
  var saved = lsGet('saved', {}), ffOn = false;

  window.Native = {
    ra: true,
    mapOn: function (on) { mapOn = !!on; },
    moving: moving,
    beat: function (s) { if (R.beat) R.beat(s); },                    // freeze report (MainActivity)
    lastHang: function () { return R.lastHang ? R.lastHang() : ''; },
    version: function () { return R.version(); },
    running: function () { return !problem(); },
    raStatus: function () { var s = status(); return { problem: problem(), state: s.state || '', game: s.game || '', version: s.version || '',
                                                       host: s.host || '', port: s.port || 0, rom: rom, age: s.age }; },
    mem: function (spec) { return problem() ? '' : mem(spec); },
    level: function () { return problem() ? '' : level(); },
    video: function () { return problem() ? '' : video(); },
    title: function () { return ''; },
    font: function () { return fontB64; },
    hasFont: function () { return !!fontB64; },
    rom: function (off, len) { return R.rom(off, len); },
    /** LINK BUTTONS (100, 150, 200) and ALT ROUTE NOTES: the Dual's SETTINGS, here on OPTIONS */
    buttons: function () { return lsGet('buttons', 100); },
    setButtons: function (v) { lsSet('buttons', v); if (window.onLayout) window.onLayout(); },
    routeNotes: function () { return !!lsGet('notes', false); },
    setRouteNotes: function (on) { lsSet('notes', !!on); },
    overlay: function () { return false; },
    panelOn: function () { return false; },
    close: function () {},
    menu: function () { R.send('MENU_TOGGLE'); },
    /** -1 reads, 0 off, 1 on, 2 toggles. RetroArch only has a toggle, so this follows what the Link screen asked for. */
    ff: function (mode) {
      var want = mode === 2 ? !ffOn : mode === 1 ? true : mode === 0 ? false : ffOn;
      if (want !== ffOn) { R.send('FAST_FORWARD'); ffOn = want; }
      return ffOn;
    },
    slots: function () { return JSON.stringify([1, 2, 3, 4].map(function (n) { return { n: n, time: saved[n] || 0 }; })); },
    // RetroArch 1.22.2 has LOAD_STATE_SLOT but no SAVE_STATE_SLOT, and no way to read the current slot (Shantae Link):
    // step the slot down until it stops at -1, up to n, then SAVE_STATE, 50 ms apart. Leaves RetroArch on slot n.
    saveSlot: function (n) {
      if (problem()) return false;
      var c = []; for (var i = 0; i < 20; i++) c.push('STATE_SLOT_MINUS');
      for (i = 0; i <= n; i++) c.push('STATE_SLOT_PLUS');
      c.push('SAVE_STATE');
      R.sendPaced(c.join('|'), 50);
      saved[n] = Date.now(); lsSet('saved', saved); return true;
    },
    loadSlot: function (n) { if (problem()) return false; R.send('LOAD_STATE_SLOT ' + n); return true; },
    thumb: function () { return ''; },
    pickRom: function () { R.pickRom(); }
  };
  window.onRomPicked = function (msg) {
    banks = {}; lv = { stage: -1, base: null, live: null, pend: {}, at: 0 }; statAt = 0;
    window.raRomMsg = msg || '';
    if (window.onRom) window.onRom();
  };
  window._raLevel = function (c, r) {                         // tests: the level's stage, cells changed, and one cell's block
    if (!lv.base) return null;
    var n = 0; for (var i = 0; i < lv.live.length; i++) n += lv.live[i] !== lv.base[i];
    return { stage: lv.stage, changed: n, at: c === undefined ? null : lv.live[r * 160 + c] & 0x7F };
  };
})();
