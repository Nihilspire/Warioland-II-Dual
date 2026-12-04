// For linktest.py --eval (tests/endingglitch.sh): the report card against the game's progress bytes.
// 1. The stage card's scratch (tests/endingtest.py): 40 times $D521-$D528 = 04 ... for 33 ms (mode $03 screen $0D) at
//    varied moments against the page's ~100 ms reads, then put back: the card must stay shut.
// 2. ?2-5's clear (its cleared bit, no ending bit; it opens 3-1, tools/re/clearroutes.py): must stay shut.
// 3. Each of the five endings as the game records it at the clear (27:4948: the stage's cleared bit and its $D521 bit in
//    the same frame): the card must open with that stage. Returns one line.
(async function () {
  var sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  var base = [0x00, 0x01, 0, 0, 0, 0, 0, 0], scr = [0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04];
  function put(v, screen) { for (var i = 0; i < 8; i++) __poke(0xD521 + i, v[i]); __poke(0xC6F1, 3); __poke(0xC6F2, screen); }
  function clear(v, s) { v = v.slice(); v[1 + (s >> 3)] |= 1 << (s & 7); return v; }   // $D522 + s/8, bit s%8
  put(base, 0x11); await sleep(600);
  var glitch = 'never';
  for (var k = 0; k < 40 && glitch === 'never'; k++) {
    put(scr, 0x0D); await sleep(33); put(base, 0x10); await sleep(17); put(base, 0x11);
    await sleep(150 + (k * 37) % 110);
    if (window._linkState().card) glitch = 'at flash ' + (k + 1);
  }
  var v = clear(base, 0x22); put(v, 0x11); await sleep(600);
  var q25 = !!window._linkState().card;
  var ends = [0x18, 0x1D, 0x27, 0x2C, 0x31], got = [];
  for (var i = 0; i < 5; i++) {
    _closeCard();
    v = clear(v, ends[i]); v[0] |= 1 << i; put(v, 0x11); await sleep(600);
    var c = window._linkState().card; got.push(c ? (window._linkCard().ending === ends[i] ? 'ok' : 'stage ' + window._linkCard().ending) : 'shut');
  }
  return 'scratch opened the card: ' + glitch + ' (40 flashes); ?2-5 cleared opened it: ' + q25 +
         '; endings 5-5 ?1-5 ?3-5 ?4-5 ?5-5: ' + got.join(' ');
})()
