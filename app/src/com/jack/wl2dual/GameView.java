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

    // SCREEN LOOK (0.24): LookView, under this view, draws the picture; this leaves its place open and draws the rest over it. Null while it's off
    private volatile LookView look;
    private volatile int lookW, lookH;
    private int lookTick;

    GameView(Context c) {
        super(c);
        pix.setFilterBitmap(false);
        pix.setDither(false);
        setBackgroundColor(0xFF000000);
    }

    /** The emulation thread's new picture: px is w x h RGB565. */
    void post(ByteBuffer px, int w, int h) {
        LookView l = look;
        if (l != null) {                    // only its size, and now and then a new drawing of what lies round it
            l.show(px, w, h);
            if (w != lookW || h != lookH || ++lookTick % 6 == 0) { lookW = w; lookH = h; postInvalidateOnAnimation(); }
            return;
        }
        synchronized (lock) { queue.put(px, w, h); }
        postInvalidateOnAnimation();
    }
    void clearFrame() {
        synchronized (lock) { frame = null; queue.clear(); lookW = lookH = 0; }
        LookView l = look;
        if (l != null) { l.look.clear(); l.requestRender(); }
        postInvalidate();
    }
    /** The screen look's view, or null for the plain drawing. The picture that's up goes along, so neither starts black in a paused game. */
    void setLook(LookView l) {
        LookView was = look;
        if (l == was) return;
        synchronized (lock) {
            if (l != null) {
                takePending();
                if (frame != null) {
                    int w = frame.getWidth(), h = frame.getHeight();
                    ByteBuffer b = ByteBuffer.allocateDirect(w * h * 2).order(java.nio.ByteOrder.nativeOrder());
                    frame.copyPixelsToBuffer(b);
                    l.look.clear(); l.look.put(b, w, h); lookW = w; lookH = h;
                } else { l.look.clear(); lookW = lookH = 0; }
                queue.clear();
            } else { queue.clear(); frame = null; was.look.last(queue); }
            look = l;
        }
        setBackgroundColor(l != null ? 0 : 0xFF000000);
        invalidate();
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
        int[] d = ScreenLook.place((int) W, (int) H, w, h, aspect.equals("stretch"), integer);      // the same sums for both ways of drawing
        dst.set(d[0], d[1], d[0] + d[2], d[1] + d[3]);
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
        if (look != null) {
            int w = lookW, h = lookH;
            if (w == 0 || h == 0) { c.drawColor(0xFF000000); return; }
            layoutGame(w, h);
            c.save();
            c.clipRect(dst, android.graphics.Region.Op.DIFFERENCE);
            drawBezels(c, dst.height() / h);
            c.restore();
            drawStats(c);
            drawOsd(c);
            drawCard(c);
            return;
        }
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
        drawCard(c);
    }

    // RetroAchievements' cards (0.14; Dual Playbook 13, Secret of Mana Dual 0.34's): an unlock, the set loaded, offline and
    // back, one at a time for CARD_MS, at the top of the picture (the game's coin counter is at its foot): a dark see-through
    // box (the menus' maroon-brown) with a thin gold edge, the heading in the card's pink, the title in Wario's yellow (two
    // lines at most), the description in white (three), in the game's capitals (Ra.plain: what the font has). RA's badge,
    // or the game's icon, at the card's left, 32 game pixels (RA's are 64), drawn smooth.
    static final long CARD_MS = 4500;
    private final java.util.ArrayDeque<String[]> cards = new java.util.ArrayDeque<String[]>();
    private String[] card;
    private long cardUntil;
    private final Paint cardEdge = new Paint();
    { cardEdge.setStyle(Paint.Style.STROKE); }
    private Bitmap cardImg;
    private final RectF cardImgAt = new RectF();
    private final Paint cardImgPaint = new Paint(Paint.FILTER_BITMAP_FLAG | Paint.ANTI_ALIAS_FLAG);

    /** Any thread. At most 8 wait; more are dropped. image: a kept picture's path (Ra.imagePath), or null. */
    void showCard(String head, String title, String desc, String image) {
        synchronized (cards) {
            if (cards.size() < 8) cards.add(new String[] { Ra.plain(head).toUpperCase(java.util.Locale.ROOT),
                    Ra.plain(title).toUpperCase(java.util.Locale.ROOT), Ra.plain(desc).toUpperCase(java.util.Locale.ROOT), image });
        }
        postInvalidate();
    }
    /** The card showing now (tests), or null. */
    String[] cardNow() { return card != null && android.os.SystemClock.uptimeMillis() < cardUntil ? card : null; }

    /** Words to lines of at most n letters (a longer word is cut), at most max lines, the last ending "..." if cut. */
    static java.util.List<String> wrapCols(String s, int n, int max) {
        java.util.List<String> out = new java.util.ArrayList<String>();
        String line = "";
        for (String w : s.trim().split(" ")) {
            if (w.isEmpty()) continue;
            while (w.length() > n) { if (!line.isEmpty()) { out.add(line); line = ""; } out.add(w.substring(0, n)); w = w.substring(n); }
            String t = line.isEmpty() ? w : line + " " + w;
            if (t.length() <= n) { line = t; continue; }
            out.add(line);
            line = w;
        }
        if (!line.isEmpty()) out.add(line);
        if (out.size() > max) {
            java.util.List<String> cut = new java.util.ArrayList<String>(out.subList(0, max));
            String last = cut.get(max - 1);
            if (last.length() + 3 > n) last = last.substring(0, Math.max(0, n - 3)).trim();
            cut.set(max - 1, last + "...");
            return cut;
        }
        return out;
    }

    private void drawCard(Canvas c) {
        long now = android.os.SystemClock.uptimeMillis();
        if (card == null || now >= cardUntil) {
            synchronized (cards) { card = cards.poll(); }
            if (cardImg != null) { cardImg.recycle(); cardImg = null; }
            if (card == null) return;
            cardUntil = now + CARD_MS;
            if (card[3] != null) {   // decoded once per card; a file that won't decode: no picture
                try { cardImg = android.graphics.BitmapFactory.decodeFile(card[3]); } catch (Throwable e) { cardImg = null; }
            }
        }
        postInvalidateDelayed(cardUntil - now + 20);   // gone (or the next one up) even while no frame comes
        if (gfx == null || !gfx.ready() || dst.height() <= 0) return;
        float px = dst.height() / 144f;                  // one game pixel
        float w = Math.min(dst.width() - 8 * px, 236 * px), pad = 5 * px, step = 9 * px;
        float img = cardImg != null ? 32 * px : 0, gap = cardImg != null ? 5 * px : 0;
        int cols = Math.max(8, (int) ((w - 2 * pad - img - gap) / (8 * px)));
        java.util.List<String> head = wrapCols(card[0], cols, 1), title = wrapCols(card[1], cols, 2), desc = wrapCols(card[2], cols, 3);
        float th = (head.size() + title.size() + desc.size()) * step - px;
        float h = 2 * pad + Math.max(th, img);
        float left = (dst.left + dst.right) / 2f - w / 2f, top = dst.top + 4 * px;
        fill.setColor(0xE02E1D22);
        c.drawRect(left, top, left + w, top + h, fill);
        cardEdge.setColor(0xFFF8C838);
        cardEdge.setStrokeWidth(Math.max(1f, px));
        c.drawRect(left + px / 2, top + px / 2, left + w - px / 2, top + h - px / 2, cardEdge);
        if (cardImg != null) {
            cardImgAt.set(left + pad, top + pad, left + pad + img, top + pad + img);
            c.drawBitmap(cardImg, null, cardImgAt, cardImgPaint);
        }
        float x = left + pad + img + gap, y = top + pad;
        for (String s : head) { gfx.text(c, s, x, y, px, 0xFFE89080); y += step; }
        for (String s : title) { gfx.text(c, s, x, y, px, 0xFFF8C838); y += step; }
        for (String s : desc) { gfx.text(c, s, x, y, px, 0xFFF8F8F0); y += step; }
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
