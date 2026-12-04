"""One-time adaptation of MainActivity.java from Shantae Dual 0.60 to Wario Land 2 Dual 0.1. Every replacement must match
exactly once, or nothing is written."""
import os, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(R, 'app/src/com/jack/wl2dual/MainActivity.java')
s = open(P, encoding='utf-8').read()
n = 0


def rep(a, b, count=1):
    global s, n
    c = s.count(a)
    if c != count:
        sys.exit('expected %d, found %d: %r' % (count, c, a[:120]))
    s = s.replace(a, b)
    n += 1


def cut(start, end):
    """Remove from the line holding start up to and including the line holding end."""
    global s, n
    i = s.find(start)
    if i < 0 or s.count(start) != 1:
        sys.exit('cut start: %r' % start[:80])
    i = s.rfind('\n', 0, i) + 1
    j = s.find(end, i)
    if j < 0:
        sys.exit('cut end: %r' % end[:80])
    j = s.find('\n', j + len(end) - 1) + 1      # to the end of the end marker's last line
    s = s[:i] + s[j:]
    n += 1


rep('''    static final String VERSION = "0.60";
    static final String ALPHA = "0.1-alpha";   // the recomp build's own number (tools/build_recomp_apk.sh)
    static String version() { return Native.backend() == 1 ? ALPHA : VERSION; }''',
    '''    static final String VERSION = "0.1";
    static String version() { return VERSION; }''')
rep('static final int ASSET_VERSION = 3;   // 0.28: the title theme only (menu-art snapshots gone); re-records once, clearing old files',
    'static final int ASSET_VERSION = 1;   // the title theme (native/extract.c)')
rep('''    WebView v3d;                // playtest 3D view (assets/view3d), made the first time it is switched on
    volatile boolean v3dOn;
    volatile String frame3d = "";
''', '')
rep('getSharedPreferences("shantaedual", MODE_PRIVATE)', 'getSharedPreferences("wl2dual", MODE_PRIVATE)')
rep('new File(getFilesDir(), "shantae.srm")', 'new File(getFilesDir(), "wl2.srm")')
rep('devUsed = codeHearts || codeGems;', 'devUsed = codeCoins;')
rep('''        loadCodes();
        apply3d();
''', '''        loadCodes();
''')
cut('    /** PLAYTEST CODES > 3D VIEW: a transparent WebView between the game picture and the touch pad.', '''            if (on) v3d.onResume(); else v3d.onPause();
        }
    }''')
