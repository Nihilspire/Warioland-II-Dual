/* extract.c - first-start capture for Wario Land 2 Dual. Powers the game on with no one watching, on blank save RAM:
 *   GBX_MUSIC   the title theme as a WAV (mono, 22050 Hz, 16-bit), trimmed: the launcher's music
 *   GBX_TITLE   the title screen as the hardware drew it (160 x 144 RGB565): the launcher's backdrop, the Link screen's logo
 *   GBX_CARD    VRAM bank 0's tiles ($8000-$97FF) and BG palettes on the Chapter 1 card: the game's font and scroll frame
 * The route waits on the game's own state ($C6F1 mode, $C6F2 screen; WL2-RAM.md), never on frame counts alone, and every
 * capture is checked before it is kept: the card must show "CHAPTER" in the game's tiles. Nothing is saved: the caller loads
 * the ROM with blank save RAM and unloads it afterwards. */
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "gbcore.h"
#include "libretro.h"

static int16_t abuf[16384];
static int16_t *rec; static size_t recN, recCap;     /* mono samples at the core rate */
static int recording;
static long frameNo;
static gbx_progress prog; static void *puser; static long pctFrames;

static int step(unsigned pad) {
  gb_set_pad(pad); gb_run(); frameNo++;
  int n = gb_audio(abuf, 16384);
  if (recording) {
    if (recN + n / 2 > recCap) { recCap = (recN + n / 2) * 2 + 65536; rec = realloc(rec, recCap * 2); }
    for (int i = 0; i + 1 < n; i += 2) rec[recN++] = (int16_t)((abuf[i] + abuf[i + 1]) / 2);
  }
  if (prog && frameNo % 60 == 0 && prog(frameNo * 99 / pctFrames > 99 ? 99 : (int)(frameNo * 99 / pctFrames), puser)) return -1;
  return 0;
}
static int run(int n, unsigned pad) { for (int i = 0; i < n; i++) if (step(pad)) return -1; return 0; }
static int mode(void) { return gb_peek(0xC6F1); }
static int screen(void) { return gb_peek(0xC6F2); }
/** Runs until the game shows mode m, screen s (either -1: any), pressing `press` for 2 frames every `every` frames.
 *  0 when there, -1 cancelled, -2 timed out. */
static int wait_for(int m, int s, int timeout, unsigned press, int every) {
  for (int i = 0; i < timeout; i++) {
    if ((m < 0 || mode() == m) && (s < 0 || screen() == s)) return 0;
    unsigned pad = press && every && i % every < 2 ? press : 0;
    if (step(pad)) return -1;
  }
  return -2;
}

/* Downmix done while recording; here: trim silence, low-pass + resample to 22050 Hz, wrap in a WAV header. */
static int emitMusic(gbx_sink sink, void *user, double rate) {
  size_t a = 0, z = recN;
  while (a < recN && abs(rec[a]) < 300) a++;
  while (z > a && abs(rec[z - 1]) < 300) z--;
  if (z - a < (size_t)(rate * 10)) return 0;             /* less than 10 s of music: something went wrong */
  z += (size_t)(rate * 1.5); if (z > recN) z = recN;     /* keep the last note's tail */
  double outRate = 22050, ratio = rate / outRate;
  size_t n = (size_t)((z - a) / ratio);
  uint8_t *w = malloc(44 + n * 2); int16_t *o = (int16_t *)(w + 44);
  for (size_t i = 0; i < n; i++) {
    double p = a + i * ratio; size_t k = (size_t)p; double f = p - k, acc = 0, wsum = 0;
    for (int t = -2; t <= 2; t++) {                     /* 5-tap triangle low-pass around the sample point */
      long q = (long)k + t; if (q < (long)a || q + 1 >= (long)z) continue;
      double s = rec[q] * (1 - f) + rec[q + 1] * f, wt = 3 - abs(t);
      acc += s * wt; wsum += wt;
    }
    double v = wsum ? acc / wsum : 0;
    if (i < 2205) v *= i / 2205.0;                       /* 0.1 s fade in */
    if (n - i < 22050) v *= (n - i) / 22050.0;           /* 1 s fade out */
    o[i] = (int16_t)(v > 32767 ? 32767 : v < -32768 ? -32768 : v);
  }
  uint32_t bytes = (uint32_t)(n * 2), r = (uint32_t)outRate;
  uint32_t h[11] = { 0x46464952, 36 + bytes, 0x45564157, 0x20746d66, 16, 0x00010001, r, r * 2, 0x00100002, 0x61746164, bytes };
  memcpy(w, h, 44);
  sink(GBX_MUSIC, w, 44 + n * 2, user);
  free(w);
  return 1;
}

