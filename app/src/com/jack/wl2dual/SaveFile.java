package com.jack.wl2dual;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.text.SimpleDateFormat;
import java.util.Arrays;
import java.util.Date;
import java.util.Locale;
import java.util.zip.Inflater;

/**
 * IMPORT SAVE and EXPORT SAVE (0.20; the user: "Can I import retroarch srm saves", then "Yes build ... Secret of mana had an
 * issue with importing so make sure wario doesn't"). Plain Java, no Android classes: tests/save runs it on the PC.
 *
 * What Secret of Mana Dual learned (porting-log 0.32 and 0.38), and how this follows it:
 * - **Judge a save the way the game does, never by its empty bytes.** Snes9x fills unused battery RAM with 0x60, and a check
 *   built from one emulator's files refused another's. Here the game itself is the judge: MainActivity boots the file in
 *   the core for 120 frames (the game checks its save within 20) and the file is taken only if the game leaves save RAM
 *   bank 0, where it keeps the save, exactly as it was. A part that fails the game's own checks gets rewritten by it, so a
 *   blank, damaged or other game's file is refused. Bank 1 is scratch (the game redraws it and keeps the progress); banks
 *   2 and 3 are checked by the game too, and when they fail it resets the progress in bank 0, so bank 0 is the verdict
 *   for the whole file (tests/save/verdict.py: an 8 KB save padded to 32 KB, with 00 or Snes9x's 0x60, is refused).
 * - **RetroArch can compress .srm files** (SAVERAM COMPRESSION: RZIP). Version 1 (zlib) is opened here; version 2
 *   (zstd) is named so the player can turn compression off.
 * - **Save states carry the save RAM.** CONTINUE or any state made before the import would put the old save back in
 *   memory, and the next battery write would put it over the imported file. So the import sets the old save and every
 *   state aside together, in one folder (`files/save-backups/<time>`; the newest 3 kept), a safety copy
 *   with no menu row.
 * - **Import from the launcher only:** a running game would write its own save over the new one.
 */
final class SaveFile {
    static final int SIZE = 0x8000;           // MBC5 with 4 banks of 8 KB, the whole battery RAM, as gambatte and RetroArch write it
    static final int BANK0 = 0x2000;          // where the game keeps its save (the rest is the unpacked level)
    static final int MAX_FOOTER = 64;         // some emulators add a clock footer (48 bytes) even for cartridges without one
    static final int CHECK_FRAMES = 120;
    static final String DEFAULT_NAME = "Wario Land II (USA, Europe) (SGB Enhanced) (GB Compatible).srm";

    /** The file as the core takes it, or why not. */
    static final class Parsed {
        byte[] data;            // SIZE bytes, or null
        String error;           // short, in the game's letters: the menu's toast is one line (28 letters at most)
        String note;            // what was done to it ("RZIP", "48 extra bytes left out"), or null
    }

    static Parsed parse(byte[] in) {
        Parsed p = new Parsed();
        if (in == null || in.length == 0) { p.error = "THE FILE IS EMPTY"; return p; }
        byte[] b = in;
        if (isRzip(in)) {
            int v = in[6] & 255;
            if (v != 1) { p.error = "TURN OFF SAVE COMPRESSION"; p.note = "RZIP version " + v + " (zstd)"; return p; }
            try { b = unrzip(in); }
            catch (Exception e) { p.error = "COMPRESSED FILE IS DAMAGED"; return p; }
            p.note = "RZIP";
        }
        if (b.length < SIZE || b.length > SIZE + MAX_FOOTER) { p.error = "NOT A WARIO LAND II SAVE"; p.note = b.length + " bytes"; return p; }
        if (b.length > SIZE) p.note = (p.note == null ? "" : p.note + ", ") + (b.length - SIZE) + " extra bytes left out";
        p.data = Arrays.copyOf(b, SIZE);
        return p;
    }

    static boolean isRzip(byte[] b) {
        return b.length >= 20 && b[0] == '#' && b[1] == 'R' && b[2] == 'Z' && b[3] == 'I' && b[4] == 'P' && b[5] == 'v' && b[7] == '#';
    }

