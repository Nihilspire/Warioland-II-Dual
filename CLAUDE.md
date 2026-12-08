# Wario Land 2 Dual: notes for Claude Code

Read this first, then `WL2-RAM.md` (everything known about the game's RAM and ROM) and `README.md`. The Dual Playbook is
`Desktop\Claude\DUAL PLAYBOOK` (its README first); the project's handoff note is `..\Claude Handoff\WHERE WE LEFT OFF.md`.

## What this is
One Android APK for dual-screen handhelds: Wario Land II (USA, Europe) (GBC, CRC32 `047BDF80`) on a patched
libretro-gambatte on one screen, the Link page on the other. Forked from Shantae Dual 0.60 on 2026-11-30 (the playbook's
GBC base). **Main feature: WIDE VIEW**, the level carried on beside the Game Boy's picture as wide as the screen (16:9 at
144 lines: 256 px), from the game's own level map in save RAM, written for this game (`native/wide.c`).

**Nothing from the game ships.** The player picks the ROM; a first-start capture (`native/extract.c`, about 1 s on a desktop)
records the title theme, the title screen and the Chapter 1 card's tiles (font and frame) into private storage.

## Layout
```
app/
  src/com/jack/wl2dual/   MainActivity (frame loop, bridges Host and LinkBridge, saves, RESTART STAGE), Gb (constants),
                          GameView (picture, borders, HUD, RA's cards), RomGfx (ROM + the font from card.bin), DualLayout,
                          PanelGeom, PanelArrow, FrameQueue, TouchPadView, BezelTheme, AudioOut, VSync, Native,
                          Ra (RetroAchievements: network, login, pictures, list; Secret of Mana Dual's)
  assets/menu/            launcher and pause menu (menu.js, gbgfx.js)
  assets/link/            the Link page (link.js, gbgfx.js)
  assets/licenses/        gambatte-GPLv2.txt, rcheevos-MIT.txt
  res/                    the adaptive icon (tools/make_icon.py coin app/res; drawn from scratch, no game art)
linkapp/                  Wario Land 2 Link: the same Link page on its own, reading RetroArch (README.md there)
  src/com/jack/wl2link/   MainActivity (WebView, window.RA bridge, ROM picker), RetroArch (UDP transport)
  ra.js                   window.Native over window.RA: level from the ROM, live block changes, palettes, font, slots
native/
  wide.c                  WIDE VIEW (WL2-RAM.md "Widescreen")
  wake.c                  ENEMIES AT THE EDGE: a second object scan at the wide picture's edge (a patch in the core's ROM)
  extract.c               first-start capture: title.wav, title.bin, card.bin
  ra.c, ra.h, rajni.c     RetroAchievements (0.14): rc_client glue, GBC memory map, state progress; rajni.c its JNI
  rcheevos/               rcheevos 12.3.0 (MIT), Secret of Mana Dual's copy
  gbcore.c/.h, gbjni.c, gbglue.cpp, cxxrt.c, drive.c (desktop driver), Makefile, jni.map
  gambatte-dual.patch     Shantae Dual's patch + WIDE VIEW's per-line record (lineregs, linepal, vram0 + write log)
tools/
  setup_work.sh           one-time: links, work folder, build tree, core checkout (see "This machine")
  build_host.sh           the desktop driver
  build_apk.sh            the APK (native code built in ~/.cache/wl2-dual-build)
  check_apk.sh            symbols against bionic, natives against exports, APK contents
  make_source_zip.py      "Wario Land 2 Dual X.Y source.zip" beside the APKs, checked for keys
  make_patch.sh           regenerates native/gambatte-dual.patch from ~/src/gambatte-wl2
  patch_*.py              the one-time edits that made the patch's WIDE VIEW part (kept for the record)
  make_icon.py            the icon (coin, castle, chest designs; --sheet, --lab); libcxx/ libc++'s two config headers
  devshot.ps1, devjoy.ps1 the Retroid Pocket Duo: both screens to ..\Renders, the built-in controller through sendevent
  re/                     reverse-engineering scripts (drv.py helpers, smdis.py disassembler, corpus, model, traces,
                          transition.py frame by frame, finddoors.py, tilesets.py, pick.py)
tests/
  widetest.py             WIDE VIEW self-check over the corpus: the model drawn under the middle against the real picture
  flashtest.py            WIDE VIEW: no drop to 160 and back within 90 frames (border flashes)
  linktest.py             the Link page in headless Chromium from a dump (mock Native); linksheet.py: all its states
  menutest.py             launcher and pause menu in headless Chromium (mock Host); menusheet.py: one sheet of them
  linkfont.py             the font as RomGfx builds it, for the page tests
  ra/                     RetroAchievements: jvm/ (the app's Java on the PC + mock server), ramap.c/.sh (memory map on
                          the real core), mock/ (a made-up set under the ROM's real hash)
  ramenutest.py           the RETROACHIEVEMENTS and ACHIEVEMENTS pages in headless Chromium
```

