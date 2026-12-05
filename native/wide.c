/* wide.c - WIDE VIEW for Wario Land II: the level carried on beside the Game Boy's picture, as wide as the screen
 * (WL2-RAM.md "Widescreen").
 *
 * The game runs as it always does and the real 160 x 144 picture stays exact. Around it, for the same frame:
 * - the level, from the game's own map: save RAM banks 1-3 hold the unpacked level, 256 bytes a row, columns 0-159 the
 *   16 x 16 blocks; WRAM $C400 + block*4 the four tiles and bank 4 $D400 + block*4 their CGB attributes (bit 7 of a block
 *   is a flag the drawing ignores, as the game's own decoder does); live VRAM tiles and palettes;
 * - only the current section: the camera's page limits $C674-$C677, past which the game never shows anything;
 * - the objects (8 slots at $C000): taken when the game builds its draw list (08:72B1) and handed to the picture at the
 *   OAM DMA that shows them ($FFE8), so they are on the same frame as the middle. Their sprite lists are read from the ROM;
 * - lines the game scrolls on their own (the track under the train in 4-1 and ?2-3, the clouds over its roof) carry on
 *   from the hardware's own BG map, which wraps at 256 as their pattern does. gbx_lineregs (the core's per-line record)
 *   says which those are: the level is the scroll most lines share (0.16), the rest are bands.
 * The coin counter (the window, bottom right) moves to the wide picture's corner.
 * Screens that aren't a level (title, map, cards, scenes, menus) stay the real picture. */
#include <stdlib.h>
#include <string.h>
#include "gbcore.h"

unsigned gbx_color(unsigned bgr15);
const unsigned char *gbx_wram(void);
const unsigned char *gbx_vram(void);
extern unsigned char gbx_hookbits[8192];
extern int gbx_hook_on;
extern unsigned char gbx_lineregs[144][8];
extern uint16_t gbx_linepal[144][64];      /* the colours each line used (RGB565, as displayed): BG 0-31, OBJ 32-63 */
extern unsigned gbx_linegen[144];          /* VRAM writes so far as each line started */
extern unsigned char gbx_vram0[0x4000];     /* VRAM as line 0 started */

#define PIC_W (160 + 2 * GB_WIDE_MAX)
static const uint8_t *rom; static size_t romn;
static const uint8_t *wram, *vram, *sram; static size_t sramn;
static int view_w = 160, last_wide, shown_left, shown_top, shown_bg_out;

static inline unsigned rom8(unsigned bank, unsigned addr) {
  if (addr >= 0x8000) return 0xFF;
  size_t o = addr < 0x4000 ? addr : bank * (size_t)0x4000 + addr - 0x4000;
  return o < romn ? rom[o] : 0xFF;
}
static inline unsigned rom16(unsigned bank, unsigned addr) { return rom8(bank, addr) | rom8(bank, addr + 1) << 8; }
static inline int clamp(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }
#define W0(a) (wram[(a) - 0xC000])            /* WRAM bank 0, C000-CFFF */
static inline unsigned hram(unsigned a) { return (unsigned)gb_peek(a); }

/* ---- the objects, by frame ---- */
typedef struct { uint8_t flags, sy, sx, frame, attr, bank; uint16_t table, x, y; } Obj;
typedef struct { Obj o[8]; int n, valid; } Objs;
static Objs pending, visible;
#ifdef GBX_TRACE
static int spawns_ok, spawns_full;
#endif

