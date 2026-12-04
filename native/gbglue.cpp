/* gbglue.cpp - compiles gambatte's libretro.cpp and adds C accessors for the Dual frontend. */
#include "libretro.cpp"
extern "C" {
unsigned gbx_peek(unsigned a) { return gb.isLoaded() ? gb.peek(a) : 0xFF; }
void gbx_poke(unsigned a, unsigned v) { if (gb.isLoaded()) gb.poke(a, v); }
void gbx_jump(unsigned pc, unsigned sp, unsigned bank) { if (gb.isLoaded()) gb.dualJump(pc, sp, bank); }
void gbx_write(unsigned a, unsigned v) { if (gb.isLoaded()) gb.dualWrite(a, v); }
const unsigned char *gbx_wram(void) { return (const unsigned char *)gb.rambank0_ptr(); }
const unsigned char *gbx_vram(void) { return (const unsigned char *)gb.vram_ptr(); }
const unsigned char *gbx_cgbpal(int obj) { return gb.cgbpal(obj); }
/* BGR555 -> the colour the core would display (colour correction applied), as RGB565. */
unsigned gbx_color(unsigned bgr15) { return (unsigned)gb.gbcToRgb32(bgr15); }
/* A byte of ROM bank 1 in the core's own copy (WIDE VIEW's spawn window). a: $4000-$7FFF. Not in save states. */
void gbx_rompoke(unsigned a, unsigned v) { if (gb.isLoaded() && a >= 0x4000 && a < 0x8000) ((unsigned char *)gb.rombank1_ptr())[a - 0x4000] = v; }
/* The core's own copy of the whole ROM, bank b at + b * 0x4000 (bank 0 is the ROM's start: MBC5), for patches the game
 * runs (wake.c). Not in save states: a patch stays across state loads and goes with a new ROM load. */
unsigned char *gbx_romall(void) { return gb.isLoaded() ? (unsigned char *)gb.rombank0_ptr() : 0; }
}
#ifdef ANDROID
/* libc++ is used headers-only: instantiate std::string here so nothing needs libc++.so. */
template class std::basic_string<char>;
#endif
