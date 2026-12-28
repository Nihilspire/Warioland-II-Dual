package com.jack.wl2dual;

import android.app.Activity;
import android.app.Presentation;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.graphics.Rect;
import android.hardware.display.DisplayManager;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Base64;
import android.view.Display;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.zip.CRC32;

public class MainActivity extends Activity {
    static final String VERSION = "0.25";
    static String version() { return VERSION; }
    static final int PICK_ROM = 1;

    SharedPreferences prefs;
    File romFile, stateDir, assetDir, sramFile;
    static final int ASSET_VERSION = 1;   // the title theme (native/extract.c)
    volatile boolean extracting;
    android.media.MediaPlayer titleMusic;
    boolean titleMusicWanted;
    final RomGfx gfx = new RomGfx();
    final Handler ui = new Handler(Looper.getMainLooper());

    DualLayout root;
    FrameLayout gamePane, linkPane;
    GameView game;
    LookView look;               // SCREEN LOOK (0.24): made the first time one is on
    private boolean lookFailed;
    TouchPadView pad;
    WebView menu, link;
    Presentation presentation;
    DisplayManager displays;

    Emu emu;
    volatile boolean started; // a game session exists (launcher closed at least once)
    boolean menuOpen = true;
    boolean linkOverlay;
    volatile int keyBits, axisBits, specialBits;
    volatile boolean ffOn;      // 0.26: fast-forward toggled by the Link screen's FF button (the FAST key still works held)
    int rebindTarget = -1, swallowUp = -1;
    boolean usingPad;
    final Binds binds = new Binds();