    /** RetroArch's RZIP: "#RZIPv" version "#", u32 chunk size, u64 total, then (u32 length, zlib stream) chunks. */
    static byte[] unrzip(byte[] b) throws Exception {
        long total = le(b, 12, 8);
        if (total < 0 || total > 16 << 20) throw new Exception("size");
        ByteArrayOutputStream o = new ByteArrayOutputStream((int) total);
        int i = 20;
        byte[] buf = new byte[65536];
        while (i + 4 <= b.length && o.size() < total) {
            int n = (int) le(b, i, 4); i += 4;
            if (n <= 0 || i + n > b.length) throw new Exception("chunk");
            Inflater inf = new Inflater();
            inf.setInput(b, i, n);
            while (!inf.finished()) {
                int k = inf.inflate(buf);
                if (k == 0 && (inf.needsInput() || inf.needsDictionary())) throw new Exception("truncated");
                o.write(buf, 0, k);
            }
            inf.end();
            i += n;
        }
        if (o.size() != total) throw new Exception("total");
        return o.toByteArray();
    }

    private static long le(byte[] b, int at, int n) { long v = 0; for (int k = n - 1; k >= 0; k--) v = v << 8 | (b[at + k] & 255); return v; }

    /** The game's verdict: bank 0 after the check boot (hex, from Native.mem "s0:A000:8192") equal to the file's. */
    static boolean gameKeeps(byte[] data, String bank0Hex) {
        if (bank0Hex == null || bank0Hex.length() != BANK0 * 2) return false;
        for (int i = 0; i < BANK0; i++)
            if (Integer.parseInt(bank0Hex.substring(i * 2, i * 2 + 2), 16) != (data[i] & 255)) return false;
        return true;
    }

    /** The exported file's name: RetroArch looks for "<the ROM's name>.srm" beside its own saves. */
    static String exportName(String romName) {
        if (romName == null) return DEFAULT_NAME;
        String n = romName.trim();
        int dot = n.lastIndexOf('.');
        if (dot <= 0 || n.contains(":") || n.contains("/")) return DEFAULT_NAME;    // "msf:73883": a picker's id, not a name
        return n.substring(0, dot) + ".srm";
    }

    // ------------------------------------------------------------------ the old save and its states, set aside together

    static final String BACKUPS = "save-backups";

    /** Moves the battery save and every file in stateDir into a new folder under root; returns it (null if nothing). */
    static File setAside(File srm, File stateDir, File root, String why, long now) throws Exception {
        File[] states = stateDir.listFiles();
        boolean any = srm.exists() || (states != null && states.length > 0);
        if (!any) return null;
        File d = new File(root, new SimpleDateFormat("yyyy-MM-dd HH-mm-ss", Locale.US).format(new Date(now)) + " " + why);
        for (int k = 2; d.exists(); k++) d = new File(root, d.getName() + " " + k);
        File ds = new File(d, "states");
        if (!ds.mkdirs()) throw new Exception("no backup folder");
        if (srm.exists()) move(srm, new File(d, srm.getName()));
        if (states != null) for (File f : states) if (f.isFile()) move(f, new File(ds, f.getName()));
        return d;
    }

    /** Keeps the newest n folders. */
    static void prune(File root, int n) {
        File[] ds = root.listFiles();
        if (ds == null || ds.length <= n) return;
        Arrays.sort(ds, new java.util.Comparator<File>() { public int compare(File a, File b) { return b.getName().compareTo(a.getName()); } });
        for (int i = n; i < ds.length; i++) deleteTree(ds[i]);
    }

    /** Writes the save through a temporary file, so a failed write leaves the old one. */
    static void writeSave(File srm, byte[] data) throws Exception {
        File tmp = new File(srm.getPath() + ".tmp");
        FileOutputStream o = new FileOutputStream(tmp);
        o.write(data);
        o.getFD().sync();
        o.close();
        if (!tmp.renameTo(srm)) { srm.delete(); if (!tmp.renameTo(srm)) throw new Exception("rename"); }
    }

    static byte[] readAll(File f, int max) throws Exception {
        FileInputStream in = new FileInputStream(f);
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        byte[] buf = new byte[65536]; int n;
        while ((n = in.read(buf)) > 0) { o.write(buf, 0, n); if (o.size() > max) break; }
        in.close();
        return o.toByteArray();
    }

    private static void move(File a, File b) throws Exception {
        if (a.renameTo(b)) return;
        FileInputStream in = new FileInputStream(a); FileOutputStream o = new FileOutputStream(b);
        byte[] buf = new byte[65536]; int n;
        while ((n = in.read(buf)) > 0) o.write(buf, 0, n);
        in.close(); o.close();
        if (!a.delete()) throw new Exception("could not move " + a.getName());
    }

    static void deleteTree(File f) {
        File[] c = f.listFiles();
        if (c != null) for (File x : c) deleteTree(x);
        f.delete();
    }
}
