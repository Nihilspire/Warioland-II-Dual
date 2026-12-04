package com.jack.wl2dual;

/** Game Boy constants: libretro joypad bits, Wario Land II (USA, Europe) RAM/ROM addresses (see WL2-RAM.md). */
final class Gb {
    private Gb() {}

    // RETRO_DEVICE_ID_JOYPAD_* bits
    static final int B = 1, Y = 1 << 1, SELECT = 1 << 2, START = 1 << 3, UP = 1 << 4, DOWN = 1 << 5,
            LEFT = 1 << 6, RIGHT = 1 << 7, A = 1 << 8;
    static final String[] BUTTON_NAMES = { "UP", "DOWN", "LEFT", "RIGHT", "B", "A", "SELECT", "START", "TURBO B", "TURBO A", "MENU", "FAST", "SAVE", "LOAD", "LINK PANEL" };
    static final int[] BUTTON_BITS = { UP, DOWN, LEFT, RIGHT, B, A, SELECT, START, 0, 0, 0, 0, 0, 0, 0 };

    // Wario Land II RAM (WRAM bank 0 at C000-CFFF; D000-DFFF is bank 1 when read through peek in play)
    static final int STATE = 0xC6F1,                 // 0 title, 1 stage select, 2 story scene, 3 stage, 5 Select menu, 0x0A end of stage
            SUB = 0xC6F2,                            // in a stage: 0x11 / 0x21 / 0x31 / 0x41 while playing
            STAGE = 0xD510,                          // 0x00-0x31 the 50 stories, 0x32 Time Attack, 0x33 Flagman D-D
            COINS = 0xD50B,                          // total coins: D50B ten-thousands, D50C thousands+hundreds, ... (WL2-RAM.md)
            TREASURES = 0xD504,                      // 7 bytes of found-treasure bits
            UNLOCKED = 0xD51A,                       // 7 bytes, stage bits: open on the stage select
            CLEARED = 0xD522,                        // 7 bytes, stage bits: cleared
            CAM_Y = 0xFFAD, CAM_X = 0xFFAF,          // 16-bit big-endian camera
            WARIO_Y = 0xD53A, WARIO_X = 0xD53C,      // 16-bit big-endian
            SECTION = 0xC674;                        // camera page limits: C674 y end, C675 y start, C676 x start, C677 x end

    static final long ROM_CRC = 0x047BDF80L;          // Wario Land II (USA, Europe) (SGB Enhanced) (GB Compatible), whole file

    /** "CGBWARIOLAND2" in the cartridge header. */
    static boolean isWl2(byte[] rom) {
        try { return rom.length > 0x150 && new String(rom, 0x134, 13, "ISO-8859-1").equals("CGBWARIOLAND2"); } catch (Exception e) { return false; }
    }

    /** In a stage, playing (not a story scene, the stage card, a menu or the end of the stage). */
    static boolean inGame() { return Native.peek(STATE) == 3 && (Native.peek(SUB) & 0x0F) == 1; }

    static int stage() { return Native.peek(STAGE); }
    /** Border themes stay put per stage and section (the camera's page limits change at each door). */
    static int area() { return stage() << 8 | Native.peek(SECTION + 2) << 4 | Native.peek(SECTION + 1); }
    static String areaName() { return ""; }
    static String clockText() { return ""; }
}
