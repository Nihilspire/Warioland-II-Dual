package com.jack.wl2dual;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapShader;
import android.graphics.Canvas;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Shader;
import android.view.View;
import java.nio.ByteBuffer;

/** Draws the Game Boy picture, plus game-themed borders in the space left around it on wide screens. */
final class GameView extends View {
    final Object lock = new Object();
    // The emulation thread only hands over pixels (post). Bitmaps are written here on the UI thread, just before they're
    // drawn: Android's render thread reads a Bitmap on its own schedule, so writing one from the emulation thread could
    // show half a new frame. One picture per draw, oldest first, keeps the steps even while scrolling (FrameQueue).
    private final FrameQueue queue = new FrameQueue(Native.PIC_W * Native.PIC_H * 2);
    private final Bitmap[] frames = new Bitmap[3];
    private int bmpIdx;
    private Bitmap frame;
    boolean wideOn = true;
    final boolean recomp = Native.backend() == 1;
    int viewRows = 144;                 // recomp: rows of world the player asked for (VIEW SIZE)
    volatile int wantW, wantH;          // the picture that fills this view (WIDE VIEW), read by the emulation thread
    String aspect = "square";           // "square" (GB pixels are square, 10:9) or "stretch"
    boolean bezels = true, hud = true, integer = false, showStats = false;
    MainActivity host;
    volatile BezelTheme theme;
    volatile String osd = "";
    volatile long osdUntil;
    RomGfx gfx;

    private final Paint pix = new Paint(), fill = new Paint();
    private final Rect src = new Rect();
    final RectF dst = new RectF();
    private BezelTheme shaderFor;
    private BitmapShader shader;
    private final Matrix m = new Matrix();
    private int hudTick;
    private boolean hudInGame;

    GameView(Context c) {
        super(c);
        pix.setFilterBitmap(false);
        pix.setDither(false);
        setBackgroundColor(0xFF000000);
    }

    /** The emulation thread's new picture: px is w x h RGB565. */
    void post(ByteBuffer px, int w, int h) {
        synchronized (lock) { queue.put(px, w, h); }
        postInvalidateOnAnimation();
    }
    void clearFrame() {
        synchronized (lock) { frame = null; queue.clear(); }
    }
    /** Under lock, on the UI thread: the next picture into bitmaps the render thread isn't drawing from. */
    private void takePending() {
        FrameQueue.Slot q = queue.take();
        if (q == null) return;
        bmpIdx = (bmpIdx + 1) % 3;
        Bitmap b = frames[bmpIdx];
        if (b == null || b.getWidth() != q.w || b.getHeight() != q.h) b = frames[bmpIdx] = Bitmap.createBitmap(q.w, q.h, Bitmap.Config.RGB_565);
        q.pic.rewind(); b.copyPixelsFromBuffer(q.pic);
        frame = b;
    }

    void layoutGame(int w, int h) {
        float W = getWidth(), H = getHeight();
        if (W <= 0 || H <= 0) return;
        if (aspect.equals("stretch")) { dst.set(0, 0, W, H); return; }
        float s = Math.min(W / w, H / (float) h);
        if (integer && s >= 1) s = (float) Math.floor(s);
        float gw = w * s, gh = h * s;
        float x = (W - gw) / 2f, y = (H - gh) / 2f;
        dst.set(Math.round(x), Math.round(y), Math.round(x + gw), Math.round(y + gh));
    }

    /** WIDE VIEW: as wide as this view's shape allows at the rows asked for, even, so whole pixels stay centred. */
    private void wantPicture() {
        int W = getWidth(), H = getHeight();
        if (W <= 0 || H <= 0) return;
        int rows = wideOn && recomp ? Math.min(viewRows, Native.PIC_H) : 144;
        int w = wideOn && !aspect.equals("stretch") ? (rows * W / H) & ~1 : 160;
        wantW = Math.max(160, Math.min(Native.PIC_W, w)); wantH = rows;
    }

    @Override protected void onDraw(Canvas c) {
        Bitmap f;
        wantPicture();
        synchronized (lock) {
            takePending();
            if (queue.waiting()) postInvalidateOnAnimation();   // the next refresh has one to show as well
            f = frame;
            if (f == null) { c.drawColor(0xFF000000); return; }
            src.set(0, 0, f.getWidth(), f.getHeight());
            layoutGame(f.getWidth(), f.getHeight());
            float px = dst.height() / f.getHeight();
            drawBezels(c, px);
            c.drawBitmap(f, src, dst, pix);
        }
        drawStats(c);
        drawOsd(c);
    }

    private void drawStats(Canvas c) {
        if (showStats && host != null && host.emu != null) {
            float spx = Math.max(1, getHeight() / 240f);
            fill.setColor(0xB0000000);
            String st = host.emu.stats;
            c.drawRect(0, 0, (st.length() * 8 + 4) * spx, 12 * spx, fill);
            if (gfx != null && gfx.ready()) gfx.text(c, st, 2 * spx, 2 * spx, spx, 0xFF98F8B8);
        }
    }