    // ------------------------------------------------------------------ lifecycle

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON | WindowManager.LayoutParams.FLAG_FULLSCREEN);
        prefs = getSharedPreferences("wl2dual", MODE_PRIVATE);
        // 0.17: what went wrong last run. A trail of this run's steps; a Java or native crash writes its own file
        final boolean freshRun = CrashReport.begin(new File(getFilesDir(), "crash"), "start: Wario Land 2 Dual " + VERSION
                + ", pid " + android.os.Process.myPid() + ", Android " + Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT
                + "), " + Build.MANUFACTURER + " " + Build.MODEL);
        if (freshRun) CrashReport.installJavaHandler();
        romFile = new File(getFilesDir(), "rom.gbc");
        assetDir = new File(getFilesDir(), "gameassets");
        assetDir.mkdirs();
        sramFile = new File(getFilesDir(), "wl2.srm");
        File ext = getExternalFilesDir("states");
        stateDir = ext != null ? ext : new File(getFilesDir(), "states");
        stateDir.mkdirs();
        binds.load(prefs.getString("keyBinds", ""));
        gfx.load(romFile);
        if (assetsReady()) gfx.loadFont(new File(assetDir, "card.bin"));

        CrashReport.step("loading the native library");
        Native.crashInstall(CrashReport.nativeFile.getAbsolutePath());
        Native.init(getFilesDir().getAbsolutePath(), getFilesDir().getAbsolutePath());
        CrashReport.step("core started");
        applyCoreOptions();
        Native.setOverclock(prefs.getBoolean("overclock", true));
        // RetroAchievements, softcore only, off until the player turns it on (0.14)
        ra = new Ra(raCore, raStore, raUi, "WL2Dual/" + VERSION + " (Android " + Build.VERSION.RELEASE + ")");
        ra.images(new File(getFilesDir(), "ra-badges"), Ra.IMAGE_BASE);   // RA's badges and the game's icon, kept
        ra.start();
        ui.post(raTick);

        root = new DualLayout(this);
        gamePane = new FrameLayout(this);
        linkPane = new FrameLayout(this);
        linkPane.setBackgroundColor(0xFF000000);
        game = new GameView(this);
        game.gfx = gfx;
        game.host = this;
        game.setFocusable(true);
        game.setFocusableInTouchMode(true);
        noFocusFrame(game);
        pad = new TouchPadView(this);
        pad.gfx = gfx;
        pad.listener = new TouchPadView.Listener() { public void onMenu() { openMenu(); } };
        menu = web("file:///android_asset/menu/index.html", new Host(), "Host");
        link = web("file:///android_asset/link/index.html", new LinkBridge(), "Native");
        gamePane.addView(game, new FrameLayout.LayoutParams(-1, -1));
        gamePane.addView(pad, new FrameLayout.LayoutParams(-1, -1));
        gamePane.addView(menu, new FrameLayout.LayoutParams(-1, -1));
        linkPane.addView(link, new FrameLayout.LayoutParams(-1, -1));
        panelArrow = new PanelArrow(this);
        noFocusFrame(panelArrow);
        panelArrow.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { setPanel(!panelOpen, true); } });
        root.addView(gamePane);
        root.addView(linkPane);
        root.addView(panelArrow);
        setContentView(root);
        applySettings();

        displays = (DisplayManager) getSystemService(Context.DISPLAY_SERVICE);
        displays.registerDisplayListener(new DisplayManager.DisplayListener() {
            public void onDisplayAdded(int id) { CrashReport.step("display " + id + " added"); updatePresentation(); }
            public void onDisplayRemoved(int id) { CrashReport.step("display " + id + " removed"); updatePresentation(); }
            public void onDisplayChanged(int id) { root.requestLayout(); }
        }, ui);
        updatePresentation();

        emu = new Emu();
        emu.start();
        CrashReport.step("launcher ready: layout " + prefs.getString("layout", "second") + ", "
                + Native.backend() + " core, " + (displays.getDisplays().length) + " display(s)");
        if (prefs.getBoolean("skipLauncher", false) && romFile.exists() && new File(stateDir, "auto.st").exists())
            ui.post(new Runnable() { public void run() { startGame(true); } });     // menu art waits for the launcher
        else ensureAssets();
        if (freshRun) checkLastRun();
    }

    // ------------------------------------------------------------------ what went wrong last run (0.17)
    static final int PICK_REPORT_DIR = 2;
    CrashReport.Report lastReport;

    /** Off the UI thread: the last run's report, if it ended badly; then saved beside the ROM or the player asked. */
    void checkLastRun() {
        new Thread(new Runnable() { public void run() {
            final CrashReport.Report r;
            try { r = CrashCollect.run(MainActivity.this, prefs, romFile); }
            catch (Throwable t) { CrashReport.step("the last run's report failed", t); return; }
            if (r == null) return;
            CrashReport.step("last run's report: " + r.fileName + " (" + r.headline + ")");
            ui.postDelayed(new Runnable() { public void run() { onCrashReport(r); } }, 700);
        } }, "crash-report").start();
    }

    void onCrashReport(CrashReport.Report r) {
        if (isFinishing()) return;
        lastReport = r;
        Uri tree = reportTree();
        if (tree != null) {
            String err = saveBesideRom(tree, r);
            if (err == null) { evalMenu("window.toast&&toast('CRASH REPORT SAVED BY THE ROM')"); return; }
            CrashReport.step("report not saved beside the ROM: " + err);
        }
        showCrashDialog(r);
    }

    void showCrashDialog(final CrashReport.Report r) {
        String where = r.saved != null ? "Android/data/" + getPackageName() + "/files/reports" : "the app's own storage";
        try {
            android.app.AlertDialog d = new android.app.AlertDialog.Builder(this, android.R.style.Theme_DeviceDefault_Dialog_Alert)
                    .setTitle("Wario Land 2 Dual closed unexpectedly")
                    .setMessage("Last time, the app stopped: " + r.headline + ".\n\nA report of what went wrong is saved in "
                            + where + ".\n\nSave a copy next to your ROM, where it's easy to find and send? Pick the folder "
                            + "your ROM is in; later reports will go there by themselves.")
                    .setPositiveButton("Save next to ROM", new android.content.DialogInterface.OnClickListener() {
                        public void onClick(android.content.DialogInterface di, int w) { pickReportFolder(); }
                    })
                    .setNegativeButton("Not now", null)
                    .create();
            d.setOnDismissListener(new android.content.DialogInterface.OnDismissListener() {
                public void onDismiss(android.content.DialogInterface di) { immersive(); if (menuOpen) menu.requestFocus(); else game.requestFocus(); }
            });
            d.show();
        } catch (Exception e) { CrashReport.step("crash dialog not shown", e); }
    }

    void pickReportFolder() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
        String rom = prefs.getString("romUri", null);
        if (rom != null && Build.VERSION.SDK_INT >= 26) i.putExtra(android.provider.DocumentsContract.EXTRA_INITIAL_URI, Uri.parse(rom));
        try { startActivityForResult(i, PICK_REPORT_DIR); }
        catch (Exception e) {
            CrashReport.step("no folder picker", e);
            evalMenu("window.toast&&toast('NO FOLDER PICKER ON THIS DEVICE')");
        }
    }

    /** The folder the player picked for reports, while the app may still write there. */
    Uri reportTree() {
        String s = prefs.getString("reportTree", null);
        if (s == null) return null;
        Uri u = Uri.parse(s);
        for (android.content.UriPermission p : getContentResolver().getPersistedUriPermissions())
            if (p.getUri().equals(u) && p.isWritePermission()) return u;
        prefs.edit().remove("reportTree").apply();
        return null;
    }

    /** Null when written. */
    String saveBesideRom(Uri tree, CrashReport.Report r) {
        try {
            android.content.ContentResolver cr = getContentResolver();
            Uri dir = android.provider.DocumentsContract.buildDocumentUriUsingTree(tree, android.provider.DocumentsContract.getTreeDocumentId(tree));
            Uri f = android.provider.DocumentsContract.createDocument(cr, dir, "text/plain", r.fileName);
            if (f == null) return "the folder refused a new file";
            OutputStream o = cr.openOutputStream(f);
            if (o == null) return "the new file can't be written";
            o.write(r.text.getBytes("UTF-8"));
            o.close();
            CrashReport.step("report saved beside the ROM");
            return null;
        } catch (Exception e) { return e.toString(); }
    }

    /** Android frames the view that gets key focus while it isn't in touch mode (this theme: a thin green line), and the frame stays until the
     *  focus moves on. The game keeps the focus for good, so the line stayed round the whole screen until the app was restarted. */
    private static void noFocusFrame(View v) {
        if (Build.VERSION.SDK_INT >= 26) v.setDefaultFocusHighlightEnabled(false);
    }

    private WebView web(String url, Object bridge, String name) {
        WebView w = new WebView(this);
        WebSettings s = w.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        w.setBackgroundColor(0xFF000000);
        w.setWebViewClient(new WebViewClient());
        w.setWebChromeClient(new WebChromeClient() {
            int errs;
            @Override public boolean onConsoleMessage(android.webkit.ConsoleMessage m) {      // 0.17: page errors in the trail
                if (m.messageLevel() == android.webkit.ConsoleMessage.MessageLevel.ERROR && errs++ < 30)
                    CrashReport.step("page error: " + m.message() + " (" + m.sourceId() + ":" + m.lineNumber() + ")");
                return false;
            }
        });
        w.setVerticalScrollBarEnabled(false);
        w.setFocusable(false);                    // controller focus lock: taps never move key focus here
        w.setFocusableInTouchMode(false);
        noFocusFrame(w);
        w.setHorizontalScrollBarEnabled(false);
        w.addJavascriptInterface(bridge, name);
        w.loadUrl(url);
        return w;
    }

    @Override protected void onResume() {
        super.onResume();
        if (look != null) look.onResume();
        CrashReport.step(CrashReport.FG);
        resumed = true;
        immersive();
        if (started && !menuOpen) emu.setPaused(false);
        if (menuOpen && !started) evalMenu("window.musicStart&&musicStart()");
        if (!started && !extracting && !assetsReady()) ensureAssets();
    }

    @Override protected void onPause() {
        super.onPause();
        if (look != null) look.onPause();
        CrashReport.step(CrashReport.BG);
        resumed = false;
        emu.setPaused(true);
        evalMenu("window.musicStop&&musicStop()");
        if (started) emu.call(new Runnable() { public void run() { saveSlot("auto"); saveSram(true); } }, 1500);
        playTitleMusic(false);
    }

    @Override protected void onDestroy() {
        CrashReport.step(CrashReport.CLOSED);
        if (presentation != null) presentation.dismiss();
        if (titleMusic != null) { titleMusic.release(); titleMusic = null; }
        emu.quit();
        super.onDestroy();
    }

    @Override public void onWindowFocusChanged(boolean f) {
        super.onWindowFocusChanged(f);
        if (f) { immersive(); (menuOpen ? menu : game).requestFocus(); }
    }

    @Override public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        root.requestLayout();
        evalLink("window.onLayout&&onLayout()");
    }

    private void immersive() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    // ------------------------------------------------------------------ game control

    void startGame(final boolean cont) {
        CrashReport.step((cont ? "CONTINUE" : "START") + " pressed" + (!romFile.exists() ? " (no ROM)" : extracting ? " (still capturing)" : ""));
        if (!romFile.exists() || extracting) return;
        if (importing) { toastMenu("CHECKING THE SAVE"); return; }     // 0.20: the check boot has the core
        playTitleMusic(false);
        emu.call(new Runnable() { public void run() {
            CrashReport.step("loading the ROM");
            int lr = Native.load(romFile.getAbsolutePath());
            CrashReport.step("ROM loaded: " + (lr == 0 ? "ok" : "FAILED " + lr));
            if (lr != 0) return;
            int sr = Native.sramLoad(sramFile.getAbsolutePath());          // the game's own battery save
            CrashReport.step("battery save: " + sr);
            emu.newSession();
            devUsed = codeCoins;
            File auto = new File(stateDir, "auto.st");
            if (cont && auto.exists()) CrashReport.step("CONTINUE's state loaded: " + Native.stateLoad(auto.getAbsolutePath()));
        } }, 4000);
        // RetroAchievements (0.14): the set for this ROM (fresh: no state, so the counts start again; a state brings
        // back its own as it loads, gbjni.c "<state>.ra")
        CrashReport.step("RetroAchievements " + (ra.on() ? "on" : "off"));
        ra.gameStart(romFile.getAbsolutePath(), romKey(), !(cont && new File(stateDir, "auto.st").exists()), "");
        started = true;
        closeMenu();
        evalLink("window.onSession&&onSession()");
        CrashReport.step("game running, waiting for its first picture");
    }

    void openMenu() {
        if (menuOpen) return;
        CrashReport.step("pause menu opened");
        setPanel(false, false);     // the panel is above the menu
        emu.setPaused(true);
        menuOpen = true;
        syncPanel();
        menu.setVisibility(View.VISIBLE);
        menu.requestFocus();
        evalMenu("window.show&&show('pause')");
    }

    void closeMenu() {
        CrashReport.step("menu closed");
        menuOpen = false;
        menu.setVisibility(View.GONE);
        evalMenu("window.musicStop&&musicStop()");
        game.requestFocus();
        if (started) { emu.setPaused(false); ra.resumed(); }
        syncPanel();
    }

    // ------------------------------------------------------------------ SINGLE SCREEN (0.42, after Xenogears Dual's panel)
    // The game fills the window and WIDE VIEW fills its sides. Link's page sits just past the right edge, still running, so its map and
    // bestiary keep up; the arrow slides it in over the game. The game keeps running under it, and its controller input stays with the game.
    PanelArrow panelArrow;
    boolean panelOpen;
    private float panelT;                       // 0 shut .. 1 open
    private android.animation.ValueAnimator panelAnim;

    boolean singleScreen() { return prefs.getString("layout", "second").equals("single"); }

    /** 0.21: the panel is the small signed-card box (link.js setCompact), not the full panel. */
    volatile boolean panelCompact;

    void setPanelCompact(boolean on) {
        if (panelCompact == on) return;
        panelCompact = on && singleScreen();
        CrashReport.step("report card " + (panelCompact ? "small (signed)" : "full size"));
        root.requestLayout();
    }

    void setPanel(boolean open, boolean animate) {
        if (open && (!singleScreen() || !started || menuOpen)) return;
        if (!open && panelCompact) {               // shutting the small card's panel shuts the card
            panelCompact = false;
            root.requestLayout();
            evalLink("window.onPanelShut&&onPanelShut()");
        }
        panelOpen = open;
        setHud();
        if (panelAnim != null) { panelAnim.cancel(); panelAnim = null; }
        if (!animate) { panelT = open ? 1 : 0; syncPanel(); return; }
        panelAnim = android.animation.ValueAnimator.ofFloat(panelT, open ? 1 : 0);
        panelAnim.setDuration(260);
        panelAnim.setInterpolator(new android.view.animation.DecelerateInterpolator());
        panelAnim.addUpdateListener(new android.animation.ValueAnimator.AnimatorUpdateListener() {
            public void onAnimationUpdate(android.animation.ValueAnimator a) { panelT = (Float) a.getAnimatedValue(); syncPanel(); }
        });
        panelAnim.start();
    }

    /** Puts the panel and arrow where panelT says, and shows the arrow only in play. */
    void syncPanel() {
        if (panelArrow == null || root == null) return;
        if (!singleScreen()) {
            panelOpen = false; panelT = 0;
            linkPane.setTranslationX(0); panelArrow.setTranslationX(0);
            if (panelArrow.getVisibility() != View.GONE) panelArrow.setVisibility(View.GONE);
            return;
        }
        int pw = root.panelW;
        linkPane.setTranslationX(pw * (1 - panelT));
        panelArrow.setTranslationX(-pw * panelT);
        panelArrow.setOpen(panelT);
        int vis = started && !menuOpen ? View.VISIBLE : View.GONE;
        if (panelArrow.getVisibility() != vis) panelArrow.setVisibility(vis);
    }

    void quitToLauncher() {
        boolean was = started;
        CrashReport.step("quit to the launcher");
        started = false;          // stop frames and RAM reads first, then save and unload between frames
        ra.gameOver();
        setPanel(false, false);
        if (was) emu.call(new Runnable() { public void run() { saveSlot("auto"); saveSram(true); Native.unload(); } }, 3000);
        game.clearFrame();
        game.invalidate();
        evalMenu("window.show&&show('launcher')");
        ensureAssets();                                  // after a GBA mode / colour change made while playing
    }

    /** Runs on the emulation thread. The picture is the game's last frame (never the menu or the Link page: those aren't in
     *  the core's picture), written beside the state under the same name. 0.60 (Dual Playbook 12-save-states.md): if none can
     *  be made the save still stands and an old picture goes, so the card shows the dimmed logo instead of another moment. */
    boolean saveSlot(String name) {
        int r = Native.stateSave(new File(stateDir, name + ".st").getAbsolutePath());
        Bitmap f = emu.lastFrame();
        File png = new File(stateDir, name + ".png");
        if (r == 0) {
            boolean wrote = false;
            if (f != null) {
                try {
                    FileOutputStream o = new FileOutputStream(png);
                    wrote = f.compress(Bitmap.CompressFormat.PNG, 100, o);
                    o.close();
                } catch (Exception ignored) {}
            }
            if (!wrote) png.delete();
        }
        return r == 0;
    }

    /** Slot screenshot as a data: URL for the menu and the Link screen ("" when there is none). */
    String slotThumb(int slot) {
        File f = new File(stateDir, "slot" + slot + ".png");
        if (!f.exists()) return "";
        try {
            byte[] b = new byte[(int) f.length()];
            InputStream in = new java.io.FileInputStream(f); int n = 0; while (n < b.length) n += in.read(b, n, b.length - n); in.close();
            return "data:image/png;base64," + Base64.encodeToString(b, Base64.NO_WRAP);
        } catch (Exception e) { return ""; }
    }

    void applySettings() {
        game.aspect = prefs.getString("aspect", "square");
        game.bezels = prefs.getBoolean("bezels", true);
        game.wideOn = prefs.getBoolean("wideView", true);
        wakeEdge = game.wideOn && prefs.getBoolean("wakeEdge", true);
        game.viewRows = parseInt(prefs.getString("viewRows", "144"), 144);
        game.integer = prefs.getBoolean("integer", false);
        game.showStats = prefs.getBoolean("stats", false);
        loadCodes();
        pad.opacity = prefs.getInt("padOpacity", 70);
        updatePadVisibility();
        applyLook();
        root.requestLayout();
        game.invalidate();
    }

    /** SCREEN LOOK (0.24, Dual Playbook 05): "off", "lcd", "crt" (curved) or "crtflat", over the game, the menus and the Link screen together. The
     *  pages' is in assets/link/screen.js. Off, the game is drawn as it always was; a device that can't draw a look gets that too. */
    String screenSet() { return prefs.getString("screen", "off"); }
    private void applyLook() {
        int kind = lookFailed ? 0 : ScreenLook.kindOf(screenSet());
        if (kind != 0 && look == null) {
            try {
                look = new LookView(this, new Runnable() { public void run() { lookFailed = true; applyLook(); } });
                gamePane.addView(look, 0, new FrameLayout.LayoutParams(-1, -1));
            } catch (RuntimeException e) { look = null; lookFailed = true; return; }
        }
        if (look == null) return;
        look.look.kind = kind;
        look.look.stretch = game.aspect.equals("stretch");
        look.look.integer = game.integer;
        game.setLook(kind != 0 ? look : null);
        int v = kind != 0 ? View.VISIBLE : View.GONE;
        if (look.getVisibility() != v) look.setVisibility(v);
        if (kind != 0) look.requestRender();
    }


    void updatePadVisibility() {
        String mode = prefs.getString("touch", "auto");
        boolean show = mode.equals("on") || (mode.equals("auto") && !usingPad);
        pad.setVisibility(show ? View.VISIBLE : View.GONE);
    }

    static final int SLOTS = 4;

    /** Core options from settings: a Game Boy Color, the colour setting, ALL SPRITES. */
    void applyCoreOptions() {
        Native.setOption("gambatte_gb_hwmode", "GBC");
        Native.setOption("gambatte_gbc_color_correction", prefs.getString("color", "lcd").equals("lcd") ? "GBC only" : "disabled");
        // ALL SPRITES: draw sprites past the hardware's 10 per line (gambatte-dual.patch, ppu.cpp)
        Native.setOption("dual_sprite_limit", prefs.getBoolean("allSprites", true) ? "off" : "on");
    }
    static int parseInt(String s, int or) { try { return Integer.parseInt(s); } catch (NumberFormatException e) { return or; } }

    // ------------------------------------------------------------------ playtest codes (hidden, Konami code)
    volatile boolean codeCoins, devUsed;
    volatile boolean wakeEdge = true;   // ENEMIES AT THE EDGE (SETTINGS > DISPLAY): enemies wake at WIDE VIEW's outer edge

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
    }

    /** One-shot playtest actions. Returns a short message for the menu. */
    String devAction(final String what) {
        if (!started) return "START A GAME FIRST";
        devUsed = true;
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
    volatile int warpPress;

    void setHud() {
        boolean h = !linkVisibleSomewhere();
        game.hud = h;
    }

    boolean linkVisibleSomewhere() {
        return presentation != null || root.split != 0 || root.side || linkOverlay || panelOpen;
    }

    // ------------------------------------------------------------------ second display (presentation)

    void updatePresentation() {
        Display target = null;
        if (prefs.getBoolean("useExternal", true) && !singleScreen()) {
            Display mine = getWindowManager().getDefaultDisplay();
            for (Display d : displays.getDisplays(DisplayManager.DISPLAY_CATEGORY_PRESENTATION))
                if (d.getDisplayId() != mine.getDisplayId()) { target = d; break; }
        }
        if (presentation != null && (target == null || presentation.getDisplay().getDisplayId() != target.getDisplayId())) {
            ((ViewGroup) link.getParent()).removeView(link);
            presentation.dismiss();
            presentation = null;
            linkPane.addView(link, new FrameLayout.LayoutParams(-1, -1));
        }
        if (target != null && presentation == null) {
            try {
                presentation = new LinkPresentation(this, target);
                // Controller focus lock: the Link display's window can be touched but never takes input focus,
                // so tapping it doesn't steal the controller from the game (Android moves focus to the last
                // touched display otherwise).
                presentation.getWindow().addFlags(WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE);
                ((ViewGroup) link.getParent()).removeView(link);
                FrameLayout box = new FrameLayout(presentation.getContext());
                box.setBackgroundColor(0xFF000000);
                box.addView(link, new FrameLayout.LayoutParams(-1, -1));
                presentation.setContentView(box);
                presentation.show();
            } catch (Exception e) {
                presentation = null;
                if (link.getParent() == null) linkPane.addView(link, new FrameLayout.LayoutParams(-1, -1));
            }
        }
        root.requestLayout();
        setHud();
    }

    /** Presentation that hands any key or stick input it receives straight back to the game. */
    final class LinkPresentation extends Presentation {
        LinkPresentation(Context c, Display d) { super(c, d); }
        @Override public boolean dispatchKeyEvent(KeyEvent e) { return MainActivity.this.dispatchKeyEvent(e); }
        @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {
            return (e.getSource() & InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK
                    ? MainActivity.this.dispatchGenericMotionEvent(e) : super.dispatchGenericMotionEvent(e);
        }
    }

    // ------------------------------------------------------------------ input

    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        int code = e.getKeyCode();
        if (code == KeyEvent.KEYCODE_VOLUME_UP || code == KeyEvent.KEYCODE_VOLUME_DOWN || code == KeyEvent.KEYCODE_VOLUME_MUTE)
            return super.dispatchKeyEvent(e);
        boolean down = e.getAction() == KeyEvent.ACTION_DOWN;
        if (e.getAction() == KeyEvent.ACTION_UP && code == swallowUp) { swallowUp = -1; return true; }
        if (isGamepad(e) && !usingPad) { usingPad = true; updatePadVisibility(); }
        if (rebindTarget >= 0 && down && e.getRepeatCount() == 0) {
            int idx = rebindTarget;
            rebindTarget = -1;
            swallowUp = code;
            binds.assign(code, idx);
            prefs.edit().putString("keyBinds", binds.save()).apply();
            evalMenu("window.onRebind&&onRebind(" + idx + ")");
            return true;
        }
        int btn = binds.button(code);
        if (menuOpen) {
            if (!down) return true;
            String nav = null;
            if (btn == 0) nav = "up"; else if (btn == 1) nav = "down"; else if (btn == 2) nav = "left"; else if (btn == 3) nav = "right";
            else if (btn == 5 || btn == 7 || code == KeyEvent.KEYCODE_ENTER || code == KeyEvent.KEYCODE_DPAD_CENTER) nav = "ok";
            else if (btn == 4 || btn == 10 || code == KeyEvent.KEYCODE_BACK || code == KeyEvent.KEYCODE_ESCAPE) nav = "back";
            if (nav != null) { evalMenu("window.pad&&pad('" + nav + "')"); return true; }
            return code == KeyEvent.KEYCODE_BACK || super.dispatchKeyEvent(e);
        }
        if (linkOverlay && (code == KeyEvent.KEYCODE_BACK || btn == 10)) {
            if (down) { linkOverlay = false; root.requestLayout(); setHud(); }
            return true;
        }
        if (panelOpen && code == KeyEvent.KEYCODE_BACK) {
            if (down) setPanel(false, true);
            return true;
        }
        if (code == KeyEvent.KEYCODE_BACK && down) { openMenu(); return true; }
        if (btn < 0) return super.dispatchKeyEvent(e);
        if (btn == 10) { if (down) openMenu(); return true; }
        if (btn == 14) { if (down && e.getRepeatCount() == 0) setPanel(!panelOpen, true); return true; }
        int bit = btn < 8 ? Gb.BUTTON_BITS[btn] : 0;
        int special = btn >= 8 ? 1 << (btn - 8) : 0;
        if (down) { keyBits |= bit; specialBits |= special; } else { keyBits &= ~bit; specialBits &= ~special; }
        if (down && e.getRepeatCount() == 0) {
            if (btn == 12) emu.call(new Runnable() { public void run() { saveSlot("quick"); } }, 0);
            if (btn == 13) emu.call(new Runnable() { public void run() { Native.stateLoad(new File(stateDir, "quick.st").getAbsolutePath()); } }, 0);
        }
        return true;
    }

    private static boolean isGamepad(KeyEvent e) {
        int s = e.getSource();
        return (s & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD || (s & InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK
                || (s & InputDevice.SOURCE_KEYBOARD) == InputDevice.SOURCE_KEYBOARD && e.getDevice() != null && !e.getDevice().isVirtual();
    }

    private int lastNav;

    @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {
        if ((e.getSource() & InputDevice.SOURCE_JOYSTICK) != InputDevice.SOURCE_JOYSTICK || e.getAction() != MotionEvent.ACTION_MOVE)
            return super.dispatchGenericMotionEvent(e);
        if (!usingPad) { usingPad = true; updatePadVisibility(); }
        float x = e.getAxisValue(MotionEvent.AXIS_HAT_X), y = e.getAxisValue(MotionEvent.AXIS_HAT_Y);
        float sx = e.getAxisValue(MotionEvent.AXIS_X), sy = e.getAxisValue(MotionEvent.AXIS_Y);
        if (Math.abs(sx) > Math.abs(x)) x = sx;
        if (Math.abs(sy) > Math.abs(y)) y = sy;
        int b = 0;
        if (x < -0.5f) b |= Gb.LEFT; else if (x > 0.5f) b |= Gb.RIGHT;
        if (y < -0.5f) b |= Gb.UP; else if (y > 0.5f) b |= Gb.DOWN;
        if (menuOpen) {
            if (b != lastNav && b != 0) {
                String nav = (b & Gb.UP) != 0 ? "up" : (b & Gb.DOWN) != 0 ? "down" : (b & Gb.LEFT) != 0 ? "left" : "right";
                evalMenu("window.pad&&pad('" + nav + "')");
            }
            lastNav = b;
            axisBits = 0;
        } else axisBits = b;
        return true;
    }

    // ------------------------------------------------------------------ JS helpers

    void evalMenu(final String js) { ui.post(new Runnable() { public void run() { menu.evaluateJavascript(js, null); } }); }
    void evalLink(final String js) { ui.post(new Runnable() { public void run() { link.evaluateJavascript(js, null); } }); }

    String romB64(int off, int len) {
        byte[] r = gfx.rom;
        if (r == null || off < 0 || off + len > r.length) return "";
        return Base64.encodeToString(r, off, len, Base64.NO_WRAP);
    }

    JSONObject romInfo() throws Exception {
        JSONObject o = new JSONObject();
        o.put("present", romFile.exists());
        if (romFile.exists() && gfx.rom != null) {
            CRC32 crc = new CRC32();
            crc.update(gfx.rom, 0, gfx.rom.length);
            o.put("ok", crc.getValue() == Gb.ROM_CRC);
            o.put("crc", Long.toHexString(crc.getValue()));
            o.put("name", prefs.getString("romName", "rom.gbc"));
            o.put("title", new String(gfx.rom, 0x134, 11, "ISO-8859-1").trim());
        }
        return o;
    }

    // ------------------------------------------------------------------ ROM picking

    void pickRom() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        try { startActivityForResult(i, PICK_ROM); } catch (Exception e) {
            Intent g = new Intent(Intent.ACTION_GET_CONTENT); g.setType("*/*"); g.addCategory(Intent.CATEGORY_OPENABLE);
            startActivityForResult(g, PICK_ROM);
        }
    }

    /** The picked file's own name (OpenableColumns), not the picker's id: 0.18 kept "msf:73883" from some pickers. */
    String displayName(Uri u) {
        try {
            android.database.Cursor c = getContentResolver().query(u, new String[] { android.provider.OpenableColumns.DISPLAY_NAME }, null, null, null);
            if (c != null) {
                try { if (c.moveToFirst()) { String n = c.getString(0); if (n != null && n.length() > 0) return n; } }
                finally { c.close(); }
            }
        } catch (Exception ignored) {}
        String name = u.getLastPathSegment();
        if (name != null && name.contains("/")) name = name.substring(name.lastIndexOf('/') + 1);
        return name;
    }

    // ------------------------------------------------------------------ IMPORT SAVE / EXPORT SAVE (0.20, SaveFile.java)
    static final int PICK_IMPORT = 3, PICK_EXPORT = 4;
    volatile boolean importing;
    byte[] importData;          // checked by the game, waiting for the player's yes
    String importWhat;

    void toastMenu(String m) { evalMenu("window.toast&&toast('" + m + "')"); }
    File backupRoot() { return new File(getFilesDir(), SaveFile.BACKUPS); }

    void pickImport() {
        if (started) { toastMenu("QUIT TO TITLE FIRST"); return; }
        if (!romFile.exists()) { toastMenu("SELECT THE ROM FIRST"); return; }
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        try { startActivityForResult(i, PICK_IMPORT); } catch (Exception e) { toastMenu("NO FILE PICKER"); }
    }

    void pickExport() {
        if (!sramFile.exists() && !started) { toastMenu("NO SAVE YET"); return; }
        Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("application/octet-stream");
        i.putExtra(Intent.EXTRA_TITLE, SaveFile.exportName(prefs.getString("romName", null)));
        try { startActivityForResult(i, PICK_EXPORT); } catch (Exception e) { toastMenu("NO FILE PICKER"); }
    }

    /** The picked file: read, unpacked if RetroArch compressed it, then booted in the core, where the game itself says
     *  whether it is its save (SaveFile's notes). Off the UI thread; the check runs on the emulation thread. */
    void importPicked(final Uri u) {
        importing = true;
        toastMenu("CHECKING THE SAVE");
        new Thread(new Runnable() { public void run() {
            String err = null; byte[] data = null; String what = null;
            try {
                InputStream in = getContentResolver().openInputStream(u);
                ByteArrayOutputStream o = new ByteArrayOutputStream();
                byte[] buf = new byte[65536]; int n;
                while ((n = in.read(buf)) > 0) { o.write(buf, 0, n); if (o.size() > (1 << 20)) break; }
                in.close();
                SaveFile.Parsed p = SaveFile.parse(o.toByteArray());
                what = displayName(u) + ": " + o.size() + " bytes" + (p.note != null ? ", " + p.note : "");
                if (p.error != null) err = p.error;
                else {
                    data = p.data;
                    final byte[] d = data;
                    final String[] r = { "COULD NOT CHECK IT" };
                    emu.call(new Runnable() { public void run() { r[0] = gameCheck(d); } }, 15000);
                    err = r[0];
                }
            } catch (Exception e) { err = "COULD NOT READ FILE"; what = String.valueOf(e); }
            CrashReport.step("import: " + what + ": " + (err == null ? "the game keeps it" : err));
            final String fErr = err; final byte[] fData = data; final String fWhat = what;
            ui.post(new Runnable() { public void run() {
                importing = false;
                if (fErr != null) { toastMenu(fErr); return; }
                importData = fData; importWhat = fWhat;
                evalMenu("window.importAsk&&importAsk()");
            } });
        } }).start();
    }

    /** On the emulation thread, with no game running: the file booted for CHECK_FRAMES frames (the game checks its save
     *  within 20 and rewrites any part that fails). Null when the game left save RAM bank 0 as the file has it. */
    String gameCheck(byte[] data) {
        if (started) return "QUIT TO TITLE FIRST";
        File tmp = new File(getFilesDir(), "import-check.srm");
        try {
            SaveFile.writeSave(tmp, data);
            if (Native.load(romFile.getAbsolutePath()) != 0) return "COULD NOT LOAD THE ROM";
            try {
                if (Native.sramLoad(tmp.getAbsolutePath()) != 0) return "COULD NOT CHECK IT";
                for (int i = 0; i < SaveFile.CHECK_FRAMES; i++) Native.runFrame(0, null);
                String bank0 = Native.mem("s0:A000:" + SaveFile.BANK0);
                return SaveFile.gameKeeps(data, bank0) ? null : "THE GAME DOES NOT TAKE IT";
            } finally { Native.unload(); }       // nothing written: the core never saves on its own (gbcore.c)
        } catch (Exception e) { return "COULD NOT CHECK IT"; }
        finally { tmp.delete(); }
    }

    /** The player said yes: the old save and every state go aside together (a state carries save RAM), then the file. */
    void importConfirm() {
        final byte[] data = importData; importData = null;
        if (data == null || started) return;
        try {
            File aside = SaveFile.setAside(sramFile, stateDir, backupRoot(), "before import", System.currentTimeMillis());
            SaveFile.writeSave(sramFile, data);
            SaveFile.prune(backupRoot(), 3);
            prefs.edit().remove("restartStage").apply();
            CrashReport.step("save imported (" + importWhat + "); old save and states set aside: " + (aside == null ? "none" : aside.getName()));
            toastMenu("SAVE IMPORTED");
        } catch (Exception e) {
            CrashReport.step("import failed", e);
            toastMenu("COULD NOT IMPORT IT");
        }
        evalMenu("window.refresh&&refresh()");
    }

    void exportTo(final Uri u) {
        new Thread(new Runnable() { public void run() {
            String msg;
            try {
                if (started) emu.call(new Runnable() { public void run() { saveSram(true); } }, 3000);   // what's in play now
                byte[] b = SaveFile.readAll(sramFile, SaveFile.SIZE + SaveFile.MAX_FOOTER);
                OutputStream o = getContentResolver().openOutputStream(u, "w");
                o.write(b); o.close();
                msg = "SAVE EXPORTED";
                CrashReport.step("save exported: " + b.length + " bytes as " + displayName(u));
            } catch (Exception e) { msg = "COULD NOT EXPORT IT"; CrashReport.step("export failed", e); }
            toastMenu(msg);
        } }).start();
    }

    @Override protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == PICK_IMPORT || req == PICK_EXPORT) {
            if (res != RESULT_OK || data == null || data.getData() == null) return;
            if (req == PICK_IMPORT) importPicked(data.getData()); else exportTo(data.getData());
            return;
        }
        if (req == PICK_REPORT_DIR) {          // 0.17: the folder for crash reports (the ROM's), kept for later ones
            if (res != RESULT_OK || data == null || data.getData() == null) { CrashReport.step("report folder not picked"); return; }
            Uri tree = data.getData();
            try {
                getContentResolver().takePersistableUriPermission(tree,
                        Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
                prefs.edit().putString("reportTree", tree.toString()).apply();
            } catch (Exception e) { CrashReport.step("report folder not kept", e); }
            String err = lastReport != null ? saveBesideRom(tree, lastReport) : null;
            if (err != null) CrashReport.step("report not saved beside the ROM: " + err);
            evalMenu("window.toast&&toast('" + (err == null ? "CRASH REPORT SAVED BY THE ROM" : "COULD NOT SAVE IT THERE") + "')");
            return;
        }
        if (req != PICK_ROM || res != RESULT_OK || data == null || data.getData() == null) { evalMenu("window.refresh&&refresh()"); return; }
        Uri u = data.getData();
        prefs.edit().putString("romUri", u.toString()).apply();    // 0.17: where the report folder picker opens
        try {
            InputStream in = getContentResolver().openInputStream(u);
            File tmp = new File(getFilesDir(), "rom.tmp");
            OutputStream out = new FileOutputStream(tmp);
            byte[] buf = new byte[65536]; int n, total = 0;
            while ((n = in.read(buf)) > 0) { out.write(buf, 0, n); total += n; }
            in.close(); out.close();
            if (total < 0x8000 || total > 0x800000) { tmp.delete(); evalMenu("window.toast&&toast('NOT A GAME BOY ROM')"); return; }
            tmp.renameTo(romFile);
            String name = displayName(u);
            prefs.edit().putString("romName", name == null ? "rom.gbc" : name).apply();
            CrashReport.step("ROM picked: " + total + " bytes");
            gfx.load(romFile);
            pad.invalidate();
            ensureAssets();
            evalLink("window.onRom&&onRom()");
        } catch (Exception e) {
            evalMenu("window.toast&&toast('COULD NOT READ FILE')");
        }
        evalMenu("window.refresh&&refresh()");
    }

    // ------------------------------------------------------------------ bridges

    /** Bridge for the launcher / pause menu page (assets/menu). */
    // ------------------------------------------------------------------ signed report cards (0.23): files/cards.json
    private final Object cardsLock = new Object();

    String readCards() {
        synchronized (cardsLock) {
            File f = new File(getFilesDir(), "cards.json");
            if (!f.exists()) return "";
            try {
                java.io.DataInputStream in = new java.io.DataInputStream(new java.io.FileInputStream(f));
                try { byte[] b = new byte[(int) f.length()]; in.readFully(b); return new String(b, "UTF-8"); } finally { in.close(); }
            } catch (java.io.IOException e) { return ""; }
        }
    }

    /** Written beside the old file first, then put in its place, so a cut write can't lose the cards. */
    boolean writeCards(String json) {
        if (json == null) return false;
        synchronized (cardsLock) {
            File f = new File(getFilesDir(), "cards.json"), t = new File(getFilesDir(), "cards.json.new");
            try {
                new JSONArray(json);
                java.io.FileOutputStream out = new java.io.FileOutputStream(t);
                try { out.write(json.getBytes("UTF-8")); out.getFD().sync(); } finally { out.close(); }
                if (t.renameTo(f)) return true;
                CrashReport.step("cards: not written");
            } catch (Exception e) { CrashReport.step("cards: " + e); }
            return false;
        }
    }

    /** SIGNED CARDS > DELETE: card i (oldest first), only if it is still the one shown (its signature). */
    boolean removeCard(int i, String sig) {
        synchronized (cardsLock) {
            try {
                JSONArray a = new JSONArray(readCards()), b = new JSONArray();
                if (i < 0 || i >= a.length() || !a.getJSONObject(i).optString("sig").equals(sig)) return false;
                for (int k = 0; k < a.length(); k++) if (k != i) b.put(a.get(k));
                return writeCards(b.toString());
            } catch (org.json.JSONException e) { return false; }
        }
    }

    final class Host {
        @JavascriptInterface public String info() {
            try {
                JSONObject o = new JSONObject();
                o.put("version", version());
                o.put("mode", started ? "pause" : "launcher");
                o.put("rom", romInfo());
                o.put("auto", new File(stateDir, "auto.st").exists());
                o.put("extracting", extracting);
                o.put("extractPct", extracting ? Native.extractProgress() : -1);
                o.put("assets", assetsReady());
                JSONObject s = new JSONObject();
                s.put("aspect", prefs.getString("aspect", "square"));
                s.put("bezels", prefs.getBoolean("bezels", true));
                s.put("wideView", prefs.getBoolean("wideView", true));
                s.put("wakeEdge", prefs.getBoolean("wakeEdge", true));
                s.put("viewRows", prefs.getString("viewRows", "144"));
                s.put("integer", prefs.getBoolean("integer", false));
                s.put("screen", screenSet());
                s.put("touch", prefs.getString("touch", "auto"));
                s.put("padOpacity", prefs.getInt("padOpacity", 70));
                s.put("split", prefs.getString("split", "auto"));
                s.put("swap", prefs.getBoolean("swap", false));
                s.put("gap", prefs.getInt("gap", 0));
                s.put("side", prefs.getBoolean("side", false));
                s.put("useExternal", prefs.getBoolean("useExternal", true));
                s.put("layout", prefs.getString("layout", "second"));
                s.put("linkButtons", prefs.getInt("linkButtons", 100));
                s.put("skipLauncher", prefs.getBoolean("skipLauncher", false));
                s.put("audio", prefs.getBoolean("audio", true));
                s.put("overclock", prefs.getBoolean("overclock", true));
                s.put("routeNotes", prefs.getBoolean("routeNotes", false));
                s.put("music", prefs.getBoolean("music", true));
                s.put("musicSrc", prefs.getString("musicSrc", "game"));
                s.put("stats", prefs.getBoolean("stats", false));
                s.put("color", prefs.getString("color", "lcd"));
                s.put("allSprites", prefs.getBoolean("allSprites", true));
                s.put("devUnlock", prefs.getBoolean("devUnlock", false));
                s.put("codeCoins", prefs.getBoolean("codeCoins", false));
                o.put("settings", s);
                o.put("devUsed", devUsed);
                o.put("restart", started && Native.peek(Gb.STATE) == 3 && prefs.getInt("restartStage", -1) == Native.peek(Gb.STAGE)
                        && new File(stateDir, "stage.st").exists());
                o.put("screens", root.describe());
                o.put("linkShown", linkVisibleSomewhere());
                JSONArray slots = new JSONArray();
                for (int i = 1; i <= SLOTS; i++) {
                    File f = new File(stateDir, "slot" + i + ".st");
                    JSONObject sl = new JSONObject();
                    sl.put("n", i);
                    sl.put("time", f.exists() ? f.lastModified() : 0);
                    slots.put(sl);
                }
                o.put("slots", slots);
                o.put("ra", raJson());                                   // 0.14
                o.put("hasSave", sramFile.exists());
                o.put("importing", importing);
                return o.toString();
            } catch (Exception e) { return "{}"; }
        }
        // RetroAchievements (0.14): ON / OFF, the login box (the password never comes to the page), log out; the
        // ACHIEVEMENTS page's list (Ra.achievementsJson), or "null"
        @JavascriptInterface public void raOn(final boolean on) { ui.post(new Runnable() { public void run() { ra.setOn(on); } }); }
        @JavascriptInterface public void raLogin() { ui.post(new Runnable() { public void run() { showRaLogin(); } }); }
        @JavascriptInterface public void raLogout() { ui.post(new Runnable() { public void run() { ra.logout(); } }); }
        @JavascriptInterface public String raList() { return ra == null ? "null" : ra.achievementsJson(); }
        /** The game's font + HUD icons: 128 GB 2bpp tiles (char c = tile c; 0x00-0x1F icons), decompressed from the ROM. */
        @JavascriptInterface public String font() { return gfx.ready() ? Base64.encodeToString(gfx.tiles, 0, 0x800, Base64.NO_WRAP) : ""; }
        /** The title screen as the game drew it on first start (title.bin: 160 x 144 RGB565), base64; "" before the capture. */
        @JavascriptInterface public String title() { return titleB64(); }
        @JavascriptInterface public String rom(int off, int len) { return romB64(off, len); }
        @JavascriptInterface public void pickRom() { ui.post(new Runnable() { public void run() { MainActivity.this.pickRom(); } }); }
        // 0.20: saves in and out (SaveFile.java)
        @JavascriptInterface public void importSave() { ui.post(new Runnable() { public void run() { if (!importing) pickImport(); } }); }
        @JavascriptInterface public void importConfirm() { ui.post(new Runnable() { public void run() { MainActivity.this.importConfirm(); } }); }
        @JavascriptInterface public void importCancel() { ui.post(new Runnable() { public void run() { importData = null; CrashReport.step("import: not taken"); } }); }
        @JavascriptInterface public void exportSave() { ui.post(new Runnable() { public void run() { pickExport(); } }); }
        @JavascriptInterface public void start(final boolean cont) { ui.post(new Runnable() { public void run() { startGame(cont); } }); }
        @JavascriptInterface public void resume() { ui.post(new Runnable() { public void run() { if (started) closeMenu(); } }); }
        @JavascriptInterface public void reset() {
            emu.call(new Runnable() { public void run() { Native.reset(); } }, 1000);
            ui.post(new Runnable() { public void run() { closeMenu(); } });
        }
        @JavascriptInterface public boolean save(final int slot) {
            final boolean[] ok = { false };
            emu.call(new Runnable() { public void run() { ok[0] = saveSlot("slot" + slot); } }, 3000);
            return ok[0];
        }
        /** SAVE STATES' second tap on LOAD (0.60): the menu closes and the game says LOADED SLOT n. From the launcher it starts
         *  the game from that slot. */
        @JavascriptInterface public boolean load(final int slot) {
            final File f = new File(stateDir, "slot" + slot + ".st");
            if (!f.exists()) return false;
            final boolean[] ok = { false };
            if (!started) {
                ui.post(new Runnable() { public void run() {
                    startGame(false);
                    emu.call(new Runnable() { public void run() {
                        final boolean done = Native.stateLoad(f.getAbsolutePath()) == 0;
                        ui.post(new Runnable() { public void run() { game.showOsd(done ? "LOADED SLOT " + slot : "LOAD FAILED"); } });
                    } }, 3000);
                } });
                return true;
            }
            emu.call(new Runnable() { public void run() { ok[0] = Native.stateLoad(f.getAbsolutePath()) == 0; } }, 3000);
            if (ok[0]) ui.post(new Runnable() { public void run() { closeMenu(); game.showOsd("LOADED SLOT " + slot); } });
            return ok[0];
        }
        @JavascriptInterface public String thumb(int slot) { return slotThumb(slot); }
        /** SETTINGS > SIGNED CARDS (0.23): the report cards signed on the Link page, a JSON list, oldest first. */
        @JavascriptInterface public String cards() { return readCards(); }
        @JavascriptInterface public boolean deleteCard(int i, String sig) { return removeCard(i, sig); }
        /** RESTART STAGE: back to the moment this stage started (stage.st, taken as its card ended). */
        @JavascriptInterface public boolean restart() {
            final File f = new File(stateDir, "stage.st");
            if (!started || !f.exists()) return false;
            final boolean[] ok = { false };
            emu.call(new Runnable() { public void run() { ok[0] = Native.stateLoad(f.getAbsolutePath()) == 0; } }, 3000);
            if (ok[0]) ui.post(new Runnable() { public void run() { closeMenu(); game.showOsd("STAGE RESTARTED"); } });
            return ok[0];
        }
        @JavascriptInterface public void quit() { ui.post(new Runnable() { public void run() { quitToLauncher(); } }); }
        @JavascriptInterface public void exit() { ui.post(new Runnable() { public void run() { finish(); } }); }
        @JavascriptInterface public void set(final String k, final String v) {
            ui.post(new Runnable() { public void run() {
                SharedPreferences.Editor ed = prefs.edit();
                if (v.equals("true") || v.equals("false")) ed.putBoolean(k, v.equals("true"));
                else if (k.equals("padOpacity") || k.equals("gap") || k.equals("linkButtons")) ed.putInt(k, Integer.parseInt(v));
                else ed.putString(k, v);
                ed.apply();
                if (k.equals("color") || k.equals("allSprites")) applyCoreOptions();
                if (k.equals("color") && !started) ensureAssets();
                if (k.equals("overclock")) Native.setOverclock(v.equals("true"));
                if (k.equals("touch")) usingPad = false;
                if (k.equals("useExternal") || k.equals("layout")) updatePresentation();
                if (k.equals("layout")) setPanel(false, false);
                if (k.equals("screen")) { CrashReport.step("screen look " + v); evalLink("window.onScreen&&onScreen(" + JSONObject.quote(v) + ")"); }
                if (k.equals("linkButtons")) link.evaluateJavascript("window.onLayout && onLayout()", null);   // the page lays itself out again
                applySettings();
                setHud();
            } });
        }
        @JavascriptInterface public String binds() { return binds.describe(); }
        @JavascriptInterface public boolean titleMusic(final boolean on) {
            final boolean have = new File(assetDir, "title.wav").exists() && !extracting;
            ui.post(new Runnable() { public void run() { playTitleMusic(on && have); } });
            return have;
        }
        @JavascriptInterface public void extractAgain() {
            ui.post(new Runnable() { public void run() { prefs.edit().remove("assetKey").apply(); ensureAssets(); } });
        }
        @JavascriptInterface public String dev(String what) { return prefs.getBoolean("devUnlock", false) ? devAction(what) : "LOCKED"; }
        @JavascriptInterface public void rebind(int idx) { rebindTarget = idx; }
        @JavascriptInterface public void cancelRebind() { rebindTarget = -1; }
        @JavascriptInterface public void resetBinds() {
            binds.load("");
            prefs.edit().remove("keyBinds").apply();
        }
        @JavascriptInterface public void showLink(final boolean on) {
            ui.post(new Runnable() { public void run() {
                if (singleScreen()) {
                    if (on) closeMenu();
                    setPanel(on, true);
                    return;
                }
                linkOverlay = on;
                root.requestLayout();
                setHud();
                if (on) closeMenu();
            } });
        }
    }

    /** Bridge for the Link page (assets/link). Same idea as the Link apps' window.Native, answered from emulator RAM. */
    final class LinkBridge {
        @JavascriptInterface public String version() { return MainActivity.version(); }
        @JavascriptInterface public boolean dual() { return true; }
        /** SCREEN LOOK, as the page loads; a change comes through onScreen (0.24). */
        @JavascriptInterface public String screen() { return screenSet(); }
        @JavascriptInterface public boolean running() { return started && Native.peek(0) >= 0; }
        @JavascriptInterface public String mem(String spec) { return started ? Native.mem(spec) : ""; }
        @JavascriptInterface public String pal() { return started ? emu.palHex : ""; }
        /** The level map, base64 (Native.levelMap: 96 rows x 160 blocks), or "" with no game running. */
        @JavascriptInterface public String level() {
            if (!started) return "";
            final byte[] b = new byte[160 * 96];
            final int[] n = { 0 };
            emu.call(new Runnable() { public void run() { n[0] = Native.levelMap(b); } }, 500);
            return n[0] > 0 ? Base64.encodeToString(b, Base64.NO_WRAP) : "";
        }
        /** The game's font tiles, as Host.font(). */
        @JavascriptInterface public String font() { return gfx.ready() ? Base64.encodeToString(gfx.tiles, 0, 0x800, Base64.NO_WRAP) : ""; }
        /** The title screen as the game drew it on first start (title.bin: 160 x 144 RGB565), base64; "" before the capture. */
        @JavascriptInterface public String title() { return titleB64(); }
        @JavascriptInterface public String rom(int off, int len) { return romB64(off, len); }
        @JavascriptInterface public boolean overlay() { return linkOverlay; }
        /** SINGLE SCREEN: the page is in the slide-in panel. */
        @JavascriptInterface public boolean panelOn() { return singleScreen(); }
        /** SCREENS > LINK BUTTONS (0.48): the page's tabs, gear, dance rows and small buttons at 100, 150 or 200%. */
        @JavascriptInterface public int buttons() { return prefs.getInt("linkButtons", 100); }
        /** SETTINGS > GAMEPLAY > ALT ROUTE NOTES (0.11, off by default): the MAP says how a stage leads to another chapter. */
        @JavascriptInterface public boolean routeNotes() { return prefs.getBoolean("routeNotes", false); }
        @JavascriptInterface public void panel(final boolean open) {
            ui.post(new Runnable() { public void run() { setPanel(open, true); } });
        }
        /** 0.21, SINGLE SCREEN: the signed report card in a small box (true) or the full panel again (false). */
        @JavascriptInterface public void panelCompact(final boolean on) {
            ui.post(new Runnable() { public void run() { setPanelCompact(on); } });
        }
        @JavascriptInterface public void close() {
            ui.post(new Runnable() { public void run() { linkOverlay = false; root.requestLayout(); setHud(); } });
        }
        @JavascriptInterface public boolean devUsed() { return devUsed; }
        /** The signed report cards (0.23), "" before the first: kept by the app, so the launcher can show them. */
        @JavascriptInterface public String cards() { return readCards(); }
        @JavascriptInterface public void saveCards(String json) { writeCards(json); }
        /** Fast-forward (0.26): -1 reads it, 0 off, 1 on, 2 toggles. Returns the new state. About 3x, sound off. */
        @JavascriptInterface public boolean ff(int mode) {
            if (mode == 0) ffOn = false; else if (mode == 1) ffOn = true; else if (mode == 2) ffOn = !ffOn;
            return ffOn;
        }
        /** Save state slots 1-4, same files as the pause menu's SAVE/LOAD STATE. */
        @JavascriptInterface public String slots() {
            try {
                JSONArray a = new JSONArray();
                for (int i = 1; i <= SLOTS; i++) {
                    File f = new File(stateDir, "slot" + i + ".st");
                    JSONObject o = new JSONObject(); o.put("n", i); o.put("time", f.exists() ? f.lastModified() : 0); a.put(o);
                }
                return a.toString();
            } catch (Exception e) { return "[]"; }
        }
        @JavascriptInterface public boolean saveSlot(final int n) {
            if (!started || n < 1 || n > SLOTS) return false;
            final boolean[] ok = { false };
            emu.call(new Runnable() { public void run() { ok[0] = MainActivity.this.saveSlot("slot" + n); } }, 3000);
            return ok[0];
        }
        @JavascriptInterface public String thumb(int n) { return slotThumb(n); }
        @JavascriptInterface public boolean loadSlot(final int n) {
            final File f = new File(stateDir, "slot" + n + ".st");
            if (!started || !f.exists()) return false;
            final boolean[] ok = { false };
            emu.call(new Runnable() { public void run() { ok[0] = Native.stateLoad(f.getAbsolutePath()) == 0; } }, 3000);
            if (ok[0]) ui.post(new Runnable() { public void run() { game.showOsd("LOADED SLOT " + n); } });   // 0.60: on the game too
            return ok[0];
        }
        /** Video snapshot (VRAM, palettes, OAM, LCD registers), refreshed 6 times a second while playing. */
        @JavascriptInterface public String video() { return started ? emu.videoB64 : ""; }
        @JavascriptInterface public void menu() { ui.post(new Runnable() { public void run() { if (started) openMenu(); } }); }
    }


    // ------------------------------------------------------------------ emulation thread

    final class Emu extends Thread {
        private final Object pauseLock = new Object();
        private volatile boolean paused = true, quit;
        private final ConcurrentLinkedQueue<Runnable> jobs = new ConcurrentLinkedQueue<Runnable>();
        private int fw, fh;
        private final ByteBuffer px = ByteBuffer.allocateDirect(Native.PIC_W * Native.PIC_H * 2).order(ByteOrder.nativeOrder());
        private int viewW, viewH;
        private int wakeApplied = -1;           // ENEMIES AT THE EDGE as last handed to the core (native/wake.c)
        private final short[] samples = new short[16384];
        private AudioOut audio;
        final VSync vsync = new VSync();
        volatile String stats = "";
        private final byte[] video = new byte[Native.VIDEO_LEN];
        volatile String palHex = "", videoB64 = "";
        private boolean comboHeld;
        private long frame;
        private int lastArea = -1, themeSamples;
        private final java.util.HashMap<Integer, BezelTheme> areaThemes = new java.util.HashMap<Integer, BezelTheme>(),
                candidates = new java.util.HashMap<Integer, BezelTheme>();
        private final java.util.HashMap<Integer, Integer> tally = new java.util.HashMap<Integer, Integer>();

        Emu() { super("emu"); }

        void setPaused(boolean p) {
            paused = p;
            if (p) vsync.stop(); else vsync.start();
            final AudioOut a = audio;
            if (a != null) { if (p) a.pause(); else { a.resync(); a.play(); } }
            synchronized (pauseLock) { pauseLock.notifyAll(); }
        }

        void quit() { quit = true; setPaused(true); }


        /** Runs r on this thread between frames, waiting up to timeoutMs for it to finish. */
        void call(final Runnable r, long timeoutMs) {
            final Object done = new Object();
            final boolean[] fin = { false };
            jobs.add(new Runnable() { public void run() {
                try { r.run(); } finally { synchronized (done) { fin[0] = true; done.notifyAll(); } }
            } });
            synchronized (pauseLock) { pauseLock.notifyAll(); }
            if (timeoutMs <= 0 || Thread.currentThread() == this) return;
            long end = System.currentTimeMillis() + timeoutMs;
            synchronized (done) {
                while (!fin[0]) {
                    long left = end - System.currentTimeMillis();
                    if (left <= 0) break;
                    try { done.wait(left); } catch (InterruptedException e) { break; }
                }
            }
        }

        void newSession() {
            frame = 0; lastArea = -1;
            game.theme = null;
            double rate = Native.rate();
            if (audio != null) { audio.release(); audio = null; }
            CrashReport.step("starting the sound at " + rate + " Hz");
            firstPicture = true;
            try {
                audio = new AudioOut((int) Math.round(rate > 0 ? rate : 48000));
                CrashReport.step("sound: " + audio.describe());
            } catch (Exception e) {            // 0.18: a device that refuses the track plays without sound, not closes
                audio = null;
                CrashReport.step("NO SOUND: the device refused the audio track", e);
                return;
            }
            if (!paused) audio.play();
        }

        /** The picture just run, for a save slot's thumbnail. On the emulation thread. 0.60: the whole frame in the game's own
         *  shape, 16:9 with WIDE VIEW on (the cards fit it without cropping); 0.37-0.59 kept only its 160x144 middle. */
        Bitmap lastFrame() {
            if (fw == 0) return null;
            Bitmap b = Bitmap.createBitmap(fw, fh, Bitmap.Config.RGB_565);
            px.clear(); px.limit(fw * fh * 2); b.copyPixelsFromBuffer(px); px.clear();
            return b;
        }

        /*
         * Pacing: one emulated frame per display refresh (or per N refreshes on 120/144 Hz screens) when the
         * display is within 2% of the NES rate, so every frame is shown exactly once. Otherwise (e.g. 90 Hz) an
         * accumulator decides how many frames to run on each refresh. Audio is resampled to follow (AudioOut).
         * Without vsync ticks (window hidden) it falls back to a timer.
         */
        @Override public void run() {
            long seen = 0, next = System.nanoTime(), statT = System.nanoTime();
            double acc = 0;
            int statFrames = 0, vsyncsSinceRun = 0;
            while (!quit) {
                Runnable j;
                while ((j = jobs.poll()) != null) j.run();
                if (paused || !started) {
                    synchronized (pauseLock) {
                        if ((paused || !started) && jobs.isEmpty() && !quit) {
                            try { pauseLock.wait(200); } catch (InterruptedException ignored) {}
                        }
                    }
                    seen = vsync.count(); next = System.nanoTime(); acc = 0;
                    continue;
                }
                double coreFps = Native.fps(); if (coreFps <= 0) coreFps = 60.0988;
                double hz = vsync.hz();
                int runs;
                double effFps;
                long v = vsync.waitAfter(seen, 50);
                if (v < 0) {                                    // no vsync: timer pacing
                    next += (long) (1e9 / coreFps);
                    long wait = next - System.nanoTime();
                    if (wait > 0) { try { Thread.sleep(wait / 1000000, (int) (wait % 1000000)); } catch (InterruptedException ignored) {} }
                    else if (wait < -100000000) next = System.nanoTime();
                    runs = 1; effFps = coreFps;
                } else {
                    long ticks = Math.min(v - seen, 4);
                    seen = v;
                    next = System.nanoTime();
                    int m = (int) Math.round(hz / coreFps);
                    if (m >= 1 && Math.abs(hz / m - coreFps) / coreFps < 0.02) {
                        vsyncsSinceRun += ticks;
                        runs = vsyncsSinceRun / m;              // normally 1; 2 after a missed refresh
                        vsyncsSinceRun -= runs * m;
                        effFps = hz / m;
                    } else {
                        acc += ticks * coreFps / hz;
                        runs = (int) acc; acc -= runs;
                        effFps = coreFps;
                    }
                    if (runs > 2) runs = 2;
                }
                if (runs == 0) continue;
                boolean fast = (specialBits & (1 << 3)) != 0 || ffOn;
                if (fast) runs *= 3;
                boolean audioOn = prefs.getBoolean("audio", true);
                int r = 0;
                if (game.wantW > 0 && (game.wantW != viewW || game.wantH != viewH)) {
                    viewW = game.wantW; viewH = game.wantH;
                    CrashReport.step("WIDE VIEW picture " + viewW + " x " + viewH);
                    Native.view(viewW, viewH);
                }
                int wake = wakeEdge ? 1 : 0;           // the core keeps it across ROM loads (gb_wake_reload)
                if (wake != wakeApplied) { Native.wake(wake == 1); wakeApplied = wake; }
                for (int i = 0; i < runs; i++) {
                    int turbo = ((frame >> 1) & 1) == 0 ? 0 : ((specialBits & 1) != 0 ? Gb.B : 0) | ((specialBits & 2) != 0 ? Gb.A : 0);
                    int held = keyBits | axisBits | pad.bits;
                    // SELECT+START opens the pause menu (the game itself has no use for the pair)
                    if ((held & (Gb.SELECT | Gb.START)) == (Gb.SELECT | Gb.START)) {
                        if (!comboHeld) { comboHeld = true; ui.post(new Runnable() { public void run() { openMenu(); } }); }
                        held &= ~(Gb.SELECT | Gb.START);
                    } else if ((held & (Gb.SELECT | Gb.START)) == 0) comboHeld = false;
                    if (comboHeld) held &= ~(Gb.SELECT | Gb.START);
                    if (warpPress > 0) { warpPress--; held = Gb.A; }   // a playtest warp: A on the stage select
                    int rr = Native.runFrame(held | turbo, px);
                    if (codeCoins) applyCodes();
                    watchStageStart();
                    if (rr != 0) r = rr;
                    frame++;
                    int n = Native.audio(samples);
                    if (!fast && audioOn && audio != null) audio.write(samples, n, coreFps / effFps);
                    if (frame % 10 == 0) sampleTheme();
                    if (frame % 600 == 0) saveSram(false);
                }
                if (r != 0) publish(r >> 16, r & 0xFFFF);
                statFrames += runs;
                long now = System.nanoTime();
                if (now - statT >= 1000000000L) {
                    stats = String.format("%.1f FPS  %.0f HZ  AUD %d%%", statFrames * 1e9 / (now - statT), hz,
                            audio != null ? (int) (audio.fill * 100) : 0);
                    statFrames = 0; statT = now;
                    if (game.showStats) game.postInvalidate();
                }
            }
            if (audio != null) audio.release();
            vsync.stop();
        }

        /** RESTART STAGE: a hidden state (stage.st) the moment a stage starts, on the first frame of play after its card
         *  ($C6F1 3, $C6F2 $0B, then $x1; WL2-RAM.md "States"). The pause menu offers it while that stage is on. */
        private boolean cardSeen;
        private void watchStageStart() {
            int m = Native.peek(Gb.STATE), sub = Native.peek(Gb.SUB);
            if (m != 3) { cardSeen = false; return; }
            if (sub == 0x0B) { cardSeen = true; return; }
            if (cardSeen && (sub & 0x0F) == 1) {
                cardSeen = false;
                int stage = Native.peek(Gb.STAGE);
                if (Native.stateSave(new File(stateDir, "stage.st").getAbsolutePath()) == 0) prefs.edit().putInt("restartStage", stage).apply();
            }
        }

        private boolean firstPicture;
        private void publish(int w, int h) {
            if (firstPicture) {
                firstPicture = false;
                CrashReport.step("first picture " + w + " x " + h + " in a " + game.getWidth() + " x " + game.getHeight() + " view");
            }
            fw = w; fh = h;
            game.post(px, w, h);
        }


        private void sampleTheme() {
            Native.video(video);
            StringBuilder sb = new StringBuilder(256);
            for (int i = 0; i < 128; i++) sb.append(String.format("%02x", video[0x4000 + i] & 255));
            palHex = sb.toString();
            videoB64 = Base64.encodeToString(video, Base64.NO_WRAP);     // every 10 frames: the Link map follows fades and new rooms
            if (!Gb.inGame()) return;
            int area = areaKey();
            // One border theme per area (and time of day): sample the first few seconds in an area, lock in the most
            // frequent pick and reuse it whenever the player returns, so the border doesn't flicker between screens.
            BezelTheme locked = areaThemes.get(area);
            if (locked != null) { showTheme(locked); return; }
            if (area != lastArea) { lastArea = area; tally.clear(); candidates.clear(); themeSamples = 0; }
            BezelTheme t = BezelTheme.build(video, area);
            if (t == null) return;
            Integer n = tally.get(t.key);
            tally.put(t.key, n == null ? 1 : n + 1);
            if (!candidates.containsKey(t.key)) candidates.put(t.key, t);
            BezelTheme cur = game.theme;
            if (cur == null || cur.area != area) showTheme(t);
            if (++themeSamples >= 12) {
                int bestKey = t.key, bestN = -1;
                for (java.util.Map.Entry<Integer, Integer> e : tally.entrySet())
                    if (e.getValue() > bestN) { bestN = e.getValue(); bestKey = e.getKey(); }
                BezelTheme best = candidates.get(bestKey);
                areaThemes.put(area, best);
                showTheme(best);
            }
        }

        private void showTheme(BezelTheme t) {
            if (game.theme == t) return;
            game.theme = t;
            game.postInvalidate();
        }
    }

    // ------------------------------------------------------------------ key bindings

    /** keycode -> button index (Gb.BUTTON_NAMES). Setting a key that's already used swaps the two. */
    static final class Binds {
        final android.util.SparseIntArray map = new android.util.SparseIntArray();

        void defaults() {
            map.clear();
            map.put(KeyEvent.KEYCODE_DPAD_UP, 0); map.put(KeyEvent.KEYCODE_DPAD_DOWN, 1);
            map.put(KeyEvent.KEYCODE_DPAD_LEFT, 2); map.put(KeyEvent.KEYCODE_DPAD_RIGHT, 3);
            map.put(KeyEvent.KEYCODE_BUTTON_A, 4); map.put(KeyEvent.KEYCODE_BUTTON_B, 5);
            map.put(KeyEvent.KEYCODE_BUTTON_X, 8); map.put(KeyEvent.KEYCODE_BUTTON_Y, 9);
            map.put(KeyEvent.KEYCODE_BUTTON_SELECT, 6); map.put(KeyEvent.KEYCODE_BUTTON_START, 7);
            map.put(KeyEvent.KEYCODE_BUTTON_MODE, 10); map.put(KeyEvent.KEYCODE_BUTTON_R1, 11);
            map.put(KeyEvent.KEYCODE_BUTTON_L2, 12); map.put(KeyEvent.KEYCODE_BUTTON_R2, 13);
            map.put(KeyEvent.KEYCODE_BUTTON_L1, 14);
            map.put(KeyEvent.KEYCODE_Z, 4); map.put(KeyEvent.KEYCODE_X, 5);
            map.put(KeyEvent.KEYCODE_SHIFT_RIGHT, 6); map.put(KeyEvent.KEYCODE_ENTER, 7);
            map.put(KeyEvent.KEYCODE_ESCAPE, 10); map.put(KeyEvent.KEYCODE_TAB, 11);
            map.put(KeyEvent.KEYCODE_F5, 12); map.put(KeyEvent.KEYCODE_F7, 13);
        }

        void load(String json) {
            defaults();
            if (json == null || json.isEmpty()) return;
            try {
                JSONObject o = new JSONObject(json);
                map.clear();
                Iterator<String> it = o.keys();
                while (it.hasNext()) { String k = it.next(); map.put(Integer.parseInt(k), o.getInt(k)); }
                // saved before LINK PANEL existed (0.42): give it L1 if that's free
                if (map.indexOfValue(14) < 0 && map.get(KeyEvent.KEYCODE_BUTTON_L1, -1) < 0) map.put(KeyEvent.KEYCODE_BUTTON_L1, 14);
            } catch (Exception e) { defaults(); }
        }

        String save() {
            try {
                JSONObject o = new JSONObject();
                for (int i = 0; i < map.size(); i++) o.put(String.valueOf(map.keyAt(i)), map.valueAt(i));
                return o.toString();
            } catch (Exception e) { return ""; }
        }

        int button(int code) { return map.get(code, -1); }

        void assign(int code, int idx) {
            int prev = map.get(code, -1);
            if (prev == idx) return;
            List<Integer> old = new ArrayList<Integer>();
            for (int i = 0; i < map.size(); i++) if (map.valueAt(i) == idx) old.add(map.keyAt(i));
            if (prev >= 0 && !old.isEmpty()) {
                map.put(old.get(0), prev);          // swap
            } else {
                for (int k : old) {
                    // keep the other keyboard/pad entries for this button only if they are a different device class
                    if (isPadKey(k) == isPadKey(code)) map.delete(k);
                }
            }
            map.put(code, idx);
        }

        static boolean isPadKey(int k) { return KeyEvent.isGamepadButton(k) || (k >= KeyEvent.KEYCODE_DPAD_UP && k <= KeyEvent.KEYCODE_DPAD_CENTER); }

        String describe() {
            try {
                JSONArray a = new JSONArray();
                for (int b = 0; b < Gb.BUTTON_NAMES.length; b++) {
                    JSONObject o = new JSONObject();
                    o.put("name", Gb.BUTTON_NAMES[b]);
                    JSONArray keys = new JSONArray();
                    for (int i = 0; i < map.size(); i++) if (map.valueAt(i) == b)
                        keys.put(KeyEvent.keyCodeToString(map.keyAt(i)).replace("KEYCODE_", "").replace("BUTTON_", "").replace("_", " "));
                    o.put("keys", keys);
                    a.put(o);
                }
                return a.toString();
            } catch (Exception e) { return "[]"; }
        }
    }

    static String md5(byte[] b) {
        try {
            MessageDigest d = MessageDigest.getInstance("MD5");
            StringBuilder sb = new StringBuilder();
            for (byte x : d.digest(b)) sb.append(String.format("%02x", x & 255));
            return sb.toString();
        } catch (Exception e) { return ""; }
    }

    Rect hingeRect() { return root.hinge; }

    // ------------------------------------------------------------------ battery save (the game's own saves)

    /** Runs on the emulation thread. */
    void saveSram(boolean force) { if (started || force) Native.sramSave(sramFile.getAbsolutePath(), force); }

    // ------------------------------------------------------------------ first-start asset extraction

    /** What the capture depends on: the ROM. */
    String assetKey() {
        long crc = 0;
        if (gfx.rom != null) { CRC32 c = new CRC32(); c.update(gfx.rom, 0, gfx.rom.length); crc = c.getValue(); }
        return ASSET_VERSION + ":" + Long.toHexString(crc);
    }

    boolean assetsReady() {
        return romFile.exists() && new File(assetDir, "title.wav").exists() && new File(assetDir, "title.bin").exists()
                && new File(assetDir, "card.bin").exists() && assetKey().equals(prefs.getString("assetKey", ""));
    }

    String titleB64() {
        byte[] b = RomGfx.read(new File(assetDir, "title.bin"));
        return b != null && b.length == 160 * 144 * 2 ? Base64.encodeToString(b, Base64.NO_WRAP) : "";
    }

    /** Powers the game on with no one watching (native/extract.c): the title theme and title screen for the launcher, and
     *  the Chapter 1 card's font and frame for the menus. Nothing from the game ships in the APK; this is the player's own
     *  ROM, run once. Never touches the player's save RAM. */
    void ensureAssets() {
        if (extracting || started || !romFile.exists() || gfx.rom == null || assetsReady()) return;
        if (!Gb.isWl2(gfx.rom)) return;
        extracting = true;
        CrashReport.step("first-start capture from the ROM");
        final String key = assetKey();
        evalMenu("window.refresh&&refresh()");
        emu.call(new Runnable() { public void run() {
            int r = -1;
            try {
                for (File f : assetDir.listFiles()) f.delete();
                applyCoreOptions();
                Native.setOverclock(false);                     // the route's timings are for the original speed
                if (Native.load(romFile.getAbsolutePath()) == 0) {
                    r = Native.extract(assetDir.getAbsolutePath());
                    Native.unload();
                }
            } finally {
                Native.setOverclock(prefs.getBoolean("overclock", true));
                if (r == 0) prefs.edit().putString("assetKey", key).apply();
                if (r == 0) gfx.loadFont(new File(assetDir, "card.bin"));
                extracting = false;
                CrashReport.step("first-start capture: " + (r == 0 ? "ok" : "FAILED " + r));
                final boolean ok = r == 0;
                ui.post(new Runnable() { public void run() {
                    evalMenu("window.onAssets&&onAssets(" + ok + ")");
                    evalLink("window.onAssets&&onAssets()");
                } });
            }
        } }, 0);
        ui.postDelayed(new Runnable() { public void run() {
            if (!extracting) return;
            evalMenu("window.onExtract&&onExtract(" + Native.extractProgress() + ")");
            ui.postDelayed(this, 150);
        } }, 150);
    }

    /** The game's own title theme (extracted), on the launcher only. Ends, pauses 2 s, starts again. */
    void playTitleMusic(boolean on) {
        titleMusicWanted = on;
        if (!on) { if (titleMusic != null) { try { titleMusic.pause(); } catch (Exception ignored) {} } return; }
        File wav = new File(assetDir, "title.wav");
        if (!wav.exists() || extracting) return;
        try {
            if (titleMusic == null) {
                titleMusic = new android.media.MediaPlayer();
                titleMusic.setDataSource(wav.getAbsolutePath());
                titleMusic.setVolume(0.6f, 0.6f);
                titleMusic.prepare();
                titleMusic.setOnCompletionListener(new android.media.MediaPlayer.OnCompletionListener() {
                    public void onCompletion(final android.media.MediaPlayer mp) {
                        ui.postDelayed(new Runnable() { public void run() {
                            if (titleMusicWanted && titleMusic == mp && !started) { mp.seekTo(0); mp.start(); }
                        } }, 2000);
                    }
                });
            }
            if (!titleMusic.isPlaying()) titleMusic.start();
        } catch (Exception e) { if (titleMusic != null) titleMusic.release(); titleMusic = null; }
    }

    /** Key for border themes: the stage and its section. */
    int areaKey() { return Gb.area(); }
    String areaName() { return Gb.areaName(); }
    String clockText() { return Gb.clockText(); }

    // ------------------------------------------------------------------ RetroAchievements (0.14, softcore only)
    // The user: "Read the playbook and add softcore RA support" (Dual Playbook 13; Secret of Mana Dual 0.34's way, after
    // Portrait of Ruin Dual's): Ra.java drives native/ra.c (the login, the set at each game, the network, the messages);
    // this gives it the native calls, the preferences and the messages, and the login box. The frames are runFrame's own
    // (gbjni.c), and progress goes beside each state there.

    Ra ra;
    /** The Activity is in front (rc_client's pings and retries run from raTick while not in play). */
    volatile boolean resumed;

    /** The ROM in play: the Dual takes one ROM, so its file is enough (a new pick gets a new time), and a set isn't
     *  fetched again for the same file. */
    String romKey() { return romFile.length() + ":" + romFile.lastModified(); }

    final Ra.Core raCore = new Ra.Core() {
        public boolean init() { return Native.raInit(); }
        public void login(byte[] u, byte[] s, boolean token) { Native.raLogin(u, s, token); }
        public void logout() { Native.raLogout(); }
        public void load(String rom) { Native.raLoad(rom); }
        public void unload() { Native.raUnload(); }
        public void reset() { Native.raReset(); }
        public void idle() { Native.raIdle(); }
        public String[] next(int ms) { return Native.raNext(ms); }
        public void reply(int id, int status, byte[] body) { Native.raReply(id, status, body); }
        public byte[] poll() { return Native.raPoll(); }
        public byte[] user() { return Native.raUser(); }
        public byte[] game() { return Native.raGame(); }
        public byte[] list() { return Native.raList(); }
        public String agentClause() { return Native.raUserAgent(); }
    };

    final Ra.Store raStore = new Ra.Store() {
        public boolean flag(String k) { return prefs.getBoolean(k, false); }
        public void flag(String k, boolean v) { prefs.edit().putBoolean(k, v).apply(); }
        public String str(String k) { return prefs.getString(k, null); }
        public void str(String k, String v) {
            if (v == null) prefs.edit().remove(k).apply(); else prefs.edit().putString(k, v).apply();
        }
    };

    final Ra.Ui raUi = new Ra.Ui() {
        /** Cards over the game: only while a game runs (the menu says the rest). */
        public void card(String head, String title, String desc, String image) { if (started) game.showCard(head, title, desc, image); }
        public void say(String m) { evalMenu("window.say&&say(" + JSONObject.quote(Ra.plain(m)) + ")"); }
        public void refresh() { evalMenu("window.refresh&&refresh()"); }
    };

    /** Five times a second, the events as messages; once a second rc_client's pings and retries while no frames run
     *  (the menu, paused, the launcher, the app behind another). */
    int raTicks;
    final Runnable raTick = new Runnable() { public void run() {
        ra.pump();
        if (++raTicks % 5 == 0 && !(started && !menuOpen && resumed)) ra.idle();
        ui.postDelayed(this, 200);
    } };

    android.app.AlertDialog raDialog;

    /** SETTINGS > RETROACHIEVEMENTS > LOG IN: the player's RetroAchievements.org name and password, typed here (the
     *  password field never reaches the menu page). The password goes to Ra.login once and the field is cleared. */
    void showRaLogin() {
        if (raDialog != null) return;
        float dp = getResources().getDisplayMetrics().density;
        int padPx = (int) (20 * dp);
        android.widget.LinearLayout box = new android.widget.LinearLayout(this);
        box.setOrientation(android.widget.LinearLayout.VERTICAL);
        box.setPadding(padPx, padPx / 2, padPx, 0);
        android.widget.TextView note = new android.widget.TextView(this);
        note.setText("Your RetroAchievements.org account. The password is sent once, to retroachievements.org, and "
                + "not kept: the app keeps the login token it gets back. Softcore only.");
        note.setPadding(0, 0, 0, padPx / 2);
        final android.widget.EditText name = new android.widget.EditText(this);
        name.setHint("User name");
        name.setSingleLine(true);
        name.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        if (Build.VERSION.SDK_INT >= 26) name.setAutofillHints(View.AUTOFILL_HINT_USERNAME);
        name.setText(ra.savedName());
        final android.widget.EditText pass = new android.widget.EditText(this);
        pass.setHint("Password");
        pass.setSingleLine(true);
        pass.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        if (Build.VERSION.SDK_INT >= 26) pass.setAutofillHints(View.AUTOFILL_HINT_PASSWORD);
        box.addView(note);
        box.addView(name);
        box.addView(pass);
        final android.app.AlertDialog d = new android.app.AlertDialog.Builder(this,
                android.R.style.Theme_DeviceDefault_Dialog_Alert)
                .setTitle("RetroAchievements")
                .setView(box)
                .setPositiveButton("Log in", null)
                .setNegativeButton("Cancel", null)
                .create();
        d.setOnShowListener(new android.content.DialogInterface.OnShowListener() {
            public void onShow(android.content.DialogInterface di) {
                d.getButton(android.app.AlertDialog.BUTTON_POSITIVE).setOnClickListener(new View.OnClickListener() {
                    public void onClick(View v) {
                        String n = name.getText().toString().trim();
                        android.text.Editable e = pass.getText();
                        if (n.isEmpty() || e.length() == 0) return;
                        char[] pw = new char[e.length()];
                        e.getChars(0, e.length(), pw, 0);
                        e.clear();
                        ra.login(n, pw);   // wipes pw
                        d.dismiss();
                    }
                });
                (name.length() == 0 ? name : pass).requestFocus();
            }
        });
        d.setOnDismissListener(new android.content.DialogInterface.OnDismissListener() {
            public void onDismiss(android.content.DialogInterface di) {
                pass.getText().clear();
                raDialog = null;
                immersive();
                if (menuOpen) menu.requestFocus();
            }
        });
        d.getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_VISIBLE);
        raDialog = d;
        d.show();
    }

    /** The menu's view of RetroAchievements (Host.info's "ra"), its text in the game's letters (Ra.plain). Any thread. */
    JSONObject raJson() throws Exception {
        JSONObject r = new JSONObject();
        if (ra == null) return r;
        r.put("on", ra.on());
        String[] u = ra.userInfo();
        r.put("user", u != null ? Ra.plain(u[0]) : "");
        r.put("points", u != null ? u[1] : "");
        r.put("saved", Ra.plain(ra.savedName()));
        r.put("state", ra.user == Ra.USER_LOGGING_IN ? "busy" : ra.user == Ra.USER_FAILED ? "failed"
                : ra.user == Ra.USER_IN ? "in" : "none");
        r.put("err", Ra.plain(ra.userErr));
        String[] g = ra.gameInfo();
        if (g != null) { r.put("game", Ra.plain(g[0])); r.put("unlocked", g[1]); r.put("total", g[2]); }
        r.put("loading", ra.game == Ra.GAME_LOADING);
        r.put("noSet", ra.game == Ra.GAME_NO_SET);
        r.put("gameErr", ra.game == Ra.GAME_FAILED ? Ra.plain(ra.gameErr) : "");
        return r;
    }
}
