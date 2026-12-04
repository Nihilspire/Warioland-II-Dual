/* The launcher's backdrop (0.9, the user: "make the launcher background more reminiscent of the title screen island. Keep
 * pixels exactly square and within an snes style limitation"; 0.7-0.8 had a sunset over a pirate sea). An island seen
 * from above at an angle in a pale sea, as the game's title shows one, drawn here from scratch: its own coast, woods,
 * sand, cliffs and castle, nothing taken or traced from the game.
 * SNES-style limits: every colour is 15-bit (5 bits a channel, as the SNES's CGRAM), 41 in all, each part inside one
 * 16-colour palette (sea, land, woods, castle, sky things); hard pixels, no blending or smoothing. menu.js scales the
 * canvas by whole numbers only, so each pixel is an exact square of device pixels.
 *   WScene.draw(ctx, W, H, t, box)   t: the menu's tick (20 a second); box {x, y, w, h}: where the island goes (menu.js
 *   keeps it clear of the menu). The still parts are drawn once per size, the moving ones each frame. */
(function () {
  function c15(r, g, b) {                                   // a 15-bit colour (0-31 a channel) as the screen shows it
    var e = function (v) { var q = (v << 3) | (v >> 2); return ('0' + q.toString(16)).slice(-2); };
    return '#' + e(r) + e(g) + e(b);
  }
  // palette 0, the sea (9)
  var SEA = c15(21, 29, 28), SEA_D = c15(17, 26, 26), SEA_L = c15(25, 31, 30), SHALLOW = c15(17, 28, 25),
      SHALLOW_L = c15(21, 30, 26), FOAM = c15(30, 31, 31), DEEP = c15(14, 23, 24), SHADOW = c15(18, 25, 25), CLOUDSH = c15(19, 27, 26);
  // palette 1, the land: cliffs and sand (10)
  var ROCK_L = c15(24, 17, 11), ROCK = c15(19, 12, 8), ROCK_D = c15(13, 7, 6), ROCK_K = c15(8, 4, 5),
      SAND_L = c15(30, 27, 19), SAND = c15(28, 23, 14), SAND_D = c15(24, 18, 10), PATH = c15(26, 21, 16), GRASS = c15(17, 23, 9), GRASS_D = c15(12, 18, 7);
  // palette 2, the woods (6)
  var LEAF_K = c15(3, 9, 6), LEAF_D = c15(5, 14, 7), LEAF = c15(9, 19, 8), LEAF_L = c15(15, 24, 9), LEAF_H = c15(22, 28, 13), TRUNK = c15(11, 7, 5);
  // palette 3, the castle (10)
  var STONE_H = c15(31, 28, 26), STONE_L = c15(30, 24, 22), STONE = c15(25, 18, 18), STONE_D = c15(17, 10, 13), WIN = c15(5, 4, 9),
      ROOF_L = c15(29, 12, 11), ROOF = c15(23, 6, 8), ROOF_D = c15(15, 3, 6), FLAG = c15(31, 25, 6), FLAG_D = c15(25, 17, 3);
  // palette 4, things in the sky (6)
  var CLOUD = c15(31, 31, 31), CLOUD_S = c15(25, 28, 31), CLOUD_D = c15(20, 24, 29), BIRD = c15(31, 31, 30), BIRD_D = c15(13, 15, 19), SAIL = c15(31, 30, 27);

  var still = null, key = '', L = null, seed = 1;
  function rnd() { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; }
  function hash(x, y) { var h = (x * 374761393 + y * 668265263) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
  function rect(x, c, X, Y, w, h) { x.fillStyle = c; x.fillRect(Math.round(X), Math.round(Y), Math.round(w), Math.round(h)); }
  function hexInt(c) { return 0xFF000000 | parseInt(c.substr(5, 2), 16) << 16 | parseInt(c.substr(3, 2), 16) << 8 | parseInt(c.substr(1, 2), 16); }

  /** The island's plan, in pixels: its middle, half-width and half-depth (the view is tilted, so it is twice as wide as
   *  deep), the cliff's height, and the coast's radius by angle (a few waves and a bay on the right) */
  function layout(W, H, box) {
    var A = Math.round(Math.min(box.w * 0.40, box.h * 0.62, 150)), B = Math.round(A * 0.5);
    var D = Math.max(5, Math.round(B * 0.26));
    var ix = Math.round(box.x + box.w / 2), iy = Math.round(box.y + box.h / 2 - D / 2 - 2);
    return { A: A, B: B, D: D, ix: ix, iy: iy, small: A < 70 };
  }
  function coast(th) {
    var r = 1 + 0.10 * Math.sin(3 * th + 1.1) + 0.06 * Math.sin(5 * th + 2.3) + 0.035 * Math.sin(11 * th + 0.4);
    var bay = Math.cos(th - 0.35);                          // a bay on the front right
    if (bay > 0.86) r -= (bay - 0.86) * 1.6;
    return r;
  }
  function onTop(x, y) {                                    // the island's flat top
    var u = (x - L.ix) / L.A, v = (y - L.iy) / L.B, th = Math.atan2(v, u);
    return Math.hypot(u, v) < coast(th);
  }
  function inWoods(x, y) {                                  // a crescent of woods round the left and back rim
    var u = (x - L.ix) / L.A, v = (y - L.iy) / L.B, th = Math.atan2(v, u), r = Math.hypot(u, v);
    var a = th < 0 ? th + 2 * Math.PI : th;                 // 0 right, PI/2 front, PI left, 3PI/2 back
    if (a < 1.75 || a > 5.25) return false;
    var depth = 0.30 + 0.12 * Math.sin(a * 4 + 0.7) + (a > 2.6 && a < 3.7 ? 0.14 : 0);       // thickest on the left
    if (a < 2.05) depth *= (a - 1.75) / 0.3;                // the hook's tip at the front left
    if (a > 4.95) depth *= (5.25 - a) / 0.3;                // and its end behind the castle
    return coast(th) - r < depth;
  }

  function drawStill(W, H, box) {
    L = layout(W, H, box);
    still = document.createElement('canvas'); still.width = W; still.height = H;
    var x = still.getContext('2d'), img = x.createImageData(W, H), px = new Uint32Array(img.data.buffer);
    var top = new Uint8Array(W * H), C = {};
    function col(c) { return C[c] || (C[c] = hexInt(c)); }
    var y0 = Math.max(0, L.iy - L.B * 1.4 | 0), y1 = Math.min(H, L.iy + L.B * 1.4 + L.D + 6 | 0);
    var x0 = Math.max(0, L.ix - L.A * 1.4 | 0), x1 = Math.min(W, L.ix + L.A * 1.4 | 0);
    for (var yy = y0; yy < y1; yy++) for (var xx = x0; xx < x1; xx++) if (onTop(xx, yy)) top[yy * W + xx] = 1;
    // the sea: flat, with the island's shallows round it
    for (var i = 0; i < W * H; i++) px[i] = col(SEA);
    for (yy = y0; yy < Math.min(H, y1 + 8); yy++) for (xx = x0; xx < x1; xx++) {
      var u = (xx - L.ix) / L.A, v = (yy - L.iy - L.D) / L.B, r = Math.hypot(u, v), cr = coast(Math.atan2(v, u));
      if (r < cr + 0.07) px[yy * W + xx] = col(SHALLOW);
      else if (r < cr + 0.13 && (xx + yy) % 2 === 0) px[yy * W + xx] = col(SHALLOW);
      if (r < cr + 0.035) px[yy * W + xx] = col(SHALLOW_L);
    }
    // the cliff under the top's front edge, in layers, and foam where it meets the water
    for (xx = x0; xx < x1; xx++) {
      var last = -999;
      for (yy = y0; yy < y1 + 2 && yy < H; yy++) {
        if (top[yy * W + xx]) { last = yy; continue; }
        var d = yy - last;
        if (d >= 1 && d <= L.D) {
          var f = d / L.D, c = f < 0.25 ? ROCK_L : f < 0.6 ? ROCK : ROCK_D;
          if ((yy + (xx >> 2)) % 4 === 0 && f > 0.2) c = f < 0.6 ? ROCK_D : ROCK_K;         // strata
          if (hash(xx >> 1, yy) < 0.08) c = ROCK_K;                                           // cracks
          if (!top[yy * W + xx - 1] && top[(yy - d) * W + xx - 1] === 0 && d < 3) c = ROCK_L;
          px[yy * W + xx] = col(c);
        } else if (d === L.D + 1 && last > 0) px[yy * W + xx] = col(FOAM);
        else if (d === L.D + 2 && last > 0 && hash(xx, yy) < 0.6) px[yy * W + xx] = col(FOAM);
      }
    }
    // the top: sand, darker at the rim, grass at the woods' edge, a path from the castle to the bay
    for (yy = y0; yy < y1; yy++) for (xx = x0; xx < x1; xx++) {
      if (!top[yy * W + xx]) continue;
      var u2 = (xx - L.ix) / L.A, v2 = (yy - L.iy) / L.B, rr = Math.hypot(u2, v2), edge = coast(Math.atan2(v2, u2)) - rr;
      var c2 = SAND;
      if (edge < 0.05) c2 = (yy < L.iy) ? SAND_L : SAND_D;                                   // the rim: lit at the back
      else if (hash(xx, yy) < 0.06) c2 = SAND_D; else if (hash(yy, xx) < 0.04) c2 = SAND_L;
      if (inWoods(xx - 6, yy) && !inWoods(xx, yy)) c2 = (xx + yy) % 2 ? GRASS : GRASS_D;      // grass before the trees
      if (inWoods(xx, yy)) c2 = GRASS_D;
      px[yy * W + xx] = col(c2);
    }
    // the path: from in front of the castle down to the bay, two pixels wide, winding
    var cX = L.ix + Math.round(L.A * 0.22), cY = L.iy - Math.round(L.B * 0.18);
    for (var k = 0; k <= 60; k++) {
      var tt = k / 60, pX = Math.round(cX + (L.A * 0.55) * tt + Math.sin(tt * 5) * L.A * 0.06), pY = Math.round(cY + 6 + (L.B * 0.55) * tt);
      for (var dx = 0; dx < 2; dx++) if (pY >= 0 && pY < H && top[pY * W + pX + dx]) px[pY * W + pX + dx] = col(PATH);
    }
    x.putImageData(img, 0, 0);
    L.top = top; L.W = W;
    // the woods: round trees drawn back to front, each lit from the upper left
    seed = 11;
    var trees = [], step = L.small ? 5 : 7;
    for (yy = y0; yy < y1; yy += step - 2) for (xx = x0; xx < x1; xx += step) {
      var jx = xx + Math.round((rnd() - 0.5) * step), jy = yy + Math.round((rnd() - 0.5) * 3);
      if (jy > 0 && jy < H && top[jy * W + jx] && inWoods(jx, jy)) trees.push([jx, jy, (L.small ? 3 : 4) + Math.round(rnd() * 2)]);
    }
    trees.sort(function (a, b) { return a[1] - b[1]; });
    trees.forEach(function (tr) { tree(x, tr[0], tr[1], tr[2]); });
    // the castle on the sand, and a few palms by the bay
    castle(x, cX, cY);
    palm(x, L.ix + Math.round(L.A * 0.62), L.iy + Math.round(L.B * 0.15));
    palm(x, L.ix + Math.round(L.A * 0.30), L.iy + Math.round(L.B * 0.55));
    // a rock off the front left, with its own foam
    var rx = L.ix - Math.round(L.A * 1.08), ry = L.iy + Math.round(L.B * 0.95);
    L.rock = [rx, ry];
    for (var j = -3; j <= 3; j++) rect(x, j < -1 ? ROCK_L : j < 2 ? ROCK : ROCK_D, rx + j * 2, ry - 4 + Math.abs(j), 2, 5 - Math.abs(j) + 1);
    rect(x, ROCK_L, rx - 2, ry - 4, 3, 1); rect(x, FOAM, rx - 7, ry + 2, 15, 1);
  }

  function tree(x, X, Y, r) {                               // a round crown with a dark side, a lit side and a shine
    for (var dy = -r; dy <= r; dy++) {
      var w = Math.round(Math.sqrt(r * r - dy * dy) + 0.3);
      rect(x, LEAF_K, X - w, Y + dy + 1, 2 * w + 1, 1);
    }
    for (dy = -r; dy <= r - 1; dy++) {
      var w2 = Math.round(Math.sqrt(r * r - dy * dy) - 0.5);
      if (w2 < 0) continue;
      rect(x, LEAF_D, X - w2, Y + dy, 2 * w2 + 1, 1);
      if (dy < r - 2) rect(x, LEAF, X - w2, Y + dy, Math.max(1, 2 * w2 - 1), 1);
      if (dy < 0) rect(x, LEAF_L, X - w2 + 1, Y + dy, Math.max(1, w2), 1);
    }
    rect(x, LEAF_H, X - Math.round(r / 2), Y - r + 1, 2, 1);
  }
  function palm(x, X, Y) {
    for (var k = 0; k < 7; k++) rect(x, k % 2 ? TRUNK : ROCK, X + (k >> 2), Y - k, 1, 1);
    var top = Y - 7;
    [[-4, 1], [-3, 0], [3, 0], [4, 1], [-2, -1], [2, -1]].forEach(function (f) { rect(x, LEAF_D, X + f[0], top + f[1] + 1, 1, 1); });
    rect(x, LEAF, X - 3, top, 7, 1); rect(x, LEAF_L, X - 1, top - 1, 3, 1); rect(x, LEAF, X - 2, top + 1, 1, 1); rect(x, LEAF, X + 2, top + 1, 1, 1);
    rect(x, SAND_D, X + 1, Y + 1, 3, 1);                      // its shadow
  }
  /** Our own castle (not the game's): a stone curtain wall with battlements and a gate, a keep behind it with a red
   *  roof, and two round towers with red cones; its shadow falls to the right on the sand. */
  function castle(x, X, Y) {
    var s = L.small ? 1 : 1.4, f = function (v) { return Math.round(v * s); };
    var wW = f(30), wH = f(9), wx = X - (wW >> 1), wy = Y;
    rect(x, SAND_D, wx + 3, wy + wH, wW + f(6), 2);           // the shadow
    // the keep, behind
    var kW = f(14), kH = f(16), kx = X - (kW >> 1), ky = wy - kH + f(4);
    rect(x, STONE, kx, ky, kW, kH); rect(x, STONE_L, kx, ky, 2, kH); rect(x, STONE_D, kx + kW - 2, ky, 2, kH);
    for (var r = 0; r < f(8); r++) {                          // its roof, a hip seen from the front
      var w = kW + 2 - r * 2 * (kW + 2) / (2 * f(8)) | 0;
      rect(x, r === 0 ? ROOF_D : ROOF, X - (w >> 1), ky - r - 1, w, 1);
      rect(x, ROOF_L, X - (w >> 1), ky - r - 1, Math.max(1, w >> 2), 1);
    }
    rect(x, WIN, X - 1, ky + f(4), 2, f(4)); rect(x, WIN, kx + 3, ky + f(7), 1, 2); rect(x, WIN, kx + kW - 4, ky + f(7), 1, 2);
    // the wall, in front
    rect(x, STONE_L, wx, wy, wW, wH); rect(x, STONE_H, wx, wy, wW, 1);
    rect(x, STONE, wx, wy + wH - 3, wW, 2); rect(x, STONE_D, wx, wy + wH - 1, wW, 1);
    for (var c = 0; c < wW; c += 4) rect(x, STONE_L, wx + c, wy - 2, 2, 2), rect(x, STONE_H, wx + c, wy - 2, 2, 1);
    for (var b = 1; b < wH - 2; b += 3) for (var c2 = (b % 2) * 3; c2 < wW; c2 += 6) rect(x, STONE, wx + c2, wy + b, 1, 1);  // stones
    rect(x, WIN, X - 2, wy + wH - f(6), 4, f(6)); rect(x, WIN, X - 1, wy + wH - f(6) - 1, 2, 1);                       // the gate
    rect(x, STONE_D, X - 3, wy + wH - f(6), 1, f(6)); rect(x, STONE_D, X + 2, wy + wH - f(6), 1, f(6));
    // the towers at the wall's ends
    L.flags = [];
    [wx - f(3), wx + wW - f(5)].forEach(function (tx) {
      var tW = f(8), tH = f(17), ty = wy + wH - tH;
      rect(x, STONE_L, tx, ty, tW, tH); rect(x, STONE_H, tx, ty, 1, tH); rect(x, STONE, tx + tW - 2, ty, 2, tH);
      rect(x, STONE_D, tx, ty + tH - 1, tW, 1);
      rect(x, WIN, tx + (tW >> 1) - 1, ty + f(5), 2, f(3));
      var cH = f(9);
      for (var r2 = 0; r2 < cH; r2++) {
        var w3 = Math.max(1, Math.round((tW + 2) * (1 - r2 / cH)));
        rect(x, r2 < 2 ? ROOF_D : ROOF, tx + (tW >> 1) - (w3 >> 1), ty - r2 - 1, w3, 1);
        if (w3 > 2) rect(x, ROOF_L, tx + (tW >> 1) - (w3 >> 1), ty - r2 - 1, 1, 1);
      }
      L.flags.push([tx + (tW >> 1), ty - cH - 1]);
    });
  }

  function cloud(ctx, X, Y, w) {                            // a flat-bottomed puff, lit from above
    X = Math.round(X); Y = Math.round(Y);
    var h = Math.round(w * 0.32);
    [[0.18, 0.55], [0.42, 0.85], [0.68, 0.65], [0.86, 0.4]].forEach(function (p) {
      var cx = X + w * p[0], r = h * p[1];
      for (var dy = -r; dy <= 0; dy++) { var ww = Math.round(Math.sqrt(r * r - dy * dy)); rect(ctx, dy > -2 ? CLOUD_S : CLOUD, cx - ww, Y + dy, 2 * ww + 1, 1); }
    });
    rect(ctx, CLOUD_S, X + 2, Y - 1, w - 4, 2); rect(ctx, CLOUD_D, X + 4, Y + 1, w - 8, 1);
  }

  window.WScene = {
    draw: function (ctx, W, H, t, box) {
      box = box || { x: 0, y: 0, w: W, h: H };
      var k = W + 'x' + H + ':' + box.x + ',' + box.y + ',' + box.w + ',' + box.h;
      if (!still || key !== k) { key = k; drawStill(W, H, box); }
      ctx.drawImage(still, 0, 0);
      var top = L.top;
      function sea(xx, yy) { return xx >= 0 && yy >= 0 && xx < W && yy < H && !top[yy * W + xx]; }
      // cloud shadows drifting over the water (the clouds themselves pass high, at the top)
      var clouds = [[0.15, 0.10, 54, 0.05], [0.62, 0.05, 40, 0.035], [0.88, 0.20, 30, 0.065]];
      clouds.forEach(function (c) {
        var w = c[2], span = W + w * 2, X = ((c[0] * W + t * c[3]) % span) - w, Y = H * c[1] + w * 0.9 + 40;
        for (var dy = 0; dy < 4; dy++) for (var xx = Math.round(X + 6 + dy); xx < X + w - 6 - dy; xx++) {
          var yy = Math.round(Y + dy);
          if ((xx + yy) % 2 === 0 && sea(xx, yy)) rect(ctx, CLOUDSH, xx, yy, 1, 1);
        }
      });
      // small waves on the open sea: short dashes that come and go, drifting
      seed = 19;
      for (var n = 0; n < Math.round(W * H / 900); n++) {
        var wx = Math.floor(rnd() * W), wy = Math.floor(rnd() * H), len = 2 + Math.floor(rnd() * 4), ph = Math.floor(rnd() * 60);
        var on = (t + ph) % 60, X2 = (wx + (t >> 4)) % W;
        if (on < 36 && sea(X2, wy) && sea(X2 + len, wy)) rect(ctx, on < 12 || on > 24 ? SEA_D : SEA_L, X2, wy, len, 1);
      }
      // ripples round the island, moving outward
      for (var ring = 0; ring < 3; ring++) {
        var g = ((t * 0.35 + ring * 9) % 27) / 27, rx = L.A * (1.12 + g * 0.42), ry = L.B * (1.12 + g * 0.42) + L.D * 0.5;
        var colr = g < 0.65 ? SEA_L : SEA_D;
        for (var a = 0; a < 360; a += 2) {
          var th = a * Math.PI / 180;
          if (Math.sin(th * 9 + ring * 2) < 0.15) continue;
          var X3 = Math.round(L.ix + Math.cos(th) * rx * coast(th)), Y3 = Math.round(L.iy + L.D * 0.6 + Math.sin(th) * ry * coast(th));
          if (sea(X3, Y3)) rect(ctx, colr, X3, Y3, 1, 1);
        }
      }
      // the rock's ripple
      var rg = (t % 40) / 40, rr = 8 + rg * 8;
      for (var a2 = 0; a2 < 360; a2 += 8) {
        var th2 = a2 * Math.PI / 180, X4 = Math.round(L.rock[0] + Math.cos(th2) * rr), Y4 = Math.round(L.rock[1] + 1 + Math.sin(th2) * rr * 0.45);
        if (Math.sin(th2) > -0.3 && sea(X4, Y4)) rect(ctx, rg < 0.6 ? SEA_L : SEA_D, X4, Y4, 1, 1);
      }
      // the foam at the cliff's foot breathes
      if ((t >> 3) % 2) {
        seed = 23;
        for (var f = 0; f < 40; f++) {
          var fx = Math.round(L.ix + (rnd() - 0.5) * 2 * L.A), fy = L.iy + L.D;
          for (var y5 = fy - L.B; y5 < fy + L.B * 1.3; y5++) if (y5 > 0 && y5 < H && !top[y5 * W + fx] && top[(y5 - L.D - 1) * W + fx]) { if (sea(fx, y5 + 2)) rect(ctx, FOAM, fx, y5 + 2, 2, 1); break; }
        }
      }
      // a little sailboat going round the island
      var bt = t * 0.004, bx = Math.round(L.ix + Math.cos(bt) * L.A * 1.45), by = Math.round(L.iy + L.D + Math.sin(bt) * (L.B * 1.5)), dir = Math.sin(bt) > 0 ? -1 : 1;
      if (sea(bx, by) && sea(bx - 6, by) && sea(bx + 6, by)) {
        rect(ctx, ROCK_D, bx - 4, by, 9, 1); rect(ctx, ROCK, bx - 3, by + 1, 7, 1); rect(ctx, FOAM, bx - 5 - dir * 2, by + 2, 4, 1);
        rect(ctx, TRUNK, bx, by - 8, 1, 8);
        for (var s = 0; s < 6; s++) rect(ctx, s === 0 ? CLOUD_D : SAIL, dir > 0 ? bx + 1 : bx - 1 - (5 - s), by - 7 + s, 5 - s + 1, 1);
        rect(ctx, FLAG, bx, by - 10, 2 * dir, 1);
      }
      // the castle's pennants
      L.flags.forEach(function (p, i) {
        rect(ctx, STONE_D, p[0], p[1] - 5, 1, 5);
        var fl = ((t >> 2) + i) % 3;
        rect(ctx, FLAG, p[0] + 1, p[1] - 5, 4 + (fl === 1 ? 1 : 0), 1);
        rect(ctx, FLAG_D, p[0] + 1, p[1] - 4 + (fl === 2 ? 1 : 0), 3, 1);
      });
      // clouds high up, drifting
      clouds.forEach(function (c) {
        var w = c[2], span = W + w * 2, X = ((c[0] * W + t * c[3]) % span) - w;
        cloud(ctx, X, H * c[1] + 12, w);
      });
      // two gulls circling over the island
      for (var gI = 0; gI < 2; gI++) {
        var ga = t * 0.012 + gI * 3, gx = Math.round(L.ix + Math.cos(ga) * L.A * (0.9 + gI * 0.3)), gy = Math.round(L.iy - L.B * 1.1 + Math.sin(ga) * L.B * 0.6);
        var up = ((t >> 2) + gI) % 4 < 2;
        rect(ctx, BIRD_D, gx + 2, gy + 9, 3, 1);                                       // its shadow below
        rect(ctx, BIRD, gx, gy, 1, 1);
        rect(ctx, BIRD, gx - 1, gy - (up ? 1 : 0), 1, 1); rect(ctx, BIRD, gx + 1, gy - (up ? 1 : 0), 1, 1);
        rect(ctx, BIRD, gx - 2, gy - (up ? 2 : 0), 1, 1); rect(ctx, BIRD, gx + 2, gy - (up ? 2 : 0), 1, 1);
      }
    }
  };
})();
