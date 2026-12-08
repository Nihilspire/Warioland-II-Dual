package com.jack.wl2dual;

/** tests/audio/run.sh (0.18): AudioOut.bufferBytes, the size asked of AudioTrack. The MagicX One35 closed on START with
 *  "Invalid audio buffer size": 0.17 asked for 10485 bytes at 32768 Hz (80 ms, not a whole number of 4-byte frames). */
public class BufferTest {
    public static void main(String[] a) {
        int checks = 0, fails = 0;
        int[] rates = { 32768, 22050, 44100, 48000, 11025, 8000, 96000 };
        int[] mins = { -2, -1, 0, 1, 2, 3, 1000, 3001, 3528, 10485, 10486, 20000 };
        for (int r : rates) for (int m : mins) {
            int b = AudioOut.bufferBytes(r, m);
            boolean ok = b % 4 == 0 && b >= r * 4 * 80 / 1000 && (m <= 0 || b >= m * 2) && b < r * 4 * 80 / 1000 + 4 + Math.max(0, m * 2);
            checks++; if (!ok) { fails++; System.out.println("FAIL rate " + r + " min " + m + ": " + b); }
        }
        int one35 = AudioOut.bufferBytes(32768, -2);
        checks++; if (one35 != 10488) { fails++; System.out.println("FAIL the One35's case: " + one35); }
        else System.out.println("ok   the One35's case (32768 Hz, no usable minimum): 10488 bytes, 2622 frames (0.17: 10485)");
        System.out.println(checks + " checks, " + fails + " failed");
        System.exit(fails == 0 ? 0 : 1);
    }
}
