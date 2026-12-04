"""MainActivity: the font and title picture from the first-start capture (card.bin, title.bin)."""
P = '/home/claude/wl2-dual/app/src/com/jack/wl2dual/MainActivity.java'
s = open(P).read().replace('\r\n', '\n')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (s.count(a), a[:90])
    s = s.replace(a, b)


rep('''        @JavascriptInterface public String font() { return gfx.ready() ? Base64.encodeToString(gfx.tiles, Gb.FONT_BASE, 0x800, Base64.NO_WRAP) : ""; }''',
    '''        @JavascriptInterface public String font() { return gfx.ready() ? Base64.encodeToString(gfx.tiles, 0, 0x800, Base64.NO_WRAP) : ""; }
        /** The title screen as the game drew it on first start (title.bin: 160 x 144 RGB565), base64; "" before the capture. */
        @JavascriptInterface public String title() { return titleB64(); }''', 2)
rep('''        binds.load(prefs.getString("keyBinds", ""));
        gfx.load(romFile);''', '''        binds.load(prefs.getString("keyBinds", ""));
        gfx.load(romFile);
        if (assetsReady()) gfx.loadFont(new File(assetDir, "card.bin"));''')
rep('''    boolean assetsReady() {
        return romFile.exists() && new File(assetDir, "title.wav").exists() && assetKey().equals(prefs.getString("assetKey", ""));
    }''', '''    boolean assetsReady() {
        return romFile.exists() && new File(assetDir, "title.wav").exists() && new File(assetDir, "title.bin").exists()
                && new File(assetDir, "card.bin").exists() && assetKey().equals(prefs.getString("assetKey", ""));
    }

    String titleB64() {
        byte[] b = RomGfx.read(new File(assetDir, "title.bin"));
        return b != null && b.length == 160 * 144 * 2 ? Base64.encodeToString(b, Base64.NO_WRAP) : "";
    }''')
rep('''                if (r == 0) prefs.edit().putString("assetKey", key).apply();
                extracting = false;''', '''                if (r == 0) prefs.edit().putString("assetKey", key).apply();
                if (r == 0) gfx.loadFont(new File(assetDir, "card.bin"));
                extracting = false;''')
rep('''    /** Powers the game on with no one watching (native/extract.c) and records the title theme for the launcher.
     *  Nothing from the game ships in the APK; this is the player's own ROM, run once. Never touches the player's
     *  save RAM. 0.28: the menu-art snapshots (0.2-0.27) are no longer taken. */''',
    '''    /** Powers the game on with no one watching (native/extract.c): the title theme and title screen for the launcher, and
     *  the Chapter 1 card's font and frame for the menus. Nothing from the game ships in the APK; this is the player's own
     *  ROM, run once. Never touches the player's save RAM. */''')
rep('''    /** What the extracted title theme depends on: the ROM. */''', '''    /** What the capture depends on: the ROM. */''')
open(P, 'w', newline='\n').write(s)
print('ok')