/** The CPU reached one of the addresses below, before running the instruction there. */
void gbx_hook(unsigned pc, unsigned bank, unsigned bc, unsigned de, unsigned hl, unsigned sp) {
  (void)bc; (void)de; (void)hl; (void)sp;
  if (pc == 0x72B1 && bank == 8) {        /* the draw list is built: each slot's screen position, frame and sprite table */
    const uint8_t *w = gbx_wram();       /* not the frame's pointer: this can run before the first frame is drawn */
    if (!w) return;
    pending.n = 0;
    unsigned sprite_bank = (w[0x602] & 0x80) ? 0x39 : 0x2F;      /* 00:378F */
    for (int i = 0; i < 8; i++) {
      const uint8_t *s = w + 0x20 * i;
      if (!s[0]) continue;
      Obj *o = &pending.o[pending.n++];
      o->flags = s[0]; o->y = (uint16_t)(s[3] | s[4] << 8); o->x = (uint16_t)(s[5] | s[6] << 8);
      o->sy = s[0xE]; o->sx = s[0xF]; o->frame = s[0x10]; o->attr = s[0x11];
      o->table = (uint16_t)(s[0x12] | s[0x13] << 8); o->bank = (uint8_t)sprite_bank;
    }
    pending.valid = 1;
  } else if (pc == 0xFFE8) {              /* LDH (FF46),A: this OAM is what the next picture shows */
    visible = pending;
  }
#ifdef GBX_TRACE
  else if (bank == 0x3E && pc == 0x4033) spawns_ok++;      /* 3E:4000 found a free object slot */
  else if (bank == 0x3E && pc == 0x4032) spawns_full++;    /* ... none free: the object stays waiting in the map */
#endif
}
static void hook_set(int on) {
  memset(gbx_hookbits, 0, sizeof gbx_hookbits);
  if (on) { gbx_hookbits[0x72B1 >> 3] |= 1 << (0x72B1 & 7); gbx_hookbits[0xFFE8 >> 3] |= 1 << (0xFFE8 & 7); }
#ifdef GBX_TRACE
  if (on) { gbx_hookbits[0x4032 >> 3] |= 1 << (0x4032 & 7); gbx_hookbits[0x4033 >> 3] |= 1 << (0x4033 & 7); }
#endif
  gbx_hook_on = on;
}
#ifdef GBX_TRACE
/** Test builds: objects woken and wake-ups that found every slot taken, since the last call. */
void gb_wide_spawns(int *ok, int *full) { *ok = spawns_ok; *full = spawns_full; spawns_ok = spawns_full = 0; }
#endif
/** A state was loaded or the game restarted: nothing noted so far holds. */
void gb_wide_reset(void) {
  last_wide = 0;
  pending.n = visible.n = 0; pending.valid = visible.valid = 0;
}

/* ---- the level ---- */
/** Block at map row r, column c (16 px each), or -1 off the map. Rows: save RAM bank 1 + r/32. */
static inline int block_at(int r, int c) {
  if (r < 0 || c < 0 || c >= 160 || r >= 96) return -1;
  return sram[(size_t)(1 + r / 32) * 0x2000 + (r % 32) * 0x100 + c] & 0x7F;
}
static inline unsigned tile_data(int lcdc, unsigned tile, unsigned attr) {
  return ((lcdc & 16) ? tile * 16 : 0x1000 + (int8_t)tile * 16) + ((attr & 8) ? 0x2000 : 0);
}
/** Tile and attribute at world tile tx,ty; 0 off the map. */
static inline int world_tile(int tx, int ty, unsigned *tile, unsigned *attr) {
  int b = block_at(ty >> 1, tx >> 1);
  if (b < 0) return 0;
  unsigned q = (unsigned)((ty & 1) * 2 + (tx & 1));
  *tile = wram[0x400 + b * 4 + q]; *attr = wram[0x4000 + 0x400 + b * 4 + q];
  return 1;
}

/* ---- the frame ---- */
typedef struct { int x0, y0, x1, y1; } Box;
static uint8_t lines[144][8];
static uint16_t pals[144][64];

/* VRAM as each line saw it: VRAM as line 0 started, with the frame's logged writes replayed up to that line's start. The
 * game copies animated tiles (waterfalls, electric blocks) partway down the picture, so VRAM at the frame's end is a step
 * ahead of the top lines. */
