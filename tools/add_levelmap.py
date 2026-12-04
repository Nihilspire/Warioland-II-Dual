"""Adds the level map to the Link bridge: Native.levelMap() (JNI) and LinkBridge.level() (base64), and sN: save RAM banks
in Native.mem."""
R = '/home/claude/wl2-dual/'


def edit(path, pairs):
    s = open(R + path).read().replace('\r\n', '\n')
    for a, b in pairs:
        assert s.count(a) == 1, (path, a[:80])
        s = s.replace(a, b)
    open(R + path, 'w', newline='\n').write(s)
    print('edited', path)


edit('native/gbjni.c', [
    (''' * "wN:addr" reads WRAM bank N at D000-DFFF (or C000-CFFF for bank 0) regardless of SVBK; "v1:addr" VRAM bank 1. */''',
     ''' * "wN:addr" reads WRAM bank N at D000-DFFF (or C000-CFFF for bank 0) regardless of SVBK; "v1:addr" VRAM bank 1;
 * "sN:addr" save RAM bank N at A000-BFFF (Wario Land II unpacks its levels there). */'''),
    ('''    if ((p[0] == 'w' || p[0] == 'v') && p[1] >= '0' && p[1] <= '7' && p[2] == ':') { kind = p[0]; bank = p[1] - '0'; p += 3; }''',
     '''    if ((p[0] == 'w' || p[0] == 'v' || p[0] == 's') && p[1] >= '0' && p[1] <= '7' && p[2] == ':') { kind = p[0]; bank = p[1] - '0'; p += 3; }'''),
    ('''      else if (kind == 'v') v = gb_vram(bank, ad - 0x8000);''',
     '''      else if (kind == 'v') v = gb_vram(bank, ad - 0x8000);
      else if (kind == 's') { size_t sn; const uint8_t *sr = gb_sram(&sn); size_t o2 = (size_t)bank * 0x2000 + ((ad - 0xA000) & 0x1FFF); v = sr && o2 < sn ? sr[o2] : 0; }'''),
    ('''EXPORT void J(video)(JNIEnv *e, jclass c, jbyteArray out) {''',
     '''/* The level as the game unpacked it (WL2-RAM.md "Level map"): 96 rows of 160 blocks, row r from save RAM bank 1 + r/32,
 * $A000 + (r%32)*$100. 0 when nothing is loaded. */
EXPORT jint J(levelMap)(JNIEnv *e, jclass c, jbyteArray out) {
  size_t n; const uint8_t *s = gb_sram(&n);
  if (!s || n < 0x8000 || (*e)->GetArrayLength(e, out) < 160 * 96) return 0;
  for (int r = 0; r < 96; r++)
    (*e)->SetByteArrayRegion(e, out, r * 160, 160, (const jbyte *)(s + (size_t)(1 + r / 32) * 0x2000 + (r % 32) * 0x100));
  return 160 * 96;
}
EXPORT void J(video)(JNIEnv *e, jclass c, jbyteArray out) {'''),
])
edit('app/src/com/jack/wl2dual/Native.java', [
    ('''    public static native String mem(String spec);''',
     '''    public static native String mem(String spec);
    /** The level map (WL2-RAM.md "Level map"): 96 rows x 160 blocks into out (15360 bytes). Returns the bytes written, 0 if none. */
    public static native int levelMap(byte[] out);'''),
    ('''    /** "CA70:16,C39D:1" -> hex string of the bytes, in order. Addresses "w3:D042" read WRAM bank 3 directly. */''',
     '''    /** "C6F1:2,D510:1" -> hex string of the bytes, in order. "w4:D400" reads WRAM bank 4, "s1:A000" save RAM bank 1 directly. */'''),
])
edit('app/src/com/jack/wl2dual/MainActivity.java', [
    ('''        @JavascriptInterface public String pal() { return started ? emu.palHex : ""; }''',
     '''        @JavascriptInterface public String pal() { return started ? emu.palHex : ""; }
        /** The level map, base64 (Native.levelMap: 96 rows x 160 blocks), or "" with no game running. */
        @JavascriptInterface public String level() {
            if (!started) return "";
            final byte[] b = new byte[160 * 96];
            final int[] n = { 0 };
            emu.call(new Runnable() { public void run() { n[0] = Native.levelMap(b); } }, 500);
            return n[0] > 0 ? Base64.encodeToString(b, Base64.NO_WRAP) : "";
        }'''),
])
