/* wake.c - enemies wake at WIDE VIEW's outer edge (WL2-RAM.md "Spawning").
 *
 * The game wakes objects when the background streamer draws a new column 16 px past the screen's edge: the dispatcher
 * (0B:4000) streams the column (0B:42DC right, 0B:423E left) and then scans that column of the object map for objects
 * waiting there (0B:43CD, from 0B:4046 and 0B:4060). So in the wide sides enemies appeared out of nothing 16-48 px in.
 *
 * The patch keeps the game's own scan and adds a second one further out: the two calls go to a small routine in bank
 * $0B's unused space (0B:5A00 / 0B:5A30) that calls the scan, moves the streamed column's X ($C63A-$C63B) out by the
 * wide picture's side on that side, scans again, and puts X back. Objects can only wake earlier, never later: one that
 * finds no free slot (8 slots, 3E:4000) stays waiting in the map as it always did, and the game's own scan still comes
 * by. The ROM's bytes are checked before anything changes and put back when it's off; a patch isn't in save states
 * (it's in the core's ROM), so it's applied after every load. */
#include <string.h>
#include "gbcore.h"

unsigned char *gbx_romall(void);

#define BANK 0x0B
#define AT(a) ((size_t)BANK * 0x4000 + ((a) - 0x4000))
static const uint8_t CALL_SCAN[3] = { 0xCD, 0xCD, 0x43 };          /* call $43CD at 0B:4046 and 0B:4060 */
static const uint8_t CALL_RIGHT[3] = { 0xCD, 0x00, 0x5A }, CALL_LEFT[3] = { 0xCD, 0x30, 0x5A };
/* 0B:5A00, right: scan; X += R; unless X >= $A00 (past the stage's last column) scan again; X -= R */
static const uint8_t RIGHT[] = {
  0xCD, 0xCD, 0x43,             /* 5A00 call $43CD        the game's own scan                 */
  0x21, 0x3B, 0xC6,             /* 5A03 ld hl,$C63B       X, low byte                         */
  0x7E, 0xC6, 0x00, 0x77,       /* 5A06 ld a,(hl); add a,R (5A08); ld (hl),a                  */
  0x2B, 0x7E, 0xCE, 0x00, 0x77, /* 5A0A dec hl; ld a,(hl); adc a,0; ld (hl),a                 */
  0xFE, 0x0A, 0x30, 0x03,       /* 5A0F cp $0A; jr nc,+3                                      */
  0xCD, 0xCD, 0x43,             /* 5A13 call $43CD        the same scan further out           */
  0x21, 0x3B, 0xC6,             /* 5A16 ld hl,$C63B                                           */
  0x7E, 0xD6, 0x00, 0x77,       /* 5A19 ld a,(hl); sub R (5A1B); ld (hl),a                    */
  0x2B, 0x7E, 0xDE, 0x00, 0x77, /* 5A1D dec hl; ld a,(hl); sbc a,0; ld (hl),a                 */
  0xC9                          /* 5A22 ret                                                   */
};
/* 0B:5A30, left: scan; X -= L; unless that went below 0 scan again; X += L */
static const uint8_t LEFT[] = {
  0xCD, 0xCD, 0x43,             /* 5A30 call $43CD                                            */
  0x21, 0x3B, 0xC6,             /* 5A33 ld hl,$C63B                                           */
  0x7E, 0xD6, 0x00, 0x77,       /* 5A36 ld a,(hl); sub L (5A38); ld (hl),a                    */
  0x2B, 0x7E, 0xDE, 0x00, 0x77, /* 5A3A dec hl; ld a,(hl); sbc a,0; ld (hl),a                 */
  0x38, 0x03,                   /* 5A3F jr c,+3           below the stage's first column      */
  0xCD, 0xCD, 0x43,             /* 5A41 call $43CD                                            */
  0x21, 0x3B, 0xC6,             /* 5A44 ld hl,$C63B                                           */
  0x7E, 0xC6, 0x00, 0x77,       /* 5A47 ld a,(hl); add a,L (5A49); ld (hl),a                  */
  0x2B, 0x7E, 0xCE, 0x00, 0x77, /* 5A4B dec hl; ld a,(hl); adc a,0; ld (hl),a                 */
  0xC9                          /* 5A50 ret                                                   */
};
static const unsigned R_IMM[2] = { 0x5A08, 0x5A1B }, L_IMM[2] = { 0x5A38, 0x5A49 };

static int wanted, applied;

static int rom_ok(const uint8_t *r, size_t n) {
  if (!r || n < AT(0x5A60)) return 0;
  /* the game's two calls (or ours, already in), and the space for the routines unused */
  int calls = (!memcmp(r + AT(0x4046), CALL_SCAN, 3) || !memcmp(r + AT(0x4046), CALL_RIGHT, 3)) &&
              (!memcmp(r + AT(0x4060), CALL_SCAN, 3) || !memcmp(r + AT(0x4060), CALL_LEFT, 3));
  int free_ = 1;
  for (unsigned a = 0x5A00; a < 0x5A60 && free_; a++) {
    uint8_t v = r[AT(a)];
    free_ = v == 0 || (a < 0x5A00 + sizeof RIGHT && v == RIGHT[a - 0x5A00]) || (a >= 0x5A30 && a < 0x5A30 + sizeof LEFT && v == LEFT[a - 0x5A30])
            || a == R_IMM[0] || a == R_IMM[1] || a == L_IMM[0] || a == L_IMM[1];
  }
  return calls && free_;
}

/** Puts the patch in (on) or takes it out, as far as this ROM allows. 1 if it's in. */
static int apply(int on) {
  size_t n; const uint8_t *orig = gb_rom(&n);
  uint8_t *r = gbx_romall();
  if (!r || !orig || n < AT(0x5A60) || !rom_ok(orig, n) || !rom_ok(r, n)) return applied = 0;
  if (on) {
    memcpy(r + AT(0x5A00), RIGHT, sizeof RIGHT);
    memcpy(r + AT(0x5A30), LEFT, sizeof LEFT);
    memcpy(r + AT(0x4046), CALL_RIGHT, 3);
    memcpy(r + AT(0x4060), CALL_LEFT, 3);
  } else {                                     /* back to the game's own bytes */
    memcpy(r + AT(0x4046), orig + AT(0x4046), 3);
    memcpy(r + AT(0x4060), orig + AT(0x4060), 3);
    memcpy(r + AT(0x5A00), orig + AT(0x5A00), 0x60);
  }
  return applied = on;
}

/** The option: ENEMIES AT THE EDGE. Returns whether the patch is in. */
int gb_wake(int on) { wanted = on; return apply(on); }
/** After a ROM load (the core's ROM is fresh): put it back in if wanted. */
void gb_wake_reload(void) { applied = 0; if (wanted) apply(1); }
/** How much further out, each side, from WIDE VIEW's picture (0 = the game's own distance). Each frame. */
void gb_wake_px(int right, int left) {
  if (!applied) return;
  uint8_t *r = gbx_romall();
  if (!r) return;
  right = right < 0 ? 0 : right > 255 ? 255 : right;
  left = left < 0 ? 0 : left > 255 ? 255 : left;
  r[AT(R_IMM[0])] = r[AT(R_IMM[1])] = (uint8_t)right;
  r[AT(L_IMM[0])] = r[AT(L_IMM[1])] = (uint8_t)left;
}
int gb_wake_on(void) { return applied; }
