package com.jack.wl2dual;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;

import java.io.File;
import java.io.FileInputStream;

/** Graphics from the player's own game at runtime (nothing from the game ships in the APK): the ROM, and the font and frame
 *  taken from the Chapter 1 card on first start (native/extract.c, card.bin: VRAM $8000-$97FF and the BG palettes).
 *  tiles holds 128 font tiles in the pages' convention (assets/menu/gbgfx.js): char c = tile c, ink colour 1, shade 2. */
final class RomGfx {
    byte[] rom;
    byte[] tiles;
    private final Bitmap[] glyphs = new Bitmap[128];
    private final Paint paint = new Paint();
    private final Rect src = new Rect(0, 0, 8, 8), dst = new Rect();

    static byte[] read(File f) {
        try {
            if (!f.exists()) return null;
            byte[] b = new byte[(int) f.length()];
            FileInputStream in = new FileInputStream(f);
            int n = 0; while (n < b.length) { int r = in.read(b, n, b.length - n); if (r < 0) break; n += r; }
            in.close();
            return n == b.length ? b : null;
        } catch (Exception e) { return null; }
    }

    boolean load(File f) {
        byte[] b = read(f);
        if (b == null || b.length < 0x8000) { rom = null; return false; }
        rom = b;
        return true;
    }

    /** The font from the card capture. False (and no font) when it's missing or not the card. */
    boolean loadFont(File card) {
        byte[] v = read(card);
        if (v == null || v.length < 0x1800) { tiles = null; return false; }
        tiles = buildFont(v);
        for (int t = 0; t < 128; t++) glyphs[t] = glyph(t);
        paint.setFilterBitmap(false);
        return true;
    }

    boolean ready() { return rom != null && tiles != null; }

