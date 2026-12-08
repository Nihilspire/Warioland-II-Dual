package com.jack.wl2dual;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.security.MessageDigest;
import java.util.Random;
import java.util.zip.Deflater;

/** tests/save (0.20): SaveFile.java, the app's own file, on the PC's JVM. Args: the user's save, a work folder. */
public class SaveFileTest {
    static int ok, bad;
    static void check(String what, boolean c) { if (c) ok++; else bad++; System.out.println((c ? "ok   " : "FAIL ") + what); }

    /** RetroArch's RZIP as its rzip_stream writes it: "#RZIPv" + version + "#", u32 chunk size, u64 size, (u32, zlib) chunks. */
    static byte[] rzip(byte[] data, int version, int chunk) {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        o.write('#'); o.write('R'); o.write('Z'); o.write('I'); o.write('P'); o.write('v'); o.write(version); o.write('#');
        le(o, chunk, 4); le(o, data.length, 8);
        for (int at = 0; at < data.length; at += chunk) {
            Deflater d = new Deflater(6);
            d.setInput(data, at, Math.min(chunk, data.length - at)); d.finish();
            byte[] buf = new byte[chunk + 1024]; int n = d.deflate(buf); d.end();
            le(o, n, 4); o.write(buf, 0, n);
        }
        return o.toByteArray();
    }
    static void le(ByteArrayOutputStream o, long v, int n) { for (int i = 0; i < n; i++) o.write((int) (v >> (8 * i)) & 255); }

    static String md5(File f) throws Exception {
        if (!f.exists()) return "none";
        MessageDigest m = MessageDigest.getInstance("MD5"); byte[] d = m.digest(SaveFile.readAll(f, 1 << 24));
        StringBuilder s = new StringBuilder(); for (byte b : d) s.append(String.format("%02x", b)); return s.toString();
    }
    static void put(File f, byte[] b) throws Exception { FileOutputStream o = new FileOutputStream(f); o.write(b); o.close(); }
    static String hex(byte[] b, int n) { StringBuilder s = new StringBuilder(); for (int i = 0; i < n; i++) s.append(String.format("%02x", b[i] & 255)); return s.toString(); }

