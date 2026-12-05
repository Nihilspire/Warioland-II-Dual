# Wario Land II (USA, Europe): RAM and ROM map

For Wario Land 2 Dual. ROM `Wario Land II (USA, Europe) (SGB Enhanced) (GB Compatible).gbc`, 2 MB, CRC32 `047BDF80`,
SHA-1 `AE37915058035DF4CEEDD72D709F91EFB4878EFF`. Header: `CGBWARIOLAND2`, CGB flag `$80` (colour, runs on a DMG too), SGB
`$03`, MBC5 + RAM + battery (`$1B`), 128 ROM banks, 32 KB save RAM (4 banks).

No disassembly of Wario Land II exists (searched GitHub, Nov 30 2026: there are ones for Wario Land 1 and 3). Everything
here was found in the desktop driver (`out/host/drive`, gambatte @ 77f2567 with `native/gambatte-dual.patch`) with the
write tracer, the opcode tracer and the disassembler in `tools/re/`.

**How established**, in the right-hand column:
- **RA**: RetroAchievements code notes (`Ram Addresses.txt` in the project folder), then checked as noted.
- **trace**: a write or opcode trace in the driver, and the code read.
- **corpus**: checked over the test corpus (`tools/re/corpus.py`: all 51 stages from the user's 100% save, 30 dumps each,
  1,530 dumps), with the numbers given.
- **seen**: watched change in the driver while playing.

## Game state

| Address | Meaning | How |
|---|---|---|
| `$C6F1` | Mode: 0 title/opening/demo intro, 1 stage select (the treasure map), 2 story scene, 3 stage, 5 Select menu, 7 demo, `$0A` end of stage | RA, seen |
| `$C6F2` | Screen within the mode. In mode 0: `$0A-$11` the opening, `$12-$14` the logo, `$06` the title with NEW GAME (about 35 s after power-on; the title theme plays about 23 s, then a demo starts, mode 7). In mode 3: `$0B` the stage card, `$10` loading after it, `$11` play; `$21` `$31` `$41` play in the game's other modes (`$31` swimming, `$41` a boss), `$20` `$30` `$40` their loading steps; `$12` `$14` `$32` doors and pipes (the level stays on screen); `$5x` the end of the stage | RA, seen (`tools/re/titlewatch.py`, warps, `tests/flashtest.py`) |
| `$D510` | Stage: `$00-$18` chapters 1-5 (five stories each), `$19-$31` the hidden chapters (Invade Wario Castle, Go to the cellar!!, Ruins at the Bottom of the sea, Uncanny Mansion, Mysterious Factory!), `$32` Time Attack, `$33` Flagman D-D | RA; names checked against the cards in the ROM (below) |

## Progress (WRAM bank 1, saved)

Bit `s % 8` of byte `s / 8` is stage `s` (`$D510` numbering) in each list.