## This machine (Windows + WSL Ubuntu)
- Repo: this folder, linked as `/home/claude/wl2-dual` (no spaces). Run scripts through that path.
- Work folder `/home/claude/wl2-work` (env `WL2_WORK`): `wl2.gbc` (the ROM), `user.srm` (the user's 100% battery save, from
  `Wario Land 2.zip`), `st/` (boot states, `user_t6.st` = the user's save on the stage select), `corpus/` (1,530 dumps and
  every 4th state: `sNN_KK`, stage NN, 120 frames apart), `extract/` (a first-start capture), `smoke/` (scratch).
- Native build tree `~/.cache/wl2-dual-build`: `native/` and `tools/` link here, `out/` real (sysroot, builtins, libcxx,
  android, host). Core: `~/src/gambatte-wl2` (gambatte-libretro @ 77f2567 + this repo's patch). Shantae's `~/src/gambatte`
  is separate; don't use it here.
- Fresh machine: `bash tools/setup_work.sh` (needs the ROM and `Wario Land 2.zip` in the project folder).
- `/tmp` is tmpfs: keep anything that matters under the work folder.
- PowerShell mangles quotes and `$`: run Python and shell through script files (`wsl.exe -d Ubuntu -e python3 /home/claude/...`).

## Build
```
bash /home/claude/wl2-dual/tools/build_host.sh     # desktop driver: ~/.cache/wl2-dual-build/out/host/drive
bash /home/claude/wl2-dual/tools/build_apk.sh      # out/Wario Land 2 Dual <VERSION>.apk
bash /home/claude/wl2-dual/tools/check_apk.sh
python3 /home/claude/wl2-dual/tools/make_source_zip.py
bash /home/claude/wl2-dual/tools/build_link_apk.sh         # out/Wario Land 2 Link <VERSION>.apk (linkapp's VERSION)
python3 /home/claude/wl2-dual/tools/make_source_zip.py --link
```
WSL: the distro's user is not `claude` (`wsl -d Ubuntu -u claude` fails): run `wsl -d Ubuntu -e bash /home/claude/...`.
**Bump the version on every build:** `VERSION` in MainActivity.java; build_apk.sh sets versionName and versionCode
(major*1000 + minor). Bump `ASSET_VERSION` only when the first-start capture's output changes (it captures again).
Key: `tools/wl2dual.keystore` + `.pass` (made by the first build; never in git or a zip). Keep both: updates need it.

## Desktop driver (`out/host/drive ROM SCRIPT|-`)
| Command | Does |
|---|---|
| `run N [UDLRABTE]`, `tap K` | frames with buttons held (T start, E select) |
| `shot F`, `dump F`, `save F`, `load F` | picture, memory (CPU 64K, WRAM 8 banks, VRAM 2 banks, palettes, SRAM 32K), states. One-file commands take the whole rest of the line as the path |
| `peek A [N]`, `poke A V` | memory |
| `view W` | WIDE VIEW's width (160 off); `shot` then saves the wide picture |
| `wideinfo` | `wide W LEFT TOP SIDE_SPRITE_PIXELS check N WRONG sprites N UNMATCHED` (test builds) |
| `widemask F`, `wideobjs`, `linepal Y` | the self-check's wrong pixels, the objects the picture showed, a line's recorded colours |
| `trace LO HI MAX FILE`, `untrace`, `pctrace FILE MAX` | write and opcode tracers |
| `extract DIR`, `wav F N`, `sramload F`, `sramsave F`, `oc 0/1`, `opt K V`, `reset`, `reload` | |

**A path with spaces:** one-file commands take the rest of the line; `wav`, `trace`, `pctrace` refuse a path that looks
split. Before that fix a `shot` to the Renders folder was cut at the first space and wrote over `Desktop\Claude\DUAL`
(Nov 30): keep that in mind with any other project's driver.

## Tests
- `tests/widetest.py [W] [FRAMES]`: every corpus state played with WIDE VIEW on; per frame the self-check draws the model
  under the middle and compares it with the real picture where no sprite or window is, and checks that object sprites
  placed inside the picture match a real OAM entry. 0.1: 2,049,514,609 pixels, 33,259 wrong (coins being collected: the
  map changes a frame before the screen); 182,241 sprite pieces, 250 unmatched (one-off particles drawn by other code).
  0.2 (loading steps drawn): 2,083,303,091 pixels over 95,630 wide frames (1,588 more), the same 33,259 wrong.
- `tests/flashtest.py`: 0 flashes in 1.38 million frames.
- `tests/linktest.py DUMP OUT [--size] [--tabs] [--tap] [--zoom 1|2|0] [--then DUMP2] [--quiet] [--font-late]`: one page
  render; `tests/linksheet.py DUMP OUT [--then DUMP2]`: every state of the page on one sheet (map x1, x1/2, ALL, STAGE,
  OPTIONS, quiet). `tests/menutest.py` then `tests/menusheet.py`: the menus. Game art: work folder only.
- `tools/re/transition.py STATE OUT "PROGRAM"`: a transition frame by frame (game step, width, sides, a picture each);
  `tools/re/finddoors.py` finds corpus states whose flashtest input reaches a door (s13_04 at frame 84, `FT:240`).
  Stage starts: `user_t6.st` with `P:D510=01 A:4 -:150 A:4 -:200`.
- `tools/re/tilesets.py`: one block table per stage (all 51); colours change per room.
- `tests/waketest.py [EVERY] [FRAMES]`: ENEMIES AT THE EDGE off and on over the corpus (objects woken, wake-ups with every
  slot taken, side sprite pixels, where each run ends); `tools/re/firstseen.py`: where objects first show up (x from the
  camera). Driver: `wake 0/1`, `spawns` (test builds count 3E:4000's wake-ups and full slots).
- `tests/endingtest.py [EVERY] [FRAMES] [extra.st]`: every change of $D521-$D528 frame by frame (the game uses them as
  scratch at the stage card's end). `tests/endingglitch.sh [linkdir]`: the page against that scratch (40 flashes) and a
  real clear; with a folder, tests that folder's link.js (e.g. an older build's). Page values read from game RAM that
  drive an action (opening a card) must be read twice and away from transitions.
- **Room sweep** (Dec 2): `tests/roomsweep.py [STAGES]` warps into each stage (the playtest STAGE WARP), then starts the
  game's own door step from every page the room table lists (WL2-RAM.md "A door started anywhere"): all 395 rooms of
  the 51 stages, 912 landings, 300 frames each with WIDE VIEW and the self-check; `tests/sweepreport.py` (rooms reached,
  flashes, worst rooms). `tests/roomlink.py` loads each room into the Link page (headless Chromium): the MAP's section,
  its picture against the real one (`window._linkCur`), ALL, STAGE. `tests/sweepsheet.py`, `tests/sweeppair.py`,
  `tests/mapdiff.py`: pictures to look at (work folder). Everything in `$WL2_WORK/sweep`. About 26 s + 8 min.
- `tools/re/secrets.py`: every stage's treasure door, exit and secret exit as the page finds them (`blockkinds.py`,
  `rooms.py`, `doorsites.py`, `doorpic.py` were the steps there). `tests/linktest.py --reveal` shows them on the MAP;
  `--pre '_openCard(24)' --sign` the report card with a pointer signature saved.
- `tools/re/model_corpus.py`: the level model against VRAM's BG map over the corpus.
- Device: `tools/devshot.ps1 NAME [DIR]` (both screens to `..\Renders\DIR`), `tools/devjoy.ps1 "ST 2 R:500"` (the built-in
  controller). The Link page is display 2 for `input -d 2 tap X Y` (1280 x 960, the page's 320 x 240 times 4). Menus: OK
  is the right face button (B, 305) or START. Never load a state made from another save on the device: a state carries
  save RAM, and the app then writes it over the player's battery save (which adb can't back up).
- **Link app:** `tests/ralinktest.py [--stages=..]` (mock RetroArch `tests/mock_ra.py`, every stage against the Dual's
  page, setup screen, OPTIONS; 383 checks). Live on Windows: `py tests\ra_bridge.py ROM SRM OUT` (real RetroArch +
  network RetroPad, the page on 127.0.0.1:8765), `tests/ra_compare.py`, `tests/ra_state.py` (linkapp/README.md).
- **RetroAchievements (0.14, Dual Playbook 13):** `tests/ra/jvm/jvm.sh` (Ra.java + Native.java on WSL's OpenJDK 25 under
  -Xcheck:jni, over a PC build of rajni.c + ra.c + rcheevos with `testlib.c` standing in for the core, against
  `mockserver.py`: never RA's server; 109 checks + the page JSON's 9; 0.15's case: CONTINUE offline, the menu's retry,
  a save still carrying the progress). `tests/ra/ramap.sh` (ra.c's GBC addresses against the real core over the user's
  save and corpus states, RetroArch's fixed banks, and a tally of SVBK / the ROM bank at frame ends; 44 checks). `tests/ramenutest.py` (the pages at 5 sizes, 9
  login/set states, made-up pictures on `/ra-test/`; 285 checks; shots in `$WL2_WORK/menu/ra`). The mock set
  (`tests/ra/mock`) is under the ROM's real hash `b7598a51e0acc0d74ca8f464826371ed` (RA game 14221, console 6).
- **Crash reports (0.17):** `tests/crash/run.sh` (crashlog.c's handler on real crashes in child processes, 32 checks +
  frames by name; CrashReport.java on the JVM, 27 checks). On a device: crash it on purpose only in a test build.
- **Save import (0.20, Dual Playbook 16):** `tests/save/run.sh`: SaveFile.java on the JVM (30: sizes, footers,
  RZIP v1/v2, export names, the old save and every state set aside byte for byte, pruning); `verdict.py`, the game's own
  verdict on the real core as `MainActivity.gameCheck` runs it, NO SLOWDOWN on and off (24); `savemenutest.py`, the
  SYSTEM page (22; pictures in `$WL2_WORK/save/menu`).
- Not ported from Shantae yet: paneltest, savestatetest, linkstatetest, framequeuetest (their files are here, unadapted).

## Standing rules (from the playbook and the user)
- Bump the version on every build; deliver `Wario Land 2 Dual X.Y.apk` and `... source.zip` to the project folder.
- No game art in chat or on published pages: renders go to `..\Renders`.
- Test as the app runs (NO SLOWDOWN on), look at the pictures, say what only a device can confirm.
- Don't commit or push without the user's go-ahead. No git repo yet.

## Worth knowing before editing
- **WIDE VIEW reads what each line was drawn with**, not the state at the frame's end: the core records LCD registers,
  colours and a VRAM write log per line (`gbx_lineregs`, `gbx_linepal`, `gbx_vram0`, `gbx_vramlog`). Without that the
  train's band, ?4-4's electric blocks and every waterfall come out a frame wrong. **The level is the scroll most lines
  share** (0.16); lines more than 16 px off it are bands drawn from the hardware's wrapping BG map (the track under the
  train, the clouds over 4-1's roof). The corpus has no roof states: `tests/rooftest.py` uses the room sweep's.
- **The level map is in save RAM**, so `gb_sram()` must be the full 32 KB. The battery save (`wl2.srm`) is the whole 32 KB
  too, as other emulators write it (the user's `.srm` drops in).
- **Objects:** snapshot at `08:72B1` (draw list built), handed over at `$FFE8` (OAM DMA). Drawn only within the game's own
  vertical range (`08:73BA`); horizontally the wide view goes further than the game, which is the point.
- **Not wide:** mode other than 3, the card `$0B`, the end of a stage `$5x`, anything whose BG map doesn't match the level
  (Select menu). One-colour frames (fades) stay wide in that colour. **Loading steps `$x0`** (the game fades the new place
  in there) are drawn when `pixels_agree` (the model gives the real picture's sampled pixels, 97%), else they hold the
  last wide picture's sides; a one-colour frame in a loading step goes wide even after a card. 0.1 held them all, which
  was the user's "wide view flickers in after a screen transition".
- `link.js` names come from the ROM (`readNames`), never typed in. Its MAP is drawn from the level's tiles (live VRAM,
  the block tables, the BG colours as displayed); a picture is taken only from VRAM fetched 300 ms or more into play (the
  app's snapshot can be from the fade). ALL shows only places visited: a 48-row stage leaves other data in map rows 48-95.
- The theme is the stage card's (parchment `#f0d0c0`, maroon `#a04858`/`#561c2c`, pink `#e89080`, ink, Wario's yellow
  `#f8c838`) on a dark maroon-brown `#2e1d22`, in link.js, menu.js, TouchPadView, the borders' fallback (GameView,
  BezelTheme), the icon. The card's grass green (0.2-0.4 background) was harsh on the device (the user): no green.
- **ENEMIES AT THE EDGE** (`wake.c`) patches the core's own ROM copy (`gbx_romall()` in gbglue.cpp: `rombank0_ptr()` is the
  whole contiguous ROM): bank `$0B`'s calls at `$4046`/`$4060` and a routine at `$5A00`/`$5A30` in unused space. The bytes
  are checked against the file first and restored when off; `gb_load` puts it back after a ROM load (`gb_wake_reload`);
  `wide.c` sets the extra distance each frame from where the picture sits (`gb_wake_px`), 0 when the frame isn't wide.
  The app applies the setting on the emulation thread (MainActivity's loop, `wakeEdge`).
- The MAP's ? and the report card are page-only (ROM through `N.rom`, RAM through `N.mem`): link.js "the stage's treasure
  door and secret exit", "TIME ATTACK", "REPORT CARD". Stored: `w2.reveal` (stages shown), `w2.ta`, `w2.cards`.
- **RetroAchievements (0.14)** follows Dual Playbook 13 and Secret of Mana Dual 0.34 (softcore only, off by default, the
  player's own login, only the token kept). gbjni.c calls `wl2_ra_frame` after `gb_run`, `wl2_ra_live` at load/unload,
  `wl2_ra_reset`, and `wl2_ra_state_saved/loaded(path)` after a state, which keep the progress in `<state>.ra` beside it.
  RA's GBC addresses as RetroArch's gambatte gives them (its memory descriptors through rcheevos' rc_libretro.c; 0.15,
  as Shantae Dual 0.61): fixed banks, not the CPU's. `$0000-$7FFF` ROM banks 0 and 1, `$8000` VRAM bank 0, `$A000-$BFFF`
  battery RAM bank 0, `$C000`/`$D000` WRAM banks 0/1 whatever SVBK says, `$FE00-$FE9F` and `$FF00-$FFFF` the core's own,
  `0x10000-0x15FFF` WRAM banks 2-7; nothing at `$FEA0-$FEFF` or from `0x16000` (RetroArch's save-data descriptor never
  reaches battery RAM banks 1-3; 0.14 answered them there). Wario Land II had SVBK 0 and ROM bank 1 at every one of 50
  states' frame ends, so the fixed banks read what the CPU did there. A state's progress waiting for its set survives an
  unload (the menu's retry; 0.15): only live 0, a reset or another state's load drop it. Read only inside a frame (zeros outside: rc_client checks addresses at load). ENEMIES AT THE
  EDGE's ROM patch shows to ROM reads; the playtest codes are allowed (softcore). Text through `Ra.plain` (the game's
  font: capitals, digits, `. , / ' : - % ! & ? " + ( ) = < > # *`). Cards at the top of the picture (GameView.drawCard).
- **Crash reports (0.17):** `CrashReport.step()` lines make the trail (`files/crash/trail.txt`, the last run's in
  `trail-last.txt`): a few per action, never per frame. `[state] foreground/background/closed` from onResume/onPause/
  onDestroy decide "gone while on screen". native/crashlog.c's `W()` markers in gbjni.c say what native code was doing.
  Reports: `Android/data/com.jack.wl2dual/files/reports`, and the player's picked folder (pref `reportTree`, a persisted
  tree grant; `romUri` aims the picker). Settings in a report come from CrashCollect.SETTINGS only: never add `raUser` or
  `raToken`. Naming a native frame: `llvm-symbolizer --obj=<the APK's lib/arm64-v8a/libwl2dual.so> 0x<offset>`.
- **IMPORT SAVE (0.20, Dual Playbook 16):** the game is the judge: `gameCheck` loads the ROM, puts the file in battery
  RAM, runs 120 frames with no buttons and compares save RAM bank 0 with the file (the game checks its save within 20
  frames and rewrites a failing block). Bank 1 is scratch; banks 2-3 are checked by the game too (scrambled, it resets
  progress in bank 0), so bank 0 is the whole verdict. On yes, `SaveFile.setAside` moves `wl2.srm` and every file in
  the states folder to `files/save-backups/<time> before import/` (newest 3), so CONTINUE or a slot can't bring the old
  save back; the folders are a safety copy with no menu row. Launcher only; START waits for the check.

## Open issues / awaiting device check
- **On the Retroid Pocket Duo (Android 16), Nov 30:** 0.1 played by the user (first start, 1-1, 1-2); 0.2 and 0.3 checked
  by Claude in the user's own game: launcher and pause menu in the card theme, the large quiet logo, CONTINUE, WIDE VIEW
  at 60 fps with the MAP showing (every refresh presented; the page about 14% of a core), MAP x1 / x1/2 / ALL, STAGE,
  OPTIONS. Nothing in the log.
- The user's notes on 0.1, all answered in 0.2: logo bigger; WIDE VIEW flickering in after transitions; the MAP to be the
  level drawn like Shantae's, not a block per pixel; the theme still Shantae's.
- Doors and stage starts with 0.2's WIDE VIEW: the user found them smooth on the device (0.3).
- **0.5 on the device (Nov 30, in the user's own game):** the new background, SETTINGS > DISPLAY > ENEMIES AT THE EDGE,
  RESTART STAGE, the MAP's ? (1-2's treasure door), the REPORT CARD (real counts, touch signature, CLEAR, CLOSE), 60 fps
  with every refresh presented, nothing in the log. Not seen there yet: enemies walking in from the wide edge (1-2's
  current held Wario), TIME ATTACK (not unlocked in the user's game), the card opening at an ending, its SAVE.
- Device driving notes: a tap on the Link page moves input focus to the lower screen, so controller presses stop
  reaching the game; tap the top screen first. The user's LINK BUTTONS is LARGE (tabs 24 page px tall): read positions
  from a screenshot before tapping. Test in the user's game by saving to an empty slot first, loading it back after, and
  deleting that slot's files.
- Still to see on the device: the train stages, RESTART STAGE used, SINGLE SCREEN's panel, the title theme's sound.
- The coin counter shows only its top 6 lines at the screen's bottom edge: the game keeps its window at WY 138 in play
  (every corpus state checked), so the corner copy is cut the same way. Showing all 8 lines would be a change of ours.
- Known limits: enemies wake 16-48 px past the real screen's edge, so they appear a little way into the side, not at its
  outer edge (the game's spawn window; widening it is a game change, offered as an option); the rare object the game draws
  into the BG map (2 x 2 tiles) shows as the plain block in the sides; title, stage select, cards and scenes stay 160 wide.
- Not built yet (options for the user): see the README's "Ideas".

## Version history
- 0.20 (2026-12-08): IMPORT SAVE / EXPORT SAVE (the user: "Can I import retroarch srm saves", "make sure wario
  doesn't" have Secret of Mana's import trouble): the game's own verdict, RZIP v1, old save and states set aside, the ROM's
  real name (OpenableColumns). Crash reports and save import made Dual Playbook chapters 15 and 16. tests/save 30 + 24 +
  22. Installed Dec 8 14:00 on the ARBOR GT78_VN (over 0.17), not tried yet.
- 0.18 (2026-12-08): the MagicX One35's crash on START, from 0.17's report: AudioTrack refused 10485 bytes (80 ms at
  32768 Hz, not whole 4-byte frames; that device's minimum didn't win the max). `AudioOut.bufferBytes` rounds up to whole
  frames; a refused track means no sound, not a crash. `tests/audio/run.sh` (85). Not on the One35 yet.
- 0.17 (2026-12-08): what went wrong last run (the user: "Make the app write what went wrong last boot. Can we have it
  write a txt file next to the rom as well?"), for a tester's MagicX One35 that closes on START. Report at the next start
  (Java, native, Android's record, gone while on screen), in the app's reports folder and next to the ROM.
  `tests/crash/run.sh` (32 + 27). Installed Dec 8 13:19 on an ARBOR GT78_VN (Android 12, MT6785, 960 x 640;
  had 0.13), not tried there yet.
- 0.16 (2026-12-04): WIDE VIEW on 4-1's roof (the user: "In the train level, when on top of the train the wide
  rendering breaks"): the level's scroll is the one most lines share, not line 0's, which there is the clouds' band.
  `tests/rooftest.py` (24 checks; 0.15 fails 4 of them); widetest over all 51 stages identical to 0.15. Installed on
  the Retroid Dec 4 21:13, not tried there yet.
- 0.15 (2026-12-04): RetroAchievements fixes (the user: "Yes, make 0.15"). A state's progress waiting for its set (CONTINUE
  offline) survives the menu's retry, which unloads first (0.14 dropped it there, so the counts started again; Portrait
  of Ruin Dual 0.31 and Secret of Mana Dual 0.36 had the fix). RA's memory map now RetroArch's fixed banks, with nothing
  from 0x16000 (Shantae Dual 0.61's finding). PC-tested (jvm.sh 109, ramap.sh 44 and 550 over 50 states, ramenutest.py
  285); installed on the Retroid Dec 4 20:13, not tried there yet.
- 0.14 (2026-12-04): RetroAchievements, softcore (Dual Playbook 13, after Secret of Mana Dual 0.34): SETTINGS >
  RETROACHIEVEMENTS (ON/OFF, LOG IN/OUT), ACHIEVEMENTS in the pause menu, cards over the game, progress with states,
  INTERNET permission. PC-tested (jvm.sh, ramap.sh, ramenutest.py); installed on the Retroid Dec 4, not tried there yet.
- Link 0.2 (2026-12-04): the launcher's island scene behind the setup screen only (the user: "Just the setup screen");
  scene.js added to the Link's page by build_link_apk.sh; setup checked at 5 sizes (393 checks).
- Link 0.1 (2026-12-04): first Wario Land 2 Link (RetroArch nightly + Gambatte over network commands), from Shantae
  Link's app and transport and this repo's Link page. Checked live against RetroArch 1.22.2 on the PC; not on a device.
- 0.13 (2026-12-03): the route note moved from the MAP to STAGE; STAGE's ROUTES chart (link.js drawRoutes, CHAP; test hook
  `_stageView('routes')`), both only with ALT ROUTE NOTES on. tests/linktest.py now uses tests/linkfont.py's full font (the
  app's drawn . ? / were missing from page renders, which made 0.10-0.12 avoid them).
- 0.12 (2026-12-03): routes pinned (WL2-RAM.md "What sets each route"): 2-4's skull block (played on the PC), ?3-4's boss
  -> Chapter 4, ?2-5's boss -> Chapter 3 (new note). NOTES `mark` puts an object's way out on the MAP's ? as S; badges stay
  above the note. _linkState().badges (tests). tools/re/roomrecs.py, roomlists.py, objmap.py, listrefs.py, objlistsrc.py.
- 0.11 (2026-12-03): SETTINGS > GAMEPLAY > ALT ROUTE NOTES (pref routeNotes, off; LinkBridge.routeNotes()): link.js NOTES for 1-1, 1-5,
  2-4, 4-4, 4-5, ?3-4. tests/linktest.py --notes. Route research: tools/re/routewriters, routecode, roomwalk, objtypes, findobj,
  whereb, objbank, oddhandlers, handlerjumps, findbytes, peekall, dis_at.sh.
- 0.10 (2026-12-02): 1-1's MAP note (stay in bed: the secret chapter); link.js NOTES, per stage, for routes no door shows.
- 0.9 (2026-12-02): the report card opens on a new $D521 ending bit (the 5 story endings; ?2-5 is not one); the
  launcher's island scene after the title's, in square pixels and 15-bit colours; the adaptive coin icon.
- 0.8 (2026-12-02): the room sweep (tests/roomsweep.py, roomlink.py): all 395 rooms fine; the MAP reads the new room
  300 ms after a door (it lagged up to a second).
- 0.7 (2026-12-02): the MAP at x1/2 by default; the launcher's pixel art scene (menu/scene.js).
- 0.6 (2026-12-01): the report card no longer opens on the game's scratch use of the progress bytes.
- 0.5 (2026-11-30): the green background (the user: harsh) is a dark maroon-brown everywhere.
- 0.4 (2026-11-30): the user's picks 1, 5, 10, 12: ENEMIES AT THE EDGE; the MAP's ? (treasure door, secret exit); TIME
  ATTACK splits and best; REPORT CARD with a signature.
- 0.3 (2026-11-30): the Link page takes the font when the first start has read it; the launcher's device line readable.
- 0.2 (2026-11-30): the user's notes from the device. WIDE VIEW draws the loading steps (no flicker after doors and stage
  starts); the Link MAP drawn from the level's tiles (x1, x1/2, ALL of the places visited, drag, tap); the stage card's
  theme everywhere (was Shantae's purple); the quiet logo twice the size, cut cleanly; the Link page keeps its tabs
  through doors.
- 0.1 (2026-11-30): first build. WIDE VIEW; first-start capture (title theme, title, font); launcher and pause menu in the
  game's font over its title; RESTART STAGE; Link page (MAP, STAGE, OPTIONS, quiet screen, FF); playtest codes (999 coins,
  99,999 coins, all stages open, stage warp).