extern unsigned gbx_vramgen;
extern unsigned short gbx_vramlog[16384];
extern unsigned char gbx_vramlogv[16384];
static uint8_t replay[0x4000];
static unsigned replayed;
static int replaying;
static void vram_begin(void) {
  replaying = gbx_linegen[143] != 0;
  if (replaying) { memcpy(replay, gbx_vram0, sizeof replay); replayed = 0; }
}
static const uint8_t *vram_at_line(int y) {
  if (!replaying) return gbx_vram0;
  unsigned g = gbx_linegen[y];
  if (g > 16384) return gbx_vram();          /* more writes than the log keeps: as it is now */
  for (; replayed < g; replayed++) replay[gbx_vramlog[replayed] & 0x3FFF] = gbx_vramlogv[replayed];
  return replay;
}

/** Is the hardware drawing this map? Visible tiles of the camera's lines against the model; a majority tolerates the
 *  odd object drawn into the BG map and tiles streamed between frames. */
static int map_agrees(int wx0, int wy0, const uint8_t *model_line, const int *dx, const int *dy, const uint8_t *win, int lcdc) {
  int checked = 0, matched = 0;
  unsigned base = (lcdc & 8) ? 0x1C00 : 0x1800;
  for (int y = 4; y < 144; y += 8) {
    if (!model_line[y]) continue;
    int wy = wy0 + y + dy[y];
    for (int x = 4; x < win[y]; x += 8) {
      int wx = wx0 + x + dx[y];
      unsigned t, a, off = base + (unsigned)(((wy & 255) >> 3) * 32 + ((wx & 255) >> 3));
      if (!world_tile(wx >> 3, wy >> 3, &t, &a)) continue;
      checked++;
      matched += gbx_vram0[off] == t && gbx_vram0[off + 0x2000] == a;
    }
  }
  return checked >= 40 && matched * 4 >= checked * 3;
}

/** Does the model give the real picture, pixel for pixel? For loading steps, where the map can be in VRAM before its tiles
 *  and colours: every 6th line and 3rd column of the middle, away from sprites and the window, drawn as the sides are
 *  (this line's VRAM and colours) against the hardware's pixels. Play frames match 99.998% (tests/widetest.py). */
static int pixels_agree(const uint16_t *native, int wx0, int wy0, const uint8_t *model_line, const int *dx, const int *dy,
                        const uint8_t *win, Box sec, int sh) {
  int checked = 0, same = 0;
  uint8_t spr[160];
  vram_begin();
  for (int y = 3; y < 144; y += 6) {
    if (!model_line[y]) continue;
    const uint8_t *vl = vram_at_line(y);
    const int line_lcdc = lines[y][0];
    memset(spr, 0, sizeof spr);
    for (int i = 0; i < 40; i++) {
      int sy = gb_peek(0xFE00 + i * 4) - 16, sx = gb_peek(0xFE01 + i * 4) - 8;
      if (y >= sy && y < sy + sh) for (int xx = sx; xx < sx + 8; xx++) if (xx >= 0 && xx < 160) spr[xx] = 1;
    }
    for (int x = 1; x < win[y]; x += 3) {
      if (spr[x]) continue;
      int wx = wx0 + x + dx[y], wy = wy0 + y + dy[y];
      unsigned t, a;
      if (wx < sec.x0 || wx >= sec.x1 || wy < sec.y0 || wy >= sec.y1 || !world_tile(wx >> 3, wy >> 3, &t, &a)) continue;
      const uint8_t *p = vl + tile_data(line_lcdc, t, a) + ((a & 64) ? 7 - (wy & 7) : wy & 7) * 2;
      int bit = (a & 32) ? (wx & 7) : 7 - (wx & 7);
      int pix = ((p[0] >> bit) & 1) | ((p[1] >> bit) & 1) << 1;
      checked++;
      same += pals[y][(a & 7) * 4 + pix] == native[y * 160 + x];
    }
  }
  return checked >= 200 && same * 100 >= checked * 97;
}