    /** The card's tile t ($8000 for 0x80-0xFF and $9000 signed for 0x00-0x7F, as LCDC $87 has it) recoloured: the game's ink
     *  (3) to 1, its outline (2) to 2, the paper to 0. */
    private static void put(byte[] out, int c, byte[] v, int t) {
        int off = t >= 0x80 ? 0x0800 + (t - 0x80) * 16 : 0x1000 + t * 16;
        for (int y = 0; y < 8; y++) {
            int lo = v[off + y * 2] & 255, hi = v[off + y * 2 + 1] & 255, nlo = 0, nhi = 0;
            for (int x = 0; x < 8; x++) {
                int p = ((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1), q = p == 3 ? 1 : p == 2 ? 2 : 0;
                nlo |= (q & 1) << (7 - x); nhi |= ((q >> 1) & 1) << (7 - x);
            }
            out[c * 16 + y * 2] = (byte) nlo; out[c * 16 + y * 2 + 1] = (byte) nhi;
        }
    }

    /** Marks the font lacks, drawn here in its style (8 rows of 8 bits, ink only). Not the game's art. */
    private static final Object[][] EXTRA = {
        { '.', new int[] { 0, 0, 0, 0, 0, 0x18, 0x18, 0 } },
        { ',', new int[] { 0, 0, 0, 0, 0, 0x18, 0x18, 0x30 } },
        { ':', new int[] { 0, 0x18, 0x18, 0, 0, 0x18, 0x18, 0 } },
        { '?', new int[] { 0x3C, 0x66, 0x06, 0x0C, 0x18, 0, 0x18, 0 } },
        { '/', new int[] { 0x02, 0x06, 0x0C, 0x18, 0x30, 0x60, 0x40, 0 } },
        { '%', new int[] { 0x62, 0x66, 0x0C, 0x18, 0x30, 0x66, 0x46, 0 } },
        { '+', new int[] { 0, 0x18, 0x18, 0x7E, 0x18, 0x18, 0, 0 } },
        { '(', new int[] { 0x0C, 0x18, 0x30, 0x30, 0x30, 0x18, 0x0C, 0 } },
        { ')', new int[] { 0x30, 0x18, 0x0C, 0x0C, 0x0C, 0x18, 0x30, 0 } },
        { '=', new int[] { 0, 0, 0x7E, 0, 0x7E, 0, 0, 0 } },
        { '<', new int[] { 0x0C, 0x18, 0x30, 0x60, 0x30, 0x18, 0x0C, 0 } },
        { '>', new int[] { 0x30, 0x18, 0x0C, 0x06, 0x0C, 0x18, 0x30, 0 } },
        { '#', new int[] { 0x24, 0x7E, 0x24, 0x24, 0x7E, 0x24, 0, 0 } },
        { '"', new int[] { 0x66, 0x66, 0x44, 0, 0, 0, 0, 0 } },
        { '*', new int[] { 0, 0x66, 0x3C, 0xFF, 0x3C, 0x66, 0, 0 } },
        { '_', new int[] { 0, 0, 0, 0, 0, 0, 0, 0x7E } },
        { '&', new int[] { 0x38, 0x6C, 0x38, 0x76, 0xDC, 0xCC, 0x76, 0 } },
        { 0x0B, new int[] { 0x3C, 0x7E, 0xDB, 0xDB, 0xDB, 0xDB, 0x7E, 0x3C } },   // coin
        { 0x0D, new int[] { 0x6C, 0xFE, 0xFE, 0xFE, 0x7C, 0x38, 0x10, 0 } },     // heart
        { 0x1D, new int[] { 0x6C, 0x92, 0x82, 0x82, 0x44, 0x28, 0x10, 0 } },     // heart, empty
    };

    static byte[] buildFont(byte[] v) {
        byte[] out = new byte[128 * 16];
        for (int c = '0'; c <= '9'; c++) put(out, c, v, c);                    // digits at their own codes
        for (int c = 'D'; c <= 'Z'; c++) { put(out, c, v, c); put(out, c + 0x20, v, c); }
        int[] abc = { 0x5D, 0x5E, 0x5F };                                        // A B C sit after the apostrophe
        for (int i = 0; i < 3; i++) { put(out, 'A' + i, v, abc[i]); put(out, 'a' + i, v, abc[i]); }
        put(out, '!', v, 0x21); put(out, '-', v, 0x2D); put(out, '\'', v, 0x5B);
        // The scroll frame of the card for the pages' boxes (gbgfx.js G.frame: { | DEL } [ \ ] codes)
        put(out, 0x7B, v, 0x84); put(out, 0x7C, v, 0x86); put(out, 0x5C, v, 0x87); put(out, 0x5D, v, 0x89);
        put(out, 0x7D, v, 0x90); put(out, 0x5B, v, 0x80); put(out, 0x7F, v, 0x90);
        for (Object[] e : EXTRA) {
            int c = e[0] instanceof Character ? (Character) e[0] : (Integer) e[0];
            int[] rows = (int[]) e[1];
            for (int y = 0; y < 8; y++) { out[c * 16 + y * 2] = (byte) rows[y]; out[c * 16 + y * 2 + 1] = 0; }
        }
        return out;
    }

    /** Ink (colour 1) white, shade (2) grey, the rest clear: tinted at draw time. */
    private Bitmap glyph(int c) {
        Bitmap bm = Bitmap.createBitmap(8, 8, Bitmap.Config.ARGB_8888);
        for (int y = 0; y < 8; y++) {
            int lo = tiles[c * 16 + y * 2] & 255, hi = tiles[c * 16 + y * 2 + 1] & 255;
            for (int x = 0; x < 8; x++) {
                int p = ((lo >> (7 - x)) & 1) | (((hi >> (7 - x)) & 1) << 1);
                bm.setPixel(x, y, p == 1 ? 0xFFFFFFFF : 0);
            }
        }
        return bm;
    }

    /** Draws text in the game's font; px is the size of one Game Boy pixel on screen. */
    void text(Canvas c, String s, float x, float y, float px, int color) {
        if (!ready()) return;
        paint.setColorFilter(new android.graphics.PorterDuffColorFilter(color, android.graphics.PorterDuff.Mode.SRC_IN));
        for (int i = 0; i < s.length(); i++) {
            int ch = s.charAt(i);
            if (ch <= 0x20 || ch >= 0x80) continue;
            dst.set(Math.round(x + i * 8 * px), Math.round(y), Math.round(x + (i + 1) * 8 * px), Math.round(y + 8 * px));
            c.drawBitmap(glyphs[ch], src, dst, paint);
        }
        paint.setColorFilter(null);
    }

    /** One icon (0x00-0x1F) or glyph, tinted. */
    void icon(Canvas c, int code, float x, float y, float px, int color) {
        if (!ready() || code < 0 || code >= 128) return;
        paint.setColorFilter(new android.graphics.PorterDuffColorFilter(color, android.graphics.PorterDuff.Mode.SRC_IN));
        dst.set(Math.round(x), Math.round(y), Math.round(x + 8 * px), Math.round(y + 8 * px));
        c.drawBitmap(glyphs[code], src, dst, paint);
        paint.setColorFilter(null);
    }
}