| Address | Meaning | How |
|---|---|---|
| `$D504-$D50A` | Treasures found (50 bits) | RA (its per-bit list matches stage order) |
| `$D50B-$D50D` | The coin bank, BCD: `$D50B` ten-thousands, `$D50C` thousands and hundreds, `$D50D` tens and ones (the user's 100% save: `01 61 28` = 16,128) | RA, read |
| `$D50E-$D50F` | The stage's coins, BCD (`$D50E` hundreds, `$D50F` tens and ones); the game's own counter, bottom right | RA, seen |
| `$D513-$D519` | Picture pieces (50 bits) | RA |
| `$D51A-$D520` | Stages open on the stage select (50 bits, then bit 2 of `$D520` Time Attack) | RA |
| `$D521` | Endings seen: bit 0 5-5, bit 1 ?1-5, bit 2 ?3-5, bit 3 ?4-5, bit 4 ?5-5 (RA's bit labels are wrong; see "Endings and secret routes") | ROM 27:4BA9 |
| `$D522-$D528` | Stages cleared (as `$D51A`) | RA |
| `$D521-$D528` | **Scratch for a frame or two as a stage's card ends** (`$C6F2` = `$0D`): e.g. `04 04 04 04 04 04 04 04`, then put back. Read them twice, away from the card (0.6) | `tests/endingtest.py` |
| `$D533` | Treasure found in this stage (before it's saved) | RA |
| `$A614`, `$A639`, `$A63E`, `$A640` | The suspend save (Select): stage, room, Y, X (save RAM bank 0) | RA |

## Wario and the camera

| Address | Meaning | How |
|---|---|---|
| `$D53A-$D53B` | Wario's Y, 16-bit big-endian | RA, seen |
| `$D53C-$D53D` | Wario's X, 16-bit big-endian | RA, seen |
| `$D53E` | Facing: 0 left, 1 right | RA |
| `$C750` | Wario's animation (RA's list: 9 damage and coin loss, `$0A` ground pound, ...) | RA |
| `$FFAD-$FFAE` | Camera Y, 16-bit big-endian. Written by bank `$27`'s camera code; may already be the next frame's at the frame's end | trace (`27:512B-5193`) |
| `$FFAF-$FFB0` | Camera X, 16-bit big-endian (`27:507E-512A`) | trace |
| `$FFA0`, `$FFA2` | The scroll the VBlank handler copies to SCY, SCX | trace |
| `$C674`, `$C675` | The section's camera page limits, Y: end page (exclusive) and start page. The camera's Y stays in `[$C675*256, ($C674-1)*256 + $68]` | trace (`27:512B`, `27:5175`) |
| `$C676`, `$C677` | The same for X: start page and end page; the camera's X stays in `[$C676*256, ($C677-1)*256 + $60]`, so the screen never shows past `$C677*256`. WIDE VIEW keeps to `[$C676, $C677) x [$C675, $C674)` pages | trace (`27:507E`), corpus |
| `$C638-$C63B` | The next column or row to stream: top Y, X (big-endian) | trace (`0B:42DC`) |
| `$C63C` | Streaming requests: bit 0 a column on the right, 1 on the left, 2 and 3 rows | trace (`0B:4000`) |
| `$C67A-$C67D` | The object map's row and column limits for the section (rows `$A0`-based, columns `$B0`-based) | trace (`0B:43DC`) |

## Level map (save RAM)

The game unpacks each stage into save RAM banks 1-3, which is why the cartridge has 32 KB of it.

| Where | Meaning | How |
|---|---|---|
| Bank `1 + r/32`, `$A000 + (r%32)*$100 + c`, c 0-159 | The block (16 x 16 px) at row r, column c: a stage is up to 160 blocks (2,560 px) wide and 48 (normal) or 96 rows tall. Bit 7 is a flag the drawing ignores: the game's decoder multiplies by 4 with `sla e; sla e; rl d`, which drops it | trace (`0B:46D6`, `0B:4DD9`), corpus: the model below matches VRAM in 551,163 of 554,526 visible tiles over 1,519 dumps |
| Same rows, columns `$B0-$FF` | A half-resolution object map: one byte per 32 x 16 px (`L = $B0 + X/32`, `0:2391`); the streamer scans its column at the screen's edge for objects to wake | trace (`0B:4413`, call to `0B:587A`) |
| WRAM `$C400 + b*4 + q` | Tile numbers of block b (0-127), quadrants top-left, top-right, bottom-left, bottom-right | trace, corpus |
| WRAM bank 4 `$D400 + b*4 + q` | Their CGB attributes (`01:640B` switches SVBK to 4) | trace, corpus |
| `$C321-$C337`, `$C38A-$C3B7` | The column buffer (tile numbers, then the BG map addresses) a WRAM routine at `$D806`/`$DA26` copies to VRAM in VBlank | trace |

The misses in the corpus check: the two train stages (4-1 and ?2-3), where a band of lines under the train has its own
scroll (below), and a few 2 x 2 tile pictures objects draw into the BG map (about 4 tiles a dump in 14 stages).

- A stage keeps one block table throughout (`tools/re/tilesets.py`, all 51 stages), but each room (section) has its own
  BG palettes: the door in stage `$13` goes from a purple room to a beige one. A map of other rooms needs each room's
  colours as they were when Wario was there (the Link page keeps a picture of each place visited).
- In a stage 48 rows tall, rows 48-95 (bank 2 rows 16-31 and bank 3) hold other data, not level: 1-1's lower half drew
  as noise. Only the sections' own page limits say where a stage really is.
- The loading steps (`$C6F2` `$x0`) fade the new place in: at a stage's start white, then black, then the level over
  about 30 frames; after a door the same. The map, tables and colours are right for all but the first frame or so
  (`tools/re/transition.py`; WIDE VIEW draws them when its pixels agree with the real picture's).

## Raster effects

| Where | What | How |
|---|---|---|
| 4-1 and ?2-3 (train) | An LYC handler in WRAM (`$CA1D`, `$CA2D`) sets SCY `$70` and a moving SCX partway down the frame for the wheels and track | trace |
| 4-1's roof (upper sections) | The top 16 lines are clouds with their own scroll; the level starts below them, so line 0 is not the level's scroll | `tests/rooftest.py` (0.16) |
| ?4-4 and others | Animated tiles (electric blocks, waterfalls) are copied into VRAM across many lines of the visible frame | the WIDE VIEW self-check (`tests/widetest.py`) |

## Objects

| Address | Meaning | How |
|---|---|---|
| `$C000 + 32*i`, i 0-7 | Object slots. `+0` flags (bit 0 drawable, bit 1 on screen, bit 4 hidden, bit 7 active), `+3/+4` Y and `+5/+6` X (little-endian), `+$0E` screen Y + 16 and `+$0F` screen X + 8 (8-bit), `+$10` frame, `+$11` attribute XOR, `+$12/+$13` the frame table (in bank `$39` if `$C602` bit 7, else `$2F`) | trace, corpus: 1,607 of 1,701 slot checks exact, the rest 2 px off (a scroll changed mid-update) |
| `$C140 + 8*i` | The draw list, copied from the slots each frame (`08:71C9-72B1`), drawn in two passes | trace |
| `$FF80-$FF9F` | The working copy of the object being updated (`08:5541`) | trace |
| `08:73BA` | On screen (bit 1): anchor within the camera's Y to Y + 167 and X - 24 to X + 183 | trace |
| `00:04CE` | Draws a metasprite: `HL` the frame table, `$FFB4` the frame, `$FFB2`/`$FFB3` the screen position (+16/+8), `$FFB5` the attribute XOR; entries `dy dx tile attr`, ended by `$80`; OAM filled downwards from `$FFB1` (CGB) | trace |
| `$CC00` | The shadow OAM; `$FFE8` the OAM DMA (`LDH ($46),A`) in the HRAM routine | trace |
| Spawning | Objects wake when their object-map cell is 16-48 px past the screen's right edge (`$C63A` = camera X + `$B0`), and are removed about 100-128 px past the left (`tools/re/despawn.py`: 0 of 33 removals inside a 48 px side) | trace, seen |
| `0B:4000` | The streamer: `$C63C` bit 0 a column on the right (`0B:42DC`: X = camera X & ~7 + `$B0`, Y = camera Y - 16; then the BG column `0B:406F`, then the object scan from `0B:4046`), bit 1 on the left (`0B:423E`, scan from `0B:4060`), bits 2-3 rows (`0B:4447`) | disassembly |
| `0B:43CD` | The object scan for a new column: `$C638`-`$C63B` (Y, X) to an object-map cell (`00:2391`: row `$A0 + Y/16`, column `$B0 + X/32`, half `$C648`), clamped to the room's limits (`$C67A`-`$C67D`), then `0B:587A` scans 11 cells down: each map byte holds two 16 px cells, high nibble (bit 7 waiting, bits 4-6 type) and low (bit 3, bits 0-2) | disassembly |
| `3E:4000` | Wakes one: the first of the 8 slots with bit 0 clear; none free, it returns and the object stays waiting in the map (tried again only when its cell is scanned again); else it clears the waiting bit and fills the slot | disassembly, `tests/waketest.py` |
| ENEMIES AT THE EDGE | `native/wake.c`: the calls at `0B:4046` / `0B:4060` go to a routine in bank `$0B`'s unused space (`0B:58FC-67FF` is zeros; the routine is at `0B:5A00` / `0B:5A30`) that runs the game's scan, moves `$C63A` out by WIDE VIEW's side, scans again and puts it back. All 408 corpus states (flashtest input, 900 frames): woken 139 -> 231, slots full 0 -> 0, the self-check's wrong pixels 95,714 -> 94,057, 402 runs end in the same place; first seen at 176-191 px from the camera -> 224-239 (`tools/re/firstseen.py`) | test |

## Doors, exits and the treasure door (bank `$20`)

| Where | What | How |
|---|---|---|
| `20:5700 + 2*stage` | The stage's block dispatcher: `ld a,(de); rst $28` and 128 handler addresses, one per block number (`rst $28` doubles A, so bit 7 drops). `DE` is the block in the level map (`$C644`) | disassembly |
| `$C672` | Door kind a handler sets while Wario presses UP at it: bit 7 enter with UP (`05:4310`), bit 5 `$C6F0`, bit 4 no door animation; `$D1`/`$91` doors, `$41`/`$61`/`$51`/`$01` other door kinds | disassembly |
| `20:4FBE`, `20:4FDA` | A treasure door: `$C6CE` = 1, and the door then goes to mode 4 (`05:4927`: `$C6F1` + 1): the treasure game (RA: `$0404`). Seen: 2-1's at block 110, 10 went to mode 4 when Wario pressed UP there (`tools/re/secrets.py`) | disassembly, seen |
| `20:4F3A`, `20:4F60` | The stage's exit (`$C6A7` = 1) and secret exit (`$C6A7` = 2). At the clear `27:4AF7` sets `$D529` (the stage to unlock, `26:4032`) to the next stage, or for `$C6A7` = 2 from `27:4B1A`'s per-stage table (`ld a,NN`) | disassembly |
| Secret exits found | 1-5 (block 156, 13), 4-4 (25, 41), 4-5 (44, 46); the other secret routes are events or objects (1-1 asleep, 2-4's skull block, ?3-4's boss; "What sets each route") | `tools/re/secrets.py` |
| Treasure doors | One per stage (all 50): the treasure blocks inside the stage's rooms, a door's lower block standing for it, and per kind the ones on a `47BC` block when there are any (1-1's bedroom portraits reuse the treasure block's number on the wall). `47AB` ("nothing at a door check") is floor in some stages, so it can't tell floor from wall | `tools/re/secrets.py` |

## Rooms

| Where | What | How |
|---|---|---|
| `00:1528` | Loads a room: `00:2C98 + 2*stage` points into bank `$0A` at a table of 60 pointers indexed by `$C620`; the record: byte 0 (`$FF` none) `$C673`, byte 1 Y start page << 4 \| Y end page (`$C675`/`$C674`), byte 2 X start << 4 \| X end (`$C676`/`$C677`), byte 3 `$C678` | disassembly, trace |
| `$C620`, `$D535` | The room number (`27:5E1D` from Wario's position after a door; `$D535` keeps it). Records past the 10 x 6 page grid are junk, and the index isn't simply Wario's page | trace |
| Door destinations | The table is indexed by the page of the door Wario goes through (X page + 10 * Y page, from his position less 16 px in Y, two frames into the door's fade `$13`); the record is the room he lands in, his landing spot is set a few frames later. 2-1 (`s13_04`): door at `$02F0,$0706` -> index `$1B` -> room 1-3 x 1-2, Wario at `$01F0,$0108` | trace (`tools/re/doorwatch.py`) |
| A door started anywhere | In play, Wario's Y/X put on a listed page, `$C672` = `$D1` and `$C6F2` = `$12`: the game runs that page's door, the same frames and landing as the real door (`tools/re/doorjump.py`). A page whose entry is `$FF` (no door) sends the game to the title. `tests/roomsweep.py` reaches all 395 rooms of the 51 stages this way | test |

## Time Attack

| Address | Meaning | How |
|---|---|---|
| `$D542-$D544` | The clock: minutes, seconds, frames (0-59), BCD. 0:00 as play starts after the card; stops at the clear | RA, seen |

## Stage names (ROM)

Bank `$22` from `$5E2C` (file `$089E2C`): the stage cards' text, one card per story in `$D510` order, in the card's own
tiles: script capitals `$C0-$D9`, lower case `$E0-$F9`, bold capitals at their ASCII codes except A B C at `$5D-$5F`,
digits as two-tile pairs `$3A-$43`. A card: `[FINAL] CHAPTER [digits]`, the chapter's name, `[FINAL] STORY [digits]`, the
story's name; the card breaks names into lines of 10 from the end of a numbered header (from the header after a FINAL
one), with no space where a line break splits words. `link.js readNames` and `tools/re/stagenames4.py` read all 50
stories' and their chapters' names exactly. Time Attack's card follows (not parsed).

## Font

On the Chapter 1 card (mode 3, screen `$0B`, LCDC `$87`), VRAM holds the bold font (digits at `$30-$39`, D-Z at their codes,
A B C at `$5D-$5F`, `!` `$21`, `-` `$2D`, `'` `$5B`; ink colour 3, outline 2, paper 1), the script font (`$C0-$F9`) and the
scroll frame (`$80-$91`). The card's BG map at `$9800` row 3, column 5 reads `5F 48 5D 50 54 45 52` (CHAPTER). The tiles sit
in the ROM inside compressed data (`$9800-$A9FF`), so the app takes them from VRAM on first start (`native/extract.c`).

## Warps

From the stage select (mode 1), the stage number into `$D510` and A: the game plays the chapter's opening scene if any,
the card, then the stage. Checked for every stage (`tools/re/corpus.py`).

## Widescreen (WIDE VIEW)

See `native/wide.c`. In short: the level from the map above with VRAM tiles; only the section's pages; per-line LCD
registers, colours and VRAM from the core's own record (`gbx_lineregs`, `gbx_linepal`, `gbx_vram0` + `gbx_vramlog`,
`native/gambatte-dual.patch`); objects snapshotted at `08:72B1` and handed to the picture at `$FFE8`; the window (the
coin counter, or Time Attack's clock) moved to the wide picture's corner. Tests: `tests/widetest.py`, `tests/flashtest.py`.

## Endings and secret routes (0.9, from the ROM)
The clear routine is 27:4948: 0BA4 sets the stage's cleared bit (if `$C6B7` < `$51`, 26:403A); 4AF7 picks where to go next;
6060 unlocks Time Attack; 0BBE unlocks stages (`$D529`); then `$D512`/`$D52A` and the save. With `$C6A7` = 2 the next place
comes from table 27:4B1A by stage. Endings go through 4BA9-4BBD: `$C723` = the ending (1-6); endings 1-5 also set bit
`$C723`-1 of `$D521` (00:07D7 -> 26:4029).

| Ending | Stage | `$D521` bit |
|---|---|---|
| 1 | 5-5 | 0 |
| 2 | ?1-5 | 1 |
| 3 | ?3-5 | 2 |
| 4 | ?4-5 | 3 |
| 5 | ?5-5 | 4 |
| 6 | Time Attack | none |

?2-5 is **not** an ending: it leads back to 3-1. 1-1's route is an event: with nothing pressed after play starts, Wario stays in bed and about 5 s in the game sets `$C6A7` = `$C2` (24:4195 counts `$C74C`), then the stage ends (`$C6F2` `$52`, `$53`) into ?1-1 (PC, Dec 2). Secret routes (a stage's secret exit or event leads to another chapter):
1-1 -> ?1-1, 1-5 -> ?2-1, 2-4 -> ?3-1, 4-4 -> ?5-1, 4-5 -> ?4-1, ?3-4 -> 4-1, ?2-5 -> 3-1. Scripts: `tools/re/clearroutes.py`,
`tools/re/endwatch.py`.

### What sets each route (0.11)
`$C6A7` is how the stage ends: low nibble 1 the exit, 2 the secret route (27:4AF7 tests `and $0F; cp 2`); bit 7 set as the
stage ends (27:446E). Its writers (`tools/re/routewriters.py`):
| Writer | Value | What |
|---|---|---|
| 20:4F5A / 20:4F80 | 1 / 2 | the exit and secret exit blocks (UP at them) |
| 24:41AA | `$42` | Wario's state `$C750` = 2 (asleep in bed): 24:4195 counts `$C74C` to 5, then the route. 1-1 (played on the PC) |
| 34:4422, 34:6204 | 2 | an object of type `$41` (else 34:6200 writes 1): `ldh a,($FF87); cp $41`. 2-4's skull block leaves one |
| 33:649D, 33:6C99 (`$12`); 33:59E2, 33:6FCE, 33:7E29, 34:4A68, 34:581A (`$32`) | low nibble 2 | bosses: ?3-4's, ?2-5's, then the five endings' |
| 30:..., 31:..., 32:5D84, 34:6200 | 1 or `$11` | objects ending a stage the ordinary way |

**Objects:** the one being run is copied to HRAM `$FF80-$FF9F` (`$FF80` = slot +0, `$FF90` = +`$10` the frame), so
`$FF87` is slot +7, the object's **type**; +`$1E`/`$1F` is its routine. Code banks `$30-$34` vary by object, not by stage
(`tools/re/objbank.py`).

Per stage (0.12, all pinned):
| Stage | Secret route | How sure |
|---|---|---|
| 1-1 | Wario left asleep in bed (24:41AA) | played on the PC |
| 1-5, 4-4, 4-5 | the secret exit block (the MAP's S) | ROM |
| 2-4 | the **skull block** (type `$4B`, 34:60F5) in the floor of the room at pages (2,2), block 43,46. A shoulder bash from the side knocks it away and leaves a type `$41`, whose routine ends the stage with 2 (34:6206). The stage's other end, type `$07` at the far right (block 150,20, 30:6319), writes 1 (30:63AD). 2-4 has no exit blocks | played on the PC (`$C6A7` `$02` at 34:6209, then `$82`) |
| ?3-4 | its **boss** (type `$3C`, 33:6372; waits for `$C70C`, set by 27:440D as a boss fight starts), `$12` at 33:649D when its hits run out; the room's record 18 (pages 8-9 x 0-1, camera mode 1). The exit block (block 101,22) goes on to ?3-5 | ROM |
| ?2-5 | its **boss** (type `$3D`, 33:68CB, at block 92,14), `$12` at 33:6C99. No exit block in the map: it always goes back to 3-1 | ROM; the boss woke on the PC (`s22_i04` walking right) |
The other `$12` / `$32` writers (33:59E2, 33:6FCE, 33:7E29, 34:4A68, 34:581A) are the five ending bosses' (they set
`$C610`/`$C611` too). Types `$40`/`$41` together are Time Attack's (and some secret chapters' first stages) goal.

**Which objects a room has.** The room loader (00:1528) reads the room record's byte +4: the room's object list
(3E:420E on a GBC: 3E:419D tests an HRAM CGB flag; `< $80` from table 3E:4DB3, `>= $80` from 3E:6179; on a DMG 3E:638D /
3E:6B13). The entry: header word(s), a byte for `$C69F`, then up to 8 record pointers into `$C100` (`$7D42` = none); an
object-map cell's id (bits 0-2) picks `$C100 + 2*id`, a 10-byte record in bank `$3E` (type first). Each stage's
unique types: 2-4 `$07`, ?2-5 `$3D`, ?3-4 `$3C` (`tools/re/roomrecs.py TYPES`, `roomlists.py`). Where they stand:
`tools/re/objmap.py DUMP` reads the object layer (bytes `$B0-$FF` of each map row, as `0B:587A`); the object stands at
block (row + 1, column).

## Wario Land 2 Link (RetroArch)

What the Link app (`linkapp/`, `ra.js`) can read over RetroArch's `READ_CORE_MEMORY` with Gambatte, and what stands in
for the rest. Probed on RetroArch 1.22.2 (Windows, "Gambatte v0.5.0-netlink 77f2567"), Dec 4 2026.

**Reachable** (system addresses): `8000-9FFF` VRAM bank 0; `A000-BFFF` save RAM bank 0 only; `C000-CFFF` WRAM 0;
`D000-DFFF` WRAM bank 1 (always 1, whatever `SVBK` says); `FE00-FE1F` OAM (first 8 sprites); `FF00-FF7F` I/O;
`FF80-FFFE` HRAM; `10000-11FFF` WRAM 2-3; `14000-15FFF` WRAM 6-7. `READ_CORE_RAM` without achievements returns junk.
**Not reachable:** save RAM banks 1-3 (the level map), WRAM 4-5 (block attributes at `$D400`), VRAM bank 1, palette RAM.
`GET_STATUS` gives the CRC without a leading zero (`47bdf80`).

**Stand-ins** (all checked over the corpus, `tests/ralinktest.py`; then live, below):
- Palettes: the game keeps copies, BG at `$C780` (64 bytes), OBJ at `$C7C0`, equal to palette RAM in every play dump.
- Level map: unpacked from the ROM as the game does (`00:2249`). The stage record is at `0A:4195 + 2*stage` on a GBC
  (`0A:41FD` on a DMG; the game picks by `$FFFE`, 1 on a GBC). Record bytes: [0] `$C642`, [1] width in blocks, [2] level
  bank, [3-4] level pointer, [5-6] object map (bank `$0F`), [15-16] block tiles (bank `$06`, copied to `$C400`),
  [17-18] block attributes (bank `$3C`, copied to WRAM4 `$D400`; the live pointer is also at `$C760` hi / `$C761` lo).
  RLE: 0 ends; n < `$80` repeats the next byte n times; n >= `$80` copies n & `$7F` bytes; rows of `width` cells. Equal to
  save RAM except 239 of 697,440 cells over the corpus, which are the player's changes.
- Player changes: the BG map holds world tile (x, y) at `(y & 31) * 32 + (x & 31)` (52,829 of 52,830 blocks). The game
  only ever writes blocks `$78-$7D`, and each original block always turns into the same one: `00/03/04/0B/0C/20/58/5C/7E
  -> 78`, `01/21/5D/7F -> 79`, `08/22/31/33 -> 7A`, `23/32/34/6B -> 7B`, `71 -> 7C`, `25 -> 7D`. ra.js takes a change
  after two agreeing reads, only for blocks wholly on screen above the window, with the camera still, preferring that
  target when several blocks share the tiles seen.
- Font: VRAM `8000-97FF` on a stage card (mode 3, screen `$0B`) when BG `$9800` row 3 column 5 reads CHAPTER
  (`5F 48 5D 50 54 45 52`).
- Colours: RetroArch's Gambatte runs the accurate GBC correction with a front-light setting: gamma in `2.2 - 0.5` (central,
  the default) = 1.7, gamma out 1/2.2, LUM 0.94, R .82/.24/-.06, G .125/.665/.21, B .195/.075/.73, 5 bits out as RGB565
  (green widened `x << 3 | x >> 3`). With that the MAP's colours equal RetroArch's screenshot exactly. The Dual's core
  (the same commit without that option) uses 2.2 in.

**Live check, Dec 4 2026** (`tests/ra_bridge.py`, `ra_compare.py`): the user's save booted, stage `$13` (4-5) warped
to; the MAP's picture matches RetroArch's own screenshot at the camera in two rooms (edges 98.7% and 97.7%, colours
exact; the rest is sprites); the MAP follows doors (once the game runs); slot save to 2 and load from 2; FF on and off;
the RETROARCH MENU button opens the Quick Menu. Driver states (`drive save`) loaded into RetroArch's Gambatte play on
with wrong (DMG-style) colours on its screen: boot the save and warp instead.