rep('''    /** Core options from settings. GBA MODE and the colour setting go to Gambatte; GBA MODE needs a restart. */
    void applyCoreOptions() {
        Native.setOption("gambatte_gb_hwmode", prefs.getBoolean("gbaMode", true) ? "GBA" : "GBC");
        Native.setOption("gambatte_gbc_color_correction", prefs.getString("color", "lcd").equals("lcd") ? "GBC only" : "disabled");
        // ALL SPRITES (0.17): draw sprites past the hardware's 10 per line (gambatte-dual.patch, ppu.cpp)
        Native.setOption("dual_sprite_limit", prefs.getBoolean("allSprites", true) ? "off" : "on");
        if (Native.backend() == 1) {                     // the recomp's changes to the game, on as upstream has them (menu: RECOMP)
            for (String k : RC_TOGGLES) Native.setOption("recomp_" + k, prefs.getBoolean("rc_" + k, true) ? "1" : "0");
            Native.setOption("recomp_whip", prefs.getString("rc_whip", "1"));
            Native.setOption("recomp_text_speed", prefs.getString("rc_text_speed", "10"));
        }
    }
    static final String[] RC_TOGGLES = { "input_lag", "smooth_moves", "air_speed", "fast_crawl", "smooth_forms", "easy_dance", "quick_steps", "safe_transform" };
''', '''    /** Core options from settings: a Game Boy Color, the colour setting, ALL SPRITES. */
    void applyCoreOptions() {
        Native.setOption("gambatte_gb_hwmode", "GBC");
        Native.setOption("gambatte_gbc_color_correction", prefs.getString("color", "lcd").equals("lcd") ? "GBC only" : "disabled");
        // ALL SPRITES: draw sprites past the hardware's 10 per line (gambatte-dual.patch, ppu.cpp)
        Native.setOption("dual_sprite_limit", prefs.getBoolean("allSprites", true) ? "off" : "on");
    }
''')
rep('''    volatile boolean codeHearts, codeGems, devUsed;

    /** Runs on the emulation thread after every frame while an always-on code is enabled. */
    void applyCodes() {
        if (!Gb.inGame()) return;
        if (codeHearts) Native.poke(Gb.HEARTS, Native.peek(Gb.MAX_HEARTS));
        if (codeGems && Gb.gems() < 999) { Native.poke(Gb.GEMS, 999 & 255); Native.poke(Gb.GEMS + 1, 999 >> 8); }
    }

    void loadCodes() {
        boolean unlocked = prefs.getBoolean("devUnlock", false);
        codeHearts = unlocked && prefs.getBoolean("codeHearts", false);
        codeGems = unlocked && prefs.getBoolean("codeGems", false);
        if (codeHearts || codeGems) devUsed = true;
    }''', '''    volatile boolean codeCoins, devUsed;

    /** Runs on the emulation thread after every frame while an always-on code is enabled: the stage's coin count held at 999
     *  (WL2-RAM.md "Coins": three BCD digits at D50E/D50F, 0999). */
    void applyCodes() {
        if (!Gb.inGame()) return;
        if (codeCoins) { Native.poke(0xD50E, 0x09); Native.poke(0xD50F, 0x99); }
    }

    void loadCodes() {
        boolean unlocked = prefs.getBoolean("devUnlock", false);
        codeCoins = unlocked && prefs.getBoolean("codeCoins", false);
        if (codeCoins) devUsed = true;
    }''')
cut('        if (what.startsWith("warp:")) {                     // dev room warp: the game\'s own map-start dispatcher',
    '''        evalLink("window.onDev&&onDev()");
        return msg[0];''')
rep('''        devUsed = true;
        final String[] msg = { "DONE" };
    }''', '''        devUsed = true;
        final String[] msg = { "DONE" };
        if (what.startsWith("warp:")) {                     // the game's own stage select: its stage number, then A (WL2-RAM.md "Warps")
            final int stage = Integer.parseInt(what.substring(5), 16);
            emu.call(new Runnable() { public void run() {
                if (Native.peek(Gb.STATE) != 1 || stage < 0 || stage > 0x32) { msg[0] = "OPEN THE STAGE SELECT FIRST"; return; }
                Native.poke(Gb.STAGE, stage);
                warpPress = 8;                              // A for 8 frames, from the frame loop
                msg[0] = "WARPING";
            } }, 1000);
            evalLink("window.onDev&&onDev()");
            return msg[0];
        }
        emu.call(new Runnable() { public void run() {
            switch (what) {
                case "unlock":      // every stage open on the stage select
                    for (int i = 0; i < 7; i++) Native.poke(Gb.UNLOCKED + i, i < 6 ? 0xFF : 0x07);
                    msg[0] = "ALL STAGES OPEN"; break;
                case "coins":       // the bank to 99,999 coins (five BCD digits)
                    Native.poke(Gb.COINS, 0x09); Native.poke(Gb.COINS + 1, 0x99); Native.poke(Gb.COINS + 2, 0x99);
                    msg[0] = "99999 COINS"; break;
            }
        } }, 1000);
        evalLink("window.onDev&&onDev()");
        return msg[0];
    }
    volatile int warpPress;''')
rep('''                o.put("version", version());
                o.put("recomp", Native.backend() == 1);''', '''                o.put("version", version());''')