/* A frame that can't be wide. In the black between two places the new map and pointers aren't in step for a few frames,
 * and showing them 160 wide would flash the app's borders. While the real picture is one colour, a wide picture stays
 * wide, in that colour: the width only changes on a frame with something in it (Shantae Dual 0.52). */
static int cannot_be_wide(const uint16_t *native, uint16_t *out) {
  for (int i = 1; last_wide && i < 160 * 144; i++) if (native[i] != native[0]) last_wide = 0;
  if (!last_wide) return 0;
  for (int i = 0; i < view_w * 144; i++) out[i] = native[0];
  return view_w;
}

/* A frame between two wide ones that can't be drawn (a loading step whose tiles aren't in yet): the last wide picture's
 * sides stay (gbcore keeps the buffer), the real picture goes in its place in the middle. A one-colour frame (the white or
 * black between two places) goes wide in that colour even after a card, so the level fades in already wide; 160 if the
 * last picture wasn't wide and this one has something in it. */
static int last_hud_x = 160, last_hud_y0 = 144;
static int hold_wide(const uint16_t *native, uint16_t *out) {
  if (!last_wide) {
    for (int i = 1; i < 160 * 144; i++) if (native[i] != native[0]) return 0;
    last_wide = 1;
    return cannot_be_wide(native, out);
  }
  for (int y = 0; y < 144; y++) {
    uint16_t *row = out + y * view_w;
    if (y >= last_hud_y0) {                       /* the window's strip where the last wide picture put it */
      memcpy(row + shown_left, native + y * 160, (size_t)last_hud_x * 2);
      memcpy(row + view_w - (160 - last_hud_x), native + y * 160 + last_hud_x, (size_t)(160 - last_hud_x) * 2);
    } else memcpy(row + shown_left, native + y * 160, 320);
  }
  return view_w;
}

#ifdef GBX_TRACE
static int selfcheck_n, selfcheck_bad, selfspr_n, selfspr_bad;
/** Test builds: object sprites placed inside the real picture, and how many had no OAM entry at that place, tile, attributes. */
void gb_wide_selfcheck_sprites(int *n, int *bad) { *n = selfspr_n; *bad = selfspr_bad; }
static uint8_t selfcheck_mask[144][160];        /* 1 checked, 2 wrong */
const uint8_t *gb_wide_selfcheck_mask(void) { return &selfcheck_mask[0][0]; }
/** Test builds: pixels of the last wide frame's middle checked against the model, and how many differed. */
void gb_wide_selfcheck(int *n, int *bad) { *n = selfcheck_n; *bad = selfcheck_bad; }
#endif
#ifdef GBX_TRACE
#include <stdio.h>
/** Test builds: print the objects the last picture showed, and the sprite pieces placed for them. */
void gb_wide_dump_objects(void) {
  for (int n = 0; n < visible.n; n++) {
    const Obj *o = &visible.o[n];
    printf("obj %d flags %02X x %d y %d sx %d sy %d frame %d attr %02X table %02X:%04X\n", n, o->flags, o->x, o->y, o->sx, o->sy,
           o->frame, o->attr, o->bank, o->table);
  }
  fflush(stdout);
}
#endif
int gb_wide_bg_out(void) { return shown_bg_out; }
int gb_wide_left(void) { return shown_left; }
int gb_wide_top(void) { return shown_top; }

/** The width to draw, from the app: 160 is WIDE VIEW off. Between frames. */
void gb_view(int width, int height) {
  (void)height;
  if (width < 160) width = 160;
  if (width > PIC_W) width = PIC_W;
  width &= ~1;
  if (width == view_w) return;
  int was = view_w > 160;
  view_w = width;
  if (!was && width > 160) gb_wide_reset();
  hook_set(width > 160);
}

/* A sprite to draw: wide-picture x, screen y, height, tile and attributes */
typedef struct { int x, y, h; unsigned tile, attr; } Spr;
static Spr sprs[8 * 40 + 40];
static int nspr, noam;

