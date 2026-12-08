package com.jack.wl2dual;

import java.nio.ByteBuffer;

/** JNI entry points into libwl2dual.so (libretro-gambatte + glue in native/gbjni.c). */
public final class Native {
    static { System.loadLibrary("wl2dual"); }
    private Native() {}
    /** 0.17: a crash in native code writes its report to path before Android ends the app (native/crashlog.c). */
    public static native void crashInstall(String path);
    public static native int init(String sysDir, String saveDir);
    public static native int load(String romPath);
    public static native void unload();
    public static native void reset();
    public static native double fps();
    public static native double rate();
    /** gambatte_* core option (e.g. gambatte_gb_hwmode = GBA). */
    public static native void setOption(String key, String value);
    public static native void setOverclock(boolean on);
    /** Runs one frame; returns (w << 16 | h) when a new picture was copied into dst. */
    public static native int runFrame(int pad, ByteBuffer dst);
    public static final int WIDE_MAX = 64;
    /** Which core this library holds: 0 gambatte, 1 the static recompilation (native/recomp). */
    public static native int backend();
    /** WIDE VIEW: the size of picture to draw (the world at the original's zoom); runFrame's size follows, except on menus
     *  and one-screen rooms (160 x 144). 160 is off. Gambatte goes to 160 + 2 * WIDE_MAX wide and ignores the height. Between frames,
     *  on the emu thread. */
    public static native void view(int width, int height);
    /** ENEMIES AT THE EDGE (native/wake.c): 1 if the patch is in. The emulation thread, between frames. */
    public static native int wake(boolean on);
    public static final int PIC_W = 512, PIC_H = 288;
    public static native int audio(short[] out);
    /** CPU view ($0000-$FFFF, current banks), no side effects. */
    public static native int peek(int addr);
    public static native void poke(int addr, int value);
    /** "C6F1:2,D510:1" -> hex string of the bytes, in order. "w4:D400" reads WRAM bank 4, "s1:A000" save RAM bank 1 directly. */
    public static native String mem(String spec);
    /** The level map (WL2-RAM.md "Level map"): 96 rows x 160 blocks into out (15360 bytes). Returns the bytes written, 0 if none. */
    public static native int levelMap(byte[] out);
    /** VRAM banks 0+1 (0x4000) | BG palettes 64 | OBJ palettes 64 | OAM 160 | LCDC SCY SCX WY WX |
     *  64 displayed colours RGB888 (VIDEO_LEN bytes). Same layout as the extracted *.bin assets. */
    public static native void video(byte[] out);
    public static final int VIDEO_LEN = 0x4125 + 192;
    /** First-start asset extraction into dir (see native/extract.c). Call with the ROM freshly loaded. 0 = OK. */
    public static native int extract(String dir);
    /** 0-100 while extracting, 100 when done, -1 failed / idle. */
    public static native int extractProgress();
    public static native int sramLoad(String path);
    /** Writes the battery save if it changed (or always with force). 1 = written. */
    public static native int sramSave(String path, boolean force);
    /** States; RetroAchievements' counts (0.14) go beside each as "<path>.ra" and come back with it (native/ra.c). */
    public static native int stateSave(String path);
    public static native int stateLoad(String path);

    // RetroAchievements, softcore only (0.14; native/ra.c, rajni.c; Ra.java drives them)
    public static native boolean raInit();
    /** UTF-8 user and secret: a password (sent once by rc_client) or the token it gave back; the bytes are wiped here. */
    public static native void raLogin(byte[] user, byte[] secret, boolean token);
    public static native void raLogout();
    /** Hashes the ROM file, then asks for its set: off the UI thread. */
    public static native void raLoad(String romPath);
    public static native void raUnload();
    public static native void raReset();
    /** Pings and retries while no frames run. */
    public static native void raIdle();
    /** The next request, waiting up to waitMs: { id, url, post or null, content type or null }, or null. */
    public static native String[] raNext(int waitMs);
    /** status: HTTP status, or -2 when nothing came back. */
    public static native void raReply(int id, int status, byte[] body);
    /** "type\x1fid\x1fpoints\x1ftitle\x1fdescription\x1fframe\x1fbadge" (UTF-8), or null. */
    public static native byte[] raPoll();
    /** "user\x1ftoken\x1fsoftcore points" or empty. */
    public static native byte[] raUser();
    /** "game id\x1ftitle\x1funlocked\x1ftotal\x1fhash" or empty. */
    public static native byte[] raGame();
    /** The ACHIEVEMENTS page's list (ra.h wl2_ra_list), or empty. */
    public static native byte[] raList();
    public static native String raUserAgent();
}