/* The title screen picture, if it isn't one colour (a fade) */
static int emitTitle(gbx_sink sink, void *user) {
  int w; const uint16_t *p = gb_native(&w);
  if (w != 160) return 0;
  int colours = 0; uint16_t seen[8];
  for (int i = 0; i < 160 * 144 && colours < 8; i++) {
    int k; for (k = 0; k < colours && seen[k] != p[i]; k++) {}
    if (k == colours) seen[colours++] = p[i];
  }
  if (colours < 4) return 0;
  sink(GBX_TITLE, p, 160 * 144 * 2, user);
  return 1;
}

/* The Chapter 1 card: VRAM bank 0 $8000-$97FF and the BG palettes, kept only when the card reads CHAPTER (row 3, column 5 of
 * the BG map at $9800: the game's tile numbers 5F 48 5D 50 54 45 52, WL2-RAM.md "Font") */
static int emitCard(gbx_sink sink, void *user) {
  static const uint8_t chapter[7] = { 0x5F, 0x48, 0x5D, 0x50, 0x54, 0x45, 0x52 };
  for (int i = 0; i < 7; i++) if (gb_vram(0, 0x1800 + 3 * 32 + 5 + i) != chapter[i]) return 0;
  static uint8_t b[0x1800 + 64];
  for (int i = 0; i < 0x1800; i++) b[i] = (uint8_t)gb_vram(0, i);
  memcpy(b + 0x1800, gb_cgbpal(0), 64);
  sink(GBX_CARD, b, sizeof b, user);
  return 1;
}

int gb_extract(gbx_sink sink, gbx_progress progress, void *user) {
  prog = progress; puser = user; frameNo = 0; recN = 0; recording = 0;
  pctFrames = 2200 + 1320 + 4000;
  double rate = gb_rate();
  int err = 0, r;
  /* power on: the opening (screens $0A-$11), the logo ($12-$14), then the title with NEW GAME (mode 0, screen $06, about 35 s
   * in) while the title theme plays; after about 23 s there a demo starts (mode 7). WL2-RAM.md "Title" */
  if ((r = wait_for(0, 0x06, 4000, 0, 0))) { err = r == -1 ? -1 : -11; goto done; }
  if (run(60, 0)) { err = -1; goto done; }
  if (!emitTitle(sink, user)) { err = -12; goto done; }
  recording = 1;
  for (int i = 0; i < 1320 && mode() == 0 && screen() == 0x06; i++) if (step(0)) { err = -1; goto done; }
  recording = 0;
  if (!emitMusic(sink, user, rate)) { err = -10; goto done; }
  /* a new game (blank save RAM: START goes straight to the story) through the opening scenes to the Chapter 1 card */
  if ((r = wait_for(3, 0x0B, 8000, 1u << RETRO_DEVICE_ID_JOYPAD_START, 90))) { err = r == -1 ? -1 : -14; goto done; }
  if (run(40, 0)) { err = -1; goto done; }
  if (!emitCard(sink, user)) { err = -15; goto done; }
  if (progress) progress(100, user);
done:
  free(rec); rec = NULL; recN = recCap = 0; recording = 0;
  return err;
}