/** Called with each new picture. Draws the frame into out and returns its width, or 0 for the real picture alone. */
int gb_wide_frame(const uint16_t *native, uint16_t *out) {
#ifdef GBX_TRACE
  selfcheck_n = selfcheck_bad = selfspr_n = selfspr_bad = 0;
#endif
  memcpy(lines, gbx_lineregs, sizeof lines);
  memcpy(pals, gbx_linepal, sizeof pals);
  for (int y = 0; y < 144; y++) gbx_lineregs[y][7] = 0;
  gb_wake_px(0, 0);                    /* the game's own wake distance unless this frame is wide (below) */
  if (view_w <= 160) return last_wide = 0;
  rom = gb_rom(&romn);
  sram = gb_sram(&sramn);
  if (!rom || !sram || sramn < 0x8000) return 0;
  wram = gbx_wram(); vram = gbx_vram();
  const int width = view_w;

  /* In a level, with the LCD drawing every line */
  for (int y = 0; y < 144; y++) if (!lines[y][7] || !(lines[y][0] & 0x80)) return cannot_be_wide(native, out);
  /* In a stage ($C6F1 = 3). Its screens besides play ($x1) include doors and pipes ($12, $14, $32), where the level is still
   * on screen and stays wide. Not the card ($0B) or the end of the stage ($5x); other pictures (the Select menu) map_agrees
   * turns away. In the loading steps ($10, $20, $30, $40) the game fades the new place in: the map can be in VRAM a frame
   * before its tiles and colours, so those frames are drawn only when the model gives the real picture's own pixels
   * (pixels_agree), and otherwise hold the last wide picture's sides. 0.1 held every loading frame, so after a door the
   * new room faded in between the old one's white sides, and then the sides and the picture's place jumped at once. */
  const int sub = W0(0xC6F2);
  if (W0(0xC6F1) != 3 || sub == 0x0B || sub >= 0x50) return cannot_be_wide(native, out);
  const int loading = (sub & 0x0F) == 0;
  /* The level's own scroll: the one most lines share (within the 16 px a shake or wave moves it), the first such line on
   * a tie. 0.1-0.15 took line 0's, which is right until a band sits at the top: on the trains' roofs (4-1, ?2-3) the
   * clouds are the top 16 lines with a scroll of their own, so the level under them was drawn as a band from the
   * hardware's wrapping BG map and the sides filled with stale columns (the user: "when on top of the train the wide
   * rendering breaks", Dec 4). */
  int ref = 0, ref_n = -1;
  for (int r = 0; r < 144; r++) {
    if (r && lines[r][1] == lines[r - 1][1] && lines[r][2] == lines[r - 1][2] && lines[r][0] == lines[r - 1][0]) continue;
    int n = 0;
    for (int y = 0; y < 144; y++) {
      int ddx = (int8_t)(uint8_t)(lines[y][1] - lines[r][1]), ddy = (int8_t)(uint8_t)(lines[y][2] - lines[r][2]);
      n += abs(ddx) <= 16 && abs(ddy) <= 16 && !((lines[y][0] ^ lines[r][0]) & 0x19);
    }
    if (n > ref_n) { ref_n = n; ref = r; }
  }
  const int lcdc = lines[ref][0];
  if (!(lcdc & 1)) return loading ? hold_wide(native, out) : cannot_be_wide(native, out);

  /* Where the picture is in the world: the camera's page (FFAD-FFB0, which may already be next frame's), the level's
   * scroll (above); wx0, wy0 are the world position of the picture's top left for the level's lines */
  const int camy = (int)(hram(0xFFAD) << 8 | hram(0xFFAE)), camx = (int)(hram(0xFFAF) << 8 | hram(0xFFB0));
  const int scx0 = lines[ref][1], scy0 = lines[ref][2];
  const int wx0 = camx + (int8_t)(uint8_t)(scx0 - camx), wy0 = camy + (int8_t)(uint8_t)(scy0 - camy);
  /* Each line: its own offset from the level's scroll if small (the level, shaken or waved), else a band of its own */
  int dx[144], dy[144]; uint8_t model_line[144], win[144];
  for (int y = 0; y < 144; y++) {
    int ddx = (int8_t)(uint8_t)(lines[y][1] - scx0), ddy = (int8_t)(uint8_t)(lines[y][2] - scy0);
    int band = abs(ddx) > 16 || abs(ddy) > 16 || ((lines[y][0] ^ lcdc) & 0x19);
    dx[y] = band ? 0 : ddx; dy[y] = band ? 0 : ddy;
    model_line[y] = !band;
    win[y] = lines[y][4] ? (uint8_t)clamp(lines[y][3] - 7, 0, 160) : 160;   /* first column the window covers */
  }
  /* The window: the coin counter's small strip at the bottom right can move; anything bigger is a menu or message */
  int hud_x = 160, hud_y0 = 144;
  for (int y = 0; y < 144; y++) if (win[y] < 160) {
    if (y < 120 || win[y] < 100) return cannot_be_wide(native, out);
    if (y < hud_y0) hud_y0 = y;
    if (win[y] < hud_x) hud_x = win[y];
  }
  if (!map_agrees(wx0, wy0, model_line, dx, dy, win, lcdc)) return loading ? hold_wide(native, out) : cannot_be_wide(native, out);

  /* The section: the camera's page limits */
  Box sec = {W0(0xC676) * 256, W0(0xC675) * 256, W0(0xC677) * 256, W0(0xC674) * 256};
  if (sec.x1 <= sec.x0 || sec.y1 <= sec.y0 || sec.x1 > 160 * 16) return loading ? hold_wide(native, out) : cannot_be_wide(native, out);
  if (loading && !pixels_agree(native, wx0, wy0, model_line, dx, dy, win, sec, (lcdc & 4) ? 16 : 8)) return hold_wide(native, out);
  /* The view: centred on the picture, held inside the section; a section narrower than the view is centred */
  int ox;
  if (sec.x1 - sec.x0 <= width) ox = sec.x0 + (sec.x1 - sec.x0 - width) / 2;
  else ox = clamp(wx0 - (width - 160) / 2, sec.x0, sec.x1 - width);
  const int left = clamp(wx0 - ox, 0, width - 160);
  ox = wx0 - left;
  shown_left = left; shown_top = 0;
  const int hud_left = width - (160 - hud_x);    /* where the window's strip goes: the wide picture's right edge */
  const int tall = (lcdc & 4) != 0, sh = tall ? 16 : 8;

  /* Objects beside the picture: each drawable slot's sprite list, at its screen position carried past the hardware's
   * 8 bits by its world position (00:04CE: entries dy dx tile attr until $80, positions +16 / +8). Later ones on top. */
  nspr = 0;
  for (int n = 0; visible.valid && n < visible.n; n++) {
    const Obj *o = &visible.o[n];
    if ((o->flags & 0x11) != 0x01 || o->table < 0x4000) continue;
    int ex = o->sx + 256 * (int)(((o->x - wx0 + 8) - o->sx + 128 + 4096) / 256 - 16);
    int ey = o->sy + 256 * (int)(((o->y - wy0 + 16) - o->sy + 128 + 4096) / 256 - 16);
    /* The game draws an object only while its anchor is within the camera's lines 0-167 (08:73BA; across, -24 to 183, which
     * the wide picture widens): above or below that it stays hidden here too, as it does in the middle */
    if (!(o->flags & 2) && (ey < 16 || ey >= 16 + 168)) continue;
    unsigned list = rom16(o->bank, o->table + o->frame * 2u);
    if (list < 0x4000 || list >= 0x8000) continue;
    for (int k = 0; k < 40; k++, list += 4) {
      unsigned sdy = rom8(o->bank, list);
      if (sdy == 0x80) break;
      Spr *s = &sprs[nspr];
      s->y = ey + (int8_t)sdy - 16; s->x = ex + (int8_t)rom8(o->bank, list + 1) - 8 + left; s->h = sh;
      s->tile = rom8(o->bank, list + 2); s->attr = rom8(o->bank, list + 3) ^ o->attr;
      if (tall) s->tile &= 0xFE;
      if (s->x + 8 <= 0 || s->x >= width || s->y + sh <= 0 || s->y >= 144) continue;
      nspr++;
    }
  }
#ifdef GBX_TRACE
  selfspr_n = selfspr_bad = 0;
  for (int i = 0; i < nspr; i++) {
    const Spr *s = &sprs[i];
    int nx = s->x - left;
    if (nx < 0 || nx > 152 || s->y < 0 || s->y > 144 - sh) continue;
    int found = 0;
    for (int k = 0; k < 40 && !found; k++)
      found = gb_peek(0xFE00 + k * 4) == s->y + 16 && gb_peek(0xFE01 + k * 4) == nx + 8 &&
              ((unsigned)gb_peek(0xFE02 + k * 4) & (tall ? 0xFE : 0xFF)) == s->tile && (unsigned)gb_peek(0xFE03 + k * 4) == s->attr;
    selfspr_n++;
    selfspr_bad += !found;
  }
#endif
  /* Where the window's strip was: the hardware's own sprites there (this frame's OAM, Wario among them), lowest priority first */
  noam = 0;
  if (hud_y0 < 144) for (int i = 39; i >= 0; i--) {
    Spr *s = &sprs[nspr + noam];
    s->y = gb_peek(0xFE00 + i * 4) - 16; s->x = gb_peek(0xFE01 + i * 4) - 8 + left; s->h = sh;
    s->tile = (unsigned)gb_peek(0xFE02 + i * 4); s->attr = (unsigned)gb_peek(0xFE03 + i * 4);
    if (tall) s->tile &= 0xFE;
    if (s->y + sh <= hud_y0 || s->y >= 144 || s->x + 8 <= left + hud_x || s->x >= left + 160) continue;
    noam++;
  }

  /* Line by line: the level (or a band's own BG map), then the sprites on it, then the real picture */
  static uint16_t bgline[PIC_W];
  static uint8_t cov[PIC_W];
  shown_bg_out = 0;
  vram_begin();
#ifdef GBX_TRACE
  selfcheck_n = selfcheck_bad = 0;
  memset(selfcheck_mask, 0, sizeof selfcheck_mask);
#endif
  for (int y = 0; y < 144; y++) {
    uint16_t *row = out + y * width;
    const uint8_t *vl = vram_at_line(y);
    const uint16_t *pal = pals[y];
    const int line_lcdc = lines[y][0];
    /* cov: 1 the real picture goes here, 2 the window's strip goes here, 0 drawn below */
    memset(cov, 0, (size_t)width);
    memset(cov + left, 1, 160);
    if (y >= hud_y0) { memset(cov + left + hud_x, 0, (size_t)(160 - hud_x)); memset(cov + hud_left, 2, (size_t)(width - hud_left)); }
    for (int x = 0; x < width; x++) {
      if (cov[x]) continue;
      int wx, wy;
      unsigned t, a;
      if (model_line[y]) {
        wx = ox + x + dx[y]; wy = wy0 + y + dy[y];
        if (wx < sec.x0 || wx >= sec.x1 || wy < sec.y0 || wy >= sec.y1 || !world_tile(wx >> 3, wy >> 3, &t, &a)) {
          row[x] = 0; bgline[x] = 0xFFFF; continue;
        }
      } else {                                      /* a band: the hardware's own BG map, wrapping */
        wx = (int)lines[y][1] + x - left; wy = (int)lines[y][2] + y;
        unsigned off = ((line_lcdc & 8) ? 0x1C00 : 0x1800) + (unsigned)(((wy & 255) >> 3) * 32 + ((wx & 255) >> 3));
        t = vl[off]; a = vl[off + 0x2000];
      }
      const uint8_t *p = vl + tile_data(line_lcdc, t, a) + ((a & 64) ? 7 - (wy & 7) : wy & 7) * 2;
      int bit = (a & 32) ? (wx & 7) : 7 - (wx & 7);
      int pix = ((p[0] >> bit) & 1) | ((p[1] >> bit) & 1) << 1;
      int e = (int)(a & 7) * 4 + pix;
      row[x] = pal[e];
      bgline[x] = (uint16_t)(e | (a & 128) << 1);
    }
    /* Sprites on this line, in priority order (later on top) */
    for (int i = 0; i < nspr + noam; i++) {
      const Spr *s = &sprs[i];
      if (y < s->y || y >= s->y + s->h) continue;
      int yy = y - s->y, ty = (s->attr & 64) ? s->h - 1 - yy : yy;
      const uint8_t *p = vl + ((s->attr & 8) ? 0x2000 : 0) + (s->tile + (ty >> 3)) * 16 + (ty & 7) * 2;
      int x0 = i < nspr ? 0 : left + hud_x, x1 = i < nspr ? width : left + 160;
      for (int xx = 0; xx < 8; xx++) {
        int px = s->x + xx;
        if (px < x0 || px >= x1 || cov[px]) continue;
        int bit = (s->attr & 32) ? xx : 7 - xx, pix = ((p[0] >> bit) & 1) | ((p[1] >> bit) & 1) << 1;
        if (!pix) continue;
        unsigned bg = bgline[px];
        if (bg != 0xFFFF && (bg & 3) && ((s->attr & 128) || (bg & 0x100))) continue;
        row[px] = pal[32 + (s->attr & 7) * 4 + pix];
        shown_bg_out += i < nspr && (px < left || px >= left + 160);
      }
    }
#ifdef GBX_TRACE
    /* Test builds: the model drawn under the middle against the hardware's picture, wherever no sprite or window is */
    uint8_t oam_line[168];
    memset(oam_line, 0, sizeof oam_line);
    for (int i = 0; i < 40; i++) {
      int sy = gb_peek(0xFE00 + i * 4) - 16, sx = gb_peek(0xFE01 + i * 4) - 8;
      if (y >= sy && y < sy + sh) for (int xx = sx; xx < sx + 8; xx++) if (xx >= 0 && xx < 160) oam_line[xx] = 1;
    }
    if (model_line[y]) for (int x = 0; x < win[y]; x++) {
      if (oam_line[x]) continue;
      int wx = wx0 + x + dx[y], wy = wy0 + y + dy[y];
      unsigned t, a;
      if (wx < sec.x0 || wx >= sec.x1 || wy < sec.y0 || wy >= sec.y1 || !world_tile(wx >> 3, wy >> 3, &t, &a)) continue;
      const uint8_t *p = vl + tile_data(lcdc, t, a) + ((a & 64) ? 7 - (wy & 7) : wy & 7) * 2;
      int bit = (a & 32) ? (wx & 7) : 7 - (wx & 7);
      int pix = ((p[0] >> bit) & 1) | ((p[1] >> bit) & 1) << 1;
      int wrong = pal[(a & 7) * 4 + pix] != native[y * 160 + x];
      selfcheck_n++;
      selfcheck_bad += wrong;
      selfcheck_mask[y][x] = (uint8_t)(1 + wrong);
    }
#endif
    /* The hardware's exact picture in the middle; the window's strip at the right edge */
    if (y >= hud_y0) {
      memcpy(row + left, native + y * 160, (size_t)hud_x * 2);
      memcpy(row + hud_left, native + y * 160 + hud_x, (size_t)(160 - hud_x) * 2);
    } else memcpy(row + left, native + y * 160, 320);
  }
  last_wide = 1; last_hud_x = hud_x; last_hud_y0 = hud_y0;
  gb_wake_px(width - 160 - left, left);   /* ENEMIES AT THE EDGE: wake them where this picture's sides end */
  return width;
}