    public static void main(String[] a) throws Exception {
        byte[] user = SaveFile.readAll(new File(a[0]), 1 << 20);
        File w = new File(a[1]);
        check("the user's save is 32 KB", user.length == SaveFile.SIZE);

        // parse: sizes, footers, RZIP
        SaveFile.Parsed p = SaveFile.parse(user);
        check("a plain .srm is taken as it is", p.error == null && p.note == null && java.util.Arrays.equals(p.data, user));
        p = SaveFile.parse(new byte[0]);
        check("an empty file: " + p.error, "THE FILE IS EMPTY".equals(p.error));
        p = SaveFile.parse(new byte[8192]);
        check("8 KB (another game's size): " + p.error + " (" + p.note + ")", "NOT A WARIO LAND II SAVE".equals(p.error) && "8192 bytes".equals(p.note));
        p = SaveFile.parse(new byte[131072]);
        check("128 KB: refused", "NOT A WARIO LAND II SAVE".equals(p.error));
        byte[] foot = java.util.Arrays.copyOf(user, SaveFile.SIZE + 48);
        p = SaveFile.parse(foot);
        check("a 48-byte clock footer is left out: " + p.note, p.error == null && java.util.Arrays.equals(p.data, user) && p.note.contains("48 extra"));
        p = SaveFile.parse(java.util.Arrays.copyOf(user, SaveFile.SIZE + 65));
        check("65 extra bytes: refused", p.error != null);
        byte[] rz = rzip(user, 1, 131072);
        p = SaveFile.parse(rz);
        check("RZIP v1 (RetroArch's SAVERAM COMPRESSION), " + rz.length + " bytes, unpacked: " + p.note, p.error == null && java.util.Arrays.equals(p.data, user) && "RZIP".equals(p.note));
        p = SaveFile.parse(rzip(user, 1, 4096));
        check("RZIP v1 in 4 KB chunks", p.error == null && java.util.Arrays.equals(p.data, user));
        p = SaveFile.parse(rzip(foot, 1, 131072));
        check("RZIP v1 with a footer: " + p.note, p.error == null && java.util.Arrays.equals(p.data, user) && p.note.equals("RZIP, 48 extra bytes left out"));
        byte[] v2 = rzip(user, 2, 131072);
        p = SaveFile.parse(v2);
        check("RZIP v2 (zstd): " + p.error + " (" + p.note + ")", "TURN OFF SAVE COMPRESSION".equals(p.error) && p.data == null);
        byte[] cut = java.util.Arrays.copyOf(rz, rz.length - 10);
        p = SaveFile.parse(cut);
        check("RZIP cut short: " + p.error, "COMPRESSED FILE IS DAMAGED".equals(p.error));
        byte[] junk = rz.clone(); for (int i = 30; i < 60; i++) junk[i] ^= 0x5A;
        p = SaveFile.parse(junk);
        check("RZIP with damaged data: " + p.error, "COMPRESSED FILE IS DAMAGED".equals(p.error));
        // every message fits the menu's one-line toast (28 letters) and uses only the game's letters
        String[] msgs = { "THE FILE IS EMPTY", "NOT A WARIO LAND II SAVE", "TURN OFF SAVE COMPRESSION", "COMPRESSED FILE IS DAMAGED" };
        boolean fit = true; for (String m : msgs) fit &= m.length() <= 28 && m.matches("[A-Z0-9 .,/':%!&?\"+()=<>#*-]+");
        check("error messages fit the toast", fit);

        // the game's verdict, as gameKeeps compares it
        check("gameKeeps: bank 0 equal", SaveFile.gameKeeps(user, hex(user, SaveFile.BANK0)));
        byte[] one = user.clone(); one[0x407] ^= 1;
        check("gameKeeps: one byte rewritten", !SaveFile.gameKeeps(one, hex(user, SaveFile.BANK0)));
        check("gameKeeps: nothing read (no ROM)", !SaveFile.gameKeeps(user, "") && !SaveFile.gameKeeps(user, null));

        // the exported file's name
        check("export name from the ROM's", SaveFile.exportName("Wario Land II (USA, Europe) (SGB Enhanced) (GB Compatible).gbc").equals(SaveFile.DEFAULT_NAME));
        check("export name: wl2.gbc -> wl2.srm", SaveFile.exportName("wl2.gbc").equals("wl2.srm"));
        check("export name from a picker's id (msf:73883)", SaveFile.exportName("msf:73883").equals(SaveFile.DEFAULT_NAME));
        check("export name with no ROM name", SaveFile.exportName(null).equals(SaveFile.DEFAULT_NAME) && SaveFile.exportName("rom").equals(SaveFile.DEFAULT_NAME));

        // set aside: the save and every state go together (a state holds save RAM)
        SaveFile.deleteTree(w); w.mkdirs();
        File files = new File(w, "files"), states = new File(w, "states"), root = new File(files, SaveFile.BACKUPS);
        files.mkdirs(); states.mkdirs();
        File srm = new File(files, "wl2.srm");
        byte[] old = user.clone(); old[5] ^= 0x33;            // "the player's own save"
        put(srm, old);
        String[] names = { "auto.st", "auto.st.ra", "auto.png", "slot1.st", "slot1.png", "stage.st", "quick.st" };
        Random r = new Random(1);
        for (String n : names) { byte[] b = new byte[1000 + r.nextInt(5000)]; r.nextBytes(b); put(new File(states, n), b); }
        String before = md5(srm); String[] stBefore = new String[names.length];
        for (int i = 0; i < names.length; i++) stBefore[i] = md5(new File(states, names[i]));
        long t0 = 1765200000000L;
        File aside = SaveFile.setAside(srm, states, root, "before import", t0);
        check("set aside into " + aside.getName(), aside != null && aside.getParentFile().equals(root) && aside.getName().endsWith(" before import"));
        check("the old save is gone from its place", !srm.exists());
        String[] left = states.list();
        check("no state left behind (CONTINUE can't bring the old save back)", left != null && left.length == 0);
        boolean same = md5(new File(aside, "wl2.srm")).equals(before);
        for (int i = 0; i < names.length; i++) same &= md5(new File(aside, "states/" + names[i])).equals(stBefore[i]);
        check("the save and all 7 state files kept byte for byte", same);
        SaveFile.writeSave(srm, user);
        check("the imported save written", md5(srm).equals(md5(new File(a[0]))) && !new File(srm.getPath() + ".tmp").exists());
        put(new File(states, "auto.st"), new byte[] { 1, 2, 3 });   // played a little after the import
        File second = SaveFile.setAside(srm, states, root, "before import", t0 + 60000);
        check("a second import keeps the first folder untouched", md5(new File(aside, "wl2.srm")).equals(before)
                && md5(new File(second, "wl2.srm")).equals(md5(new File(a[0]))) && new File(second, "states/auto.st").length() == 3);
        // nothing there: no folder made
        File empty = new File(w, "empty"); new File(empty, "states").mkdirs();
        check("set aside with no save and no states: nothing made", SaveFile.setAside(new File(empty, "wl2.srm"), new File(empty, "states"), new File(empty, "b"), "x", t0) == null && !new File(empty, "b").exists());
        // two in the same second get their own folders; prune keeps the newest
        File r2 = new File(w, "prune");
        for (int i = 0; i < 5; i++) { put(srm, user); SaveFile.setAside(srm, states, r2, "before import", t0 + i * 1000L); }
        put(srm, user); File dup = SaveFile.setAside(srm, states, r2, "before import", t0 + 4000L);
        check("same second: a new folder (" + dup.getName() + ")", dup.getName().endsWith(" 2") && r2.list().length == 6);
        SaveFile.prune(r2, 3);
        String[] kept = r2.list(); java.util.Arrays.sort(kept);
        check("prune keeps the newest 3: " + String.join(" | ", kept), kept.length == 3 && kept[2].equals(dup.getName()));

        System.out.println(ok + " ok, " + bad + " failed");
        System.exit(bad == 0 ? 0 : 1);
    }
}