rep('''                for (String k : RC_TOGGLES) s.put("rc_" + k, prefs.getBoolean("rc_" + k, true));
                s.put("rc_whip", prefs.getString("rc_whip", "1"));
                s.put("rc_text_speed", prefs.getString("rc_text_speed", "10"));
''', '')
rep('''                s.put("gbaMode", prefs.getBoolean("gbaMode", true));
''', '')
rep('''                s.put("codeHearts", prefs.getBoolean("codeHearts", false));
                s.put("codeGems", prefs.getBoolean("codeGems", false));
                s.put("view3d", prefs.getBoolean("view3d", false));
                s.put("cam3d", prefs.getString("cam3d", "FLAT"));
''', '''                s.put("codeCoins", prefs.getBoolean("codeCoins", false));
''')
rep('''                if (k.equals("color") || k.equals("gbaMode") || k.equals("allSprites") || k.startsWith("rc_")) applyCoreOptions();
                if ((k.equals("color") || k.equals("gbaMode")) && !started) ensureAssets();''',
    '''                if (k.equals("color") || k.equals("allSprites")) applyCoreOptions();
                if (k.equals("color") && !started) ensureAssets();''')
cut('        /** Plays an input sequence ("bits:frames,bits:frames,...", libretro joypad bits) on top of the player\'s input. */',
    '''            } }, 500);
            return ok[0];
        }''')
cut('    /** Bridge for the 3D view (assets/view3d). */', '''        @JavascriptInterface public void setCam(String name) { prefs.edit().putString("cam3d", name).apply(); }
    }''')
rep('''        private final byte[] video = new byte[Native.VIDEO_LEN], video3d = new byte[Native.VIDEO_LEN];
        private int seq3d;''', '''        private final byte[] video = new byte[Native.VIDEO_LEN];''')
cut('        /** Scripted input from the Link page (tap-to-dance): pairs of {bits, frames}. */', '        private boolean comboHeld, selHeld;')
rep('''        private long frame;
        private int lastArea''', '''        private boolean comboHeld;
        private long frame;
        private int lastArea''')
cut('        /** A dance from the page. Queued on this thread between frames, so DanceBeat can join a beat the player\'s own Select started',
    '''            inputCur[1]--;
            return inputCur[0];
        }''')
rep('''                    int held = keyBits | axisBits | pad.bits;
                    // SELECT alone starts a dance in play: the Link screen pops its dance list up (0.15)
                    boolean sel = (held & Gb.SELECT) != 0 && (held & Gb.START) == 0;
                    boolean selPress = sel && !selHeld && Native.peek(Gb.GAME_STATE) == 2;
                    if (selPress) evalLink("window.onSelect&&onSelect()");
                    selHeld = sel;
''', '''                    int held = keyBits | axisBits | pad.bits;
''')
rep('''                    if (beat.on()) beat.check(held | turbo, where());     // she moved or pressed something: the beat is over
                    if (selPress && !comboHeld) beat.select(frame, where(), cel());
                    int rr = Native.runFrame(held | turbo | scripted(), px);
                    if (codeHearts || codeGems) applyCodes();''', '''                    if (warpPress > 0) { warpPress--; held = Gb.A; }   // a playtest warp: A on the stage select
                    int rr = Native.runFrame(held | turbo, px);
                    if (codeCoins) applyCodes();''')
rep('''                if (r != 0) publish(r >> 16, r & 0xFFFF);
                if (v3dOn && r != 0) feed3d();''', '''                if (r != 0) publish(r >> 16, r & 0xFFFF);''')
cut('        /** The 3D view\'s frame: room/camera/Shantae RAM (view3d.js poll()) and the video snapshot, taken as the picture',
    '''            frame3d = (++seq3d) + "|" + Native.mem("C9E9:22,FFDF:1,CB43:4,C39D:1") + "|" + Base64.encodeToString(video3d, Base64.NO_WRAP);
        }''')
rep('if (!Gb.isShantae(gfx.rom)) return;', 'if (!Gb.isWl2(gfx.rom)) return;')
rep('''    /** Key for border themes: map/area plus day/night. */
    int areaKey() { return Gb.area() * 2 + (Gb.night() ? 1 : 0); }''', '''    /** Key for border themes: the stage and its section. */
    int areaKey() { return Gb.area(); }''')
open(P, 'w', encoding='utf-8', newline='\n').write(s)
print('MainActivity adapted,', n, 'edits')