    /** Short message centred near the top of the picture. */
    void showOsd(String text) { osd = text; osdUntil = System.currentTimeMillis() + 1500; postInvalidate(); }
    private void drawOsd(Canvas c) {
        if (System.currentTimeMillis() >= osdUntil || gfx == null || !gfx.ready()) return;
        float spx = Math.max(1, Math.round(getHeight() / 200f));
        String t = osd;
        float tw = (t.length() * 8 + 8) * spx, x = (getWidth() - tw) / 2f, y = dst.top + 12 * spx;
        fill.setColor(0xC0000000);
        c.drawRect(x, y, x + tw, y + 12 * spx, fill);
        gfx.text(c, t, x + 4 * spx, y + 2 * spx, spx, 0xFFF8D068);
        postInvalidateDelayed(200);
    }

    private void drawBezels(Canvas c, float px) {
        c.drawColor(0xFF000000);
        float W = getWidth(), H = getHeight();
        boolean space = dst.left > 2 * px || dst.top > 2 * px;
        if (!bezels || !space) return;
        BezelTheme th = theme;
        if (th != null && th.block != null) {
            if (shaderFor != th) {
                shader = new BitmapShader(th.block, Shader.TileMode.REPEAT, Shader.TileMode.REPEAT);
                shaderFor = th;
            }
            m.reset();
            m.setScale(px, px);
            m.postTranslate(dst.left % (16 * px), dst.top % (16 * px));
            shader.setLocalMatrix(m);
            fill.setShader(shader);
            fill.setFilterBitmap(false);
            c.drawRect(0, 0, W, H, fill);
            fill.setShader(null);
            fill.setColor(0xA0000000);
            c.drawRect(0, 0, W, H, fill);
        }
        int accent = th != null ? th.accent : 0xFFA04858;     // the stage card's maroon until the game gives a theme
        int shade = th != null ? th.shade : 0xFF561C2C;
        fill.setColor(shade);
        c.drawRect(dst.left - 4 * px, dst.top - 4 * px, dst.right + 4 * px, dst.bottom + 4 * px, fill);
        fill.setColor(accent);
        c.drawRect(dst.left - 3 * px, dst.top - 3 * px, dst.right + 3 * px, dst.bottom + 3 * px, fill);
        fill.setColor(0xFF000000);
        c.drawRect(dst.left - 1 * px, dst.top - 1 * px, dst.right + 1 * px, dst.bottom + 1 * px, fill);
        if (hud && gfx != null && gfx.ready() && dst.left > 44 * px) drawHud(c, px, accent);
    }

    /** Compact status in the side borders, used when there is no Link screen and WIDE VIEW isn't filling them: what the game's
     *  own HUD (the stage's coins) doesn't say. Left: the stage and the coin bank. Right: this stage's treasure, picture piece
     *  and clear, lit once done (WL2-RAM.md "Progress"). */
    private void drawHud(Canvas c, float px, int accent) {
        if (hudTick++ % 10 == 0) readHud();
        if (!hudInGame) return;
        float lx = dst.left / 2f, y = dst.top + 16 * px;
        gfx.text(c, hudStage, lx - hudStage.length() * 4 * px, y, px, accent);
        gfx.icon(c, 0x0B, lx - 4 * px, y + 16 * px, px, 0xFFF8C838);
        String bank = String.valueOf(hudBank);
        gfx.text(c, bank, lx - bank.length() * 4 * px, y + 28 * px, px, 0xFFF8F8F8);
        if (hudStageNo >= 50) return;
        float rx = dst.right + (getWidth() - dst.right) / 2f;
        String[] k = { "T", "P", "C" };
        boolean[] on = { hudTreasure, hudPiece, hudCleared };
        int[] col = { 0xFFF8C838, 0xFFE89080, 0xFFF0D0C0 };   // Wario's yellow, the card's pink, its parchment
        for (int i = 0; i < 3; i++) gfx.text(c, k[i], rx - 4 * px, y + i * 12 * px, px, on[i] ? col[i] : 0xFF6A3A40);
    }

    private int hudStageNo, hudBank;
    private String hudStage = "";
    private boolean hudTreasure, hudPiece, hudCleared;

    private void readHud() {
        hudInGame = Gb.inGame();
        int s = Native.peek(Gb.STAGE);
        hudStageNo = s;
        hudStage = s < 25 ? (s / 5 + 1) + "-" + (s % 5 + 1) : s < 50 ? "?" + "12354".charAt((s - 25) / 5) + "-" + (s % 5 + 1) : "TIME";
        hudBank = bcd(Native.peek(Gb.COINS)) * 10000 + bcd(Native.peek(Gb.COINS + 1)) * 100 + bcd(Native.peek(Gb.COINS + 2));
        if (s < 50) {
            hudTreasure = (Native.peek(Gb.TREASURES + s / 8) >> (s % 8) & 1) != 0 || Native.peek(0xD533) != 0;
            hudPiece = (Native.peek(0xD513 + s / 8) >> (s % 8) & 1) != 0;
            hudCleared = (Native.peek(Gb.CLEARED + s / 8) >> (s % 8) & 1) != 0;
        }
    }

    private static int bcd(int v) { return (v >> 4) * 10 + (v & 15); }

    private static String three(int v) { return v < 10 ? "00" + v : v < 100 ? "0" + v : String.valueOf(v); }
}
