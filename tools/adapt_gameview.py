"""GameView's border HUD for Wario Land II: what the game's own HUD doesn't show (it shows the stage's coins). Left: the stage
number and the coin bank; right: this stage's treasure, picture piece and clear (lit when done)."""
P = '/home/claude/wl2-dual/app/src/com/jack/wl2dual/GameView.java'
s = open(P).read().replace('\r\n', '\n')
a = s[s.index('    /** Compact status in the side borders, used when there is no Link screen. */'):s.index('    private static String three(int v)')]
b = '''    /** Compact status in the side borders, used when there is no Link screen and WIDE VIEW isn't filling them: what the game's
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
        int[] col = { 0xFFF8C838, 0xFF70D8F8, 0xFF80E070 };
        for (int i = 0; i < 3; i++) gfx.text(c, k[i], rx - 4 * px, y + i * 12 * px, px, on[i] ? col[i] : 0xFF5A4A6E);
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

'''
s = s.replace(a, b)
s = s.replace('''    private int hudHearts, hudMax, hudGems, hudLives;
    private boolean hudInGame;
    String hudArea = "", hudClock = "";''', '''    private boolean hudInGame;''')
open(P, 'w', newline='\n').write(s)
print('GameView HUD adapted')
