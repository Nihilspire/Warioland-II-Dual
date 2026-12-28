# Wario Land 2 Dual 0.25

Wario Land II (Game Boy Color) for dual-screen Android handhelds: the game on one screen, wider than the Game Boy's,
and a companion page (the Link screen) on the other. Emulator: libretro-gambatte @ 77f2567 (GPL v2, licence in the app)
with `native/gambatte-dual.patch`. **Nothing from the game ships:** you pick your own ROM, Wario Land II (USA, Europe)
(CRC32 `047BDF80`); on first start the app reads its title theme, title screen and font from it.

## WIDE VIEW
The level carries on beside the Game Boy's picture, as wide as the screen (256 x 144 on a 16:9 screen), drawn from the
game's own level map and live tiles and colours; the real picture stays exact in the middle. Enemies and items in the
sides are the game's own objects, on the same frame as the middle. The coin counter moves to the wide picture's corner.
It keeps to the room the camera is in, stops at the room's edges as a wide game would, and carries the train stages'
moving track on. Through a door or at a stage's start it stays wide: the new place fades in with its sides (0.2). The
title, stage select, cards and story scenes stay the Game Boy's shape. SETTINGS > DISPLAY > WIDE VIEW turns it off.

**ENEMIES AT THE EDGE** (SETTINGS > DISPLAY, on with WIDE VIEW, 0.4): the game wakes enemies 16 px past the Game Boy's
edge, so in the wide sides they appeared out of nothing. Now they also wake 16 px past the wide picture's edge and walk
in. It's a small change to the game: the game's own wake-up stays as it was and a second one is added further out, so an
enemy can only wake earlier, never later (`native/wake.c`).

Known limits: the odd object the game draws into the background (a 2 x 2 tile picture) shows as plain level in the sides;
enemies that come into view by climbing or falling (not walking sideways) still wake where the game wakes them.

## Screens
| Setup | What happens |
|---|---|
| Dual screen (Retroid Pocket Duo, Surface Duo spanned) | Game on one, Link on the other |
| Second display (AYN Thor, HDMI) | Link on the second display |
| One screen | The game fills it; SETTINGS > SCREENS > LAYOUT: SINGLE SCREEN slides Link in from the right edge (arrow or L1) |

## Link screen
Maroon header bars, cream and pink panels and line icons with tick boxes, in the stage card's own font (0.23, after the
user's picture; 0.2-0.22 had the card's scroll). A strip under the MAP shows coins, treasure, picture piece and clear.
- **MAP:** the stage drawn from its own tiles and colours (as Shantae Link's map): x1 around Wario (a game pixel a page
  pixel), x1/2 (the default), and ALL, every place Wario has been in this stage, each in its own colours. Wario and the Game Boy's view
  are marked. Drag to look around (it drifts back to Wario); tap the map or the size button to change the size.
  **?** (0.4): this stage's treasure door (T) and secret exit (S), hidden until you tap it (per stage); off the view they
  sit at the map's edge pointing the way; dimmed once found or taken. Read from the game's own block handlers and rooms.
- **STAGE:** the stage card's chapter and story (read from the ROM), the stage's coins and your coin bank, this stage's
  treasure, picture piece and clear, and the game's totals. The **report card** (0.4): the three counters, endings, bank
  and DONE % with a signature you draw with a finger. It opens by itself when a stage that ends the story is cleared for
  the first time; SAVE keeps it, and SETTINGS > SIGNED CARDS shows them (0.23; before, a button on STAGE).
- **TIME ATTACK** (0.4, in the STAGE tab during Time Attack): the game's own clock, a split at each door with the
  difference to your best run, the best time and the sum of your best segments, kept on the device.
- **OPTIONS:** four save states with pictures (tap again to save over or load), PAUSE GAME, BACK TO GAME.
- Outside a stage (title, stage select, cards, scenes) it goes quiet: the game's logo, large, and the FF button. Doors and
  pipes keep the tabs.
- **FF** (bottom right): fast-forward on and off.

## Menus
Launcher: CONTINUE, NEW GAME, LOAD STATE, SETTINGS, EXIT over a pixel art island drawn by the app (0.9: after the title screen's, in square pixels and SNES-style colours), under the game's logo. Pause (Back, the touch pad's
menu button or SELECT+START): RESUME, SAVE STATES, ACHIEVEMENTS (0.14, while a set is loaded), RESTART STAGE (back to the moment the stage started), LINK SCREEN,
SETTINGS, RESET, QUIT TO TITLE. Playtest codes behind the Konami code on the launcher. Menus, the touch pad, the borders
and the icon use the stage card's colours too. The icon (0.9) is an adaptive one: a gold coin over maroon rings with DUAL, drawn by tools/make_icon.py (nothing from the game).

## RetroAchievements (0.14, softcore; fixes in 0.15)
SETTINGS > RETROACHIEVEMENTS: ON/OFF (off at first), LOG IN (the app's own box; the password goes once to RA and only
the token is kept) or LOG OUT, ACHIEVEMENTS (the whole set in rc_client's groups with RA's badges, downloaded and kept),
and lines saying who's logged in and how many of the set's achievements you have. Cards at the top of the game picture
for unlocks, the set loading, offline and back. Progress goes with each save state (`<state>.ra`). The ROM the app is
made for (MD5 `b7598a51e0acc0d74ca8f464826371ed`) is RA's game 14221; RA's "Warning: Unknown Emulator" entry is
hidden. From Secret of Mana Dual 0.34 and the Dual Playbook's chapter 13; rcheevos 12.3.0 (MIT) in `native/rcheevos`.
## What players find frustrating, and what this does about it
From reviews, forums and guides (Nov 30 2026): the big knockback and coin loss on a hit; bosses throwing Wario out of the
arena and the fight starting over; getting lost, and secret exits and treasure doors that are easy to miss; the two
after-stage mini-games (the card game and the number game) about 50 times each; no way to restart a stage; the game
waiting on the ending screen until a soft reset; the camera showing little ahead; a freeze from Left and Right together.

0.1 does: WIDE VIEW (more of the level ahead and behind); the Link MAP and STAGE pages (where you are, what's left in this
stage); RESTART STAGE; FF and save states; Left and Right together are filtered by the core, so the freeze can't happen.

## Ideas (for the user to pick; 1, 5, 10 and 12 built in 0.4)
1. ~~Wake enemies at the wide view's edge~~: ENEMIES AT THE EDGE, 0.4.
2. KEEP COINS on hits (an opt-in assist).
3. Less knockback (opt-in).
4. Boss fights that don't throw Wario out (opt-in).
5. ~~Treasure door and secret exit markers on the MAP, hidden until tapped~~: the MAP's ?, 0.4.
6. Number game helper on the Link screen: which digits still fit the tiles turned.
7. Card game helper: a longer look, or the match shown (opt-in).
8. Transformation timers (fat, bouncy, zombie...) and what turns each back.
9. After an ending: the Link screen says how to carry on (the game waits for a reset).
10. ~~Time Attack splits and best time~~: 0.4.
11. What lives here: the stage's enemies from its own object map.
12. ~~End report card with the game's three completion counters and a signature~~: 0.4.
13. WIDE VIEW on the title, stage select, cards and scenes too.
14. Wario Land 2 Link: the same Link page for RetroArch.

## Build (WSL)
```
bash tools/setup_work.sh        # once: work folder, build tree, core checkout
bash tools/build_host.sh        # desktop test driver
bash tools/build_apk.sh         # out/Wario Land 2 Dual <VERSION>.apk
bash tools/check_apk.sh         # symbols, exports, contents
python3 tools/make_source_zip.py
```
No Gradle or NDK: clang against a stub bionic sysroot, aapt, javac, dx, apksigner (see the Dual Playbook, 08).

## Test
`tests/widetest.py`, `tests/flashtest.py` (WIDE VIEW, over a corpus of all 51 stages), `tests/linktest.py`,
`tests/linksheet.py`, `tests/menutest.py`, `tests/menusheet.py` (pages in headless Chromium), `tools/re/transition.py`
(a transition frame by frame), `tests/roomsweep.py` + `tests/roomlink.py` (every room of every stage, reached through
the game's own doors, with WIDE VIEW and the Link page checked in each), `tests/rooftest.py` (WIDE VIEW walking on the
trains' roofs), `tests/ra/jvm/jvm.sh`, `tests/ra/ramap.sh` and
`tests/ramenutest.py` (RetroAchievements, against a stand-in server only), `tests/crash/run.sh` (crash reports: real
native crashes on the PC, and the report's rules on the PC's JVM), `tests/audio/run.sh` (the sound buffer's size), `tests/save/run.sh` (IMPORT SAVE: the file's rules on the JVM, the game's own verdict on the real core, the SYSTEM page). See CLAUDE.md.

## Changes
### 0.25 (2026-12-24): SCREEN LOOK's lines and light evened
Two faults of the shader the Duals share, found and mended first in Koudelka Dual 0.14.
- **LCD GRID:** at sizes that aren't whole numbers some dark lines came out faint or weren't there at all (the Link screen on a 1920 x 1080
  screen, at 4.5 to one; the Konkr's game, at 4.44, and Link screen, at 2.67). Now a screen pixel takes the share of the line that lies in it: the weakest line across has
  98% of the strongest's strength or more, the weakest of the fainter lines down 90%. The lines are a little softer for it.
- **CRT CURVED and CRT FLAT:** a scanline, wider where the picture is bright, carried more light there. Patches of one colour came out at 0.80
  to 1.17 of their light; now they're at 0.96 to 1.02 (near-white ones 0.87 or more: a pattern can't be brighter than the screen).
- OFF is 0.24's picture to the bit. PC tests: `tests/look/screen_look.py even` (new, 402 checks; 0.24's shader fails 123), and the look's others.

### 0.24 (2026-12-24): SCREEN LOOK (the user: "Add the Screen Look and then send")
- **SETTINGS > DISPLAY > SCREEN LOOK: OFF / LCD GRID / CRT CURVED / CRT FLAT**, off at first, the Dual Playbook's standard: on the
  game, the Link screen and the menus together, seen as it's picked. Taps follow the curved glass. RetroAchievements' badge
  pages stay flat, and SINGLE SCREEN's small signed card stays plain, so its time can be read.
- **Crash reports:** closing the app from Android's settings no longer gives a false "closed unexpectedly" at the next start.
- PC tests: `tests/look/screen_look.py` (new): the app's own GL class 134 checks, the Link page 213, the menus 62, OFF the same as
  0.23 to the bit on 56 pages; and the older page tests.

### 0.23 (2026-12-22): the user's picture of a new Link page ("more like this"), then: "Game font. We can remove report card and place signed cards in settings of teh launcher"
- **The Link page's new layout** on MAP, STAGE, OPTIONS, TIME ATTACK, ROUTES and the report card: full-width header bars, whole
  stage names, a strip under the map (coins, treasure, picture piece, cleared), progress bars, larger buttons, SAVE HERE on an
  empty slot. Wario's marker is a steady gold ring, no longer blinking.
- **SETTINGS > SIGNED CARDS** (launcher and pause menu): the signed report cards, newest first, with DELETE (SURE?). STAGE's
  REPORT CARD button is gone; the card still opens by itself at an ending. Cards signed before move over at the first start.

### 0.22 (2026-12-15): the user's note on 0.21's render: "You can't read the time the pixels are too small"
- The small report card shows the time on its own line, as large as fits (6x the font), with the date under it (3x).
  0.21 had both on one line at 2x, about 13 pixels tall on a 960 x 640 screen.
### 0.21 (2026-12-15): the user's note: "In single screen mode, the ending report card takes up too much space ... only the signature and time and date are shown, leaving the majority of the game screen visible"
- **SINGLE SCREEN:** after SAVE on the report card, the panel shrinks to a small box at the screen's right edge (4:3, 30%
  of the height) with only the date, the time and the signature, so the credits stay in view. A tap on the box brings the
  whole card back; closing the panel closes the card. With a second screen nothing changes.
- PC tests: `tests/cardsmalltest.py` (21: 16:9, the One35's 3:2, 4:3; the box covers 2-8% of the game's picture, the full
  panel 80-90%). Not on a device yet.
### 0.20 (2026-12-08): the user's request: "Can I import retroarch srm saves", then "Yes build ... Secret of mana had an issue with importing so make sure wario doesn't"
- **SETTINGS > SYSTEM > IMPORT SAVE** (from the launcher): pick a `.srm` or `.sav`. RetroArch's compressed saves
  (RZIP version 1) are opened; version 2 asks you to turn SAVE COMPRESSION off. A clock footer is left out.
- **The game judges the file.** The app boots it in the core for 120 frames (the game checks its save within 20) and
  takes it only if the game leaves its save untouched; a blank, damaged or other game's file is rewritten by the game and
  refused (THE GAME DOES NOT TAKE IT). Secret of Mana Dual refused good Snes9x files with a check of its own (0.38).
- **REPLACE SAVE AND STATES?** The old save and every save state go aside together, because a state holds the save:
  CONTINUE or an old slot would otherwise put the old save back.
- **EXPORT SAVE** (launcher or pause): `<the ROM's name>.srm` where you choose, ready for RetroArch.
- The ROM's name is now its real file name (some pickers gave an id like `msf:73883`).
- PC tests: `tests/save/run.sh` (30 + 24 + 22).
### 0.18 (2026-12-08): the MagicX One35 closed on START; 0.17's report said why
- **The sound buffer's size.** The report (the tester's MagicX One 35: Android 12, MediaTek MT6769, 960 x 640): "Invalid
  audio buffer size", thrown by AudioTrack as the game started. The app asked for about 80 ms or twice the device's
  minimum, whichever is more; at the core's 32768 Hz, 80 ms is 10485 bytes, not a whole number of 4-byte stereo frames,
  and that device's minimum was small enough (or an error) for 10485 to be asked for. Android refuses that. Now rounded up
  to whole frames (10488). Every device that worked before asked for twice its minimum, which is unchanged.
- **A device that refuses the sound track now plays without sound** instead of closing (the trail says NO SOUND).
- PC tests: `tests/audio/run.sh` (new, 85 checks: sizes for 7 rates and 12 device minimums, including errors; the One35's
  case), `tests/crash/run.sh` (59). Not on the One35 yet.
### 0.17 (2026-12-08): the user's request: "Make the app write what went wrong last boot", and a copy next to the ROM
For a tester whose MagicX One35 (Android 12, Helio G85, one 960 x 640 screen) closes the app on START; nothing on the PC
reproduces it (WIDE VIEW at the One35's 216-pixel width ran 66 corpus runs clean).
- **A report of the last run, written at the next start when it ended badly:** a Java error on any thread, a crash in
  native code, Android's own record of a crash, an ANR or a kill (Android 11+), or the app gone while it was on screen.
  Plain text: what went wrong, when, the last steps (a trail of START, the ROM loading, the sound starting, the first
  picture, the menus...), the error with its call chain, what native code was doing, Android's record (for a native crash
  on Android 12+, the readable parts of its tombstone), the device and its displays, the settings (never the
  RetroAchievements name or token), the ROM's CRC, and the app's own log lines from that run.
- **Where:** `Android/data/com.jack.wl2dual/files/reports` (the 10 newest), and **next to the ROM**: the first report asks
  for the ROM's folder (Android's folder picker, opened at the ROM when it was picked with 0.17), and later ones go there
  by themselves. A run of 0.16 that crashed is reported too, from Android's record (no trail).
- `native/crashlog.c`: a signal handler (no malloc, no locks; memory read with process_vm_readv) writes the signal,
  thread, what native code was doing (`crashlog_where`, set in gbjni.c) and the frame-pointer chain as library + offset,
  then hands the crash back to Android's handler. The library is built with `-fno-omit-frame-pointer` now (a clean native
  rebuild) and keeps its symbols, so `libwl2dual.so+0x...` offsets name functions with llvm-symbolizer and the APK's own
  library. `CrashReport.java` (plain Java: the trail, the Java handler, the report) and `CrashCollect.java` (Android).
- PC tests: `tests/crash/run.sh`, 32 native checks (a bad write three calls deep, abort(), a divide by zero, a frame
  pointer into nowhere: each report checked and each child still dies of its own signal; the deep one's frames named
  deep3, deep2, deep1, main by addr2line) and 27 on the JVM (when a report is written and when not, its sections, the
  Java handler passing on to Android's, the tombstone's readable parts, pruning). Not on a device yet.
### 0.16 (2026-12-04): the user's note: "In the train level, when on top of the train the wide rendering breaks"
- **WIDE VIEW on 4-1's roof.** The top 16 lines there are clouds with a scroll of their own. WIDE VIEW took the top
  line's scroll as the level's, so the whole level under the clouds was drawn as if it were the clouds' strip: the sides
  came from the Game Boy's wrapping background buffer, with stale columns in them. It now takes the scroll most lines
  share as the level's; the clouds are the strip that carries on by itself, as the track under the train does.
- PC tests: `tests/rooftest.py` (new, 24 checks: Wario walking on each roof section of 4-1 and the upper sections of
  ?2-3; 0.15 fails the four 4-1 ones), and the WIDE VIEW test over all 51 stages gives the same numbers as 0.15.
### 0.15 (2026-12-04): the user's request: "Yes, make 0.15" (RetroAchievements fixes from the other Duals)
- **Progress kept through a failed fetch.** CONTINUE while offline loads the state's achievement progress before the set
  can come; the retry when you come back from the menu dropped it, so counted achievements started again. It now waits
  until the set loads (as Portrait of Ruin Dual 0.31 and Secret of Mana Dual 0.36).
- **RA's memory map as RetroArch's** (Shantae Dual 0.61's finding): fixed banks (`$4000` ROM bank 1, `$8000` VRAM bank 0,
  `$D000` WRAM bank 1) instead of whatever the CPU has switched in, and nothing from `0x16000`, where RetroArch doesn't
  reach the battery RAM's other banks. In 50 states Wario Land II always had the fixed banks in at a frame's end, so
  achievements already read the same bytes there; an address past `0x16000` is now unsupported here as in RetroArch.
- PC tests: 109 + 9 (the JVM test, with the offline retry; it fails on 0.14's unload), the map against the real core
  (44; 550 over 50 states), the pages (285). Not on a device yet.
### 0.14 (2026-12-04): the user's request: "Read the playbook and add softcore RA support"
- RetroAchievements, softcore only, off by default (Dual Playbook 13), the same parts as Secret of Mana Dual 0.34:
  `native/ra.c` (rc_client, the GBC memory map as RetroArch's gambatte gives it, progress in `<state>.ra`), `rajni.c`,
  `Ra.java` (network, login, pictures, the list; text made plain for the game's font), the cards in GameView, the
  RETROACHIEVEMENTS and ACHIEVEMENTS pages in menu.js. The INTERNET permission (the only one).
- PC tests: the app's Java over the native code against a mock server (116 checks), the memory map against the real
  core (36), the pages at five screen sizes (285). Not on a device yet: the login box, the real set, the cards' look.
### 0.13 (2026-12-03): the user's note: the route text on the STAGE tab, with a flowchart
- With ALT ROUTE NOTES on, the stage's note is on the **STAGE** tab (under TREASURE / PICTURE PIECE / CLEARED), no longer
  over the MAP. The MAP keeps the S marks under ?.
- **ROUTES** (STAGE, bottom left, with the setting on): a chart of where every chapter leads: 1 to 5 and the first ending;
  1-1 to ?1, 1-5 to ?2 (its boss back to 3), 2-4 to ?3 (its boss to 4, its exit to an ending), 4-4 to ?4, 4-5 to ?5. The
  chapter you're in and your stage's way out are gold; chapters not yet open are greyed. BACK returns.
- Notes now use full stops and ? (the app's font has them; the page tests had left them out).
### 0.12 (2026-12-03): the user's note: pin the routes down
- **2-4** (checked on the PC): the way to the secret chapter is a skull block in the floor of a room at the bottom left.
  A shoulder bash from the side knocks it away and the stage ends on the secret route. The note says so, and the MAP's ?
  now marks the skull block with S.
- **?3-4** (from the ROM): the stage has a boss as well as an exit door. Beating the boss leads to Chapter 4; the exit goes
  on in the secret chapter. Note rewritten (0.11's "cross-shaped room" wording came from guides); S marks the boss.
- **?2-5** (from the ROM): new note. Beating its boss always takes you back to Chapter 3 (it has no other exit).
- The ? badges stay above the note box instead of sliding under it.
### 0.11 (2026-12-03): the user's note: pin down the routes to other chapters; their notes an option, off by default
- **SETTINGS > GAMEPLAY > ALT ROUTE NOTES** (OFF by default): on the MAP, a note at the bottom says how this stage can lead
  to another chapter. 0.10's 1-1 note now shows only with it on. Stages with a note, and how sure each is:
  - 1-1 (stay in bed): played on the PC.
  - 1-5, 4-4, 4-5 (a secret exit): the exit block is in the ROM and the MAP's ? shows it as S; the way there is the
    guides'.
  - 2-4 (break the wall at the bottom left of the second room, past the skull block) and ?3-4 (one of the cross-shaped
    room's two doors leads to chapter 4): an object sets these routes, not a block; the notes follow the guides, which
    disagree on which ?3-4 door is which, so that note doesn't say.
  - ?2-5 has no note: it also ends by an object, and what sends it back to 3-1 isn't pinned down.
- The note's ink turns maroon once the chapter it leads to is open.
### 0.10 (2026-12-02): the user's note: say on the MAP that staying in bed in 1-1 leads to a secret chapter
- In 1-1 the MAP shows a note: stay in bed, press nothing at the start, and Wario sleeps in, which leads to a secret
  chapter. Checked on the PC: left in bed, the game sets the secret route about 5 s in and the stage ends into ?1-1. The
  note's ink greys once that chapter is open.
### 0.9 (2026-12-02): the user's notes: the report card at every ending; an island launcher; an adaptive icon
- **Endings.** The game has 6 end routines: 5 story endings (5-5, ?1-5, ?3-5, ?4-5, ?5-5), each setting a bit of `$D521`,
  and Time Attack's (no bit). ?2-5 is not an ending: it is a secret route back to 3-1. The report card now opens when a
  new `$D521` bit appears (any of the 5), read twice as in 0.6; 0.4-0.8 keyed it to cleared stages and listed ?2-5 as one.
  `tests/endingglitch.sh`: the 40 scratch flashes never open it, ?2-5 cleared doesn't, each of the 5 endings does.
- **Launcher.** The backdrop is an island after the title screen's: pale aqua sea, a tilted island with a crescent of woods
  round its left and back, a rose castle with red roofs on the sand, a rock off its front left with ripples, waves, a
  sailboat, gulls and clouds (all drawn from scratch). The menu now draws at a whole-number scale (square pixels: 4 x 4 on
  a 1920 x 1080 screen), in 15-bit colours, 41 in all in five groups of at most 16, no blending.
- **Icon.** An adaptive icon (background, foreground and monochrome layers) in the playbook's format, the user's pick of
  three options: a gold coin. `tools/make_icon.py coin app/res`; `--sheet` shows all three, `--lab` exports a Pixel Icon
  Lab project.
### 0.8 (2026-12-02): the user's request: a sweep of every room, checking WIDE VIEW and the Link page
- Every room of every stage, reached on the PC through the game's own doors (the STAGE WARP code, then each door the
  ROM's room table lists): 395 rooms in 51 stages, 912 door landings. WIDE VIEW: 0 frames not wide in 272,000 frames of
  play; the self-check 0.003% wrong (coins taken a frame early, as before); all 400 wide pictures looked over. Link page:
  every room's MAP shows the room the game is in and matches the game's picture at the camera (92-98%, the rest Wario
  and enemies); ALL lists every room visited; no page errors.
- Found and fixed: after a door the MAP took up to a second to show the new room (it waited for its next 600 ms
  picture read). It now reads the new room as soon as 300 ms of play have passed.
### 0.7 (2026-12-02): the user's notes: MAP at x1/2 by default; a pixel art scene for the launcher
- The MAP starts at x1/2 (a size picked before is kept).
- The launcher's backdrop is a pixel art scene drawn by the app (`app/assets/menu/scene.js`, nothing from the game), as
  Shantae Dual's night city and Portrait of Ruin Dual's castle: a sunset over a pirate sea, a castle on a cliff with lit
  windows and yellow pennants, a pirate ship against the sun, the sun's road shimmering, drifting clouds, gulls, a
  swaying palm, a treasure chest with glinting coins. The game's logo is cut from the title the player's ROM drew on
  first start (as on the Link page's quiet screen). It moves at 20 frames a second on the launcher only, and stops
  while the game plays. 0.1-0.6 showed the whole title screen.

### 0.6 (2026-12-01): the user's note: the ending card "popping up randomly during play"
- The REPORT CARD no longer opens by itself at stage starts. As a stage's card ends (screen $0D) the game uses the
  stages-cleared bytes ($D521-$D528) as scratch for a frame or two (`04 04 04 ...`, then puts them back); 0.4 and 0.5
  could read that and take it for 4-3's first clear. The page now takes the progress bytes only when two reads in a
  row agree and the card isn't up. `tests/endingtest.py` (the game: 20 of 51 corpus states show the scratch, all at
  $0D), `tests/endingglitch.sh` (the page: 0.5 opened the card at the 4th of 40 flashes, 0.6 at none; a real clear
  still opens it).

### 0.5 (2026-11-30): the user's note: "The green is harsh on the ui"
- The Link page, the menus' pages, the first-start screen and the icon: the grass green background is now a dark
  maroon-brown (`#2e1d22`) under the same parchment and maroon. Ahead-of-best splits are blue, SAVED is maroon, the side
  HUD's C is parchment. On the Retroid Pocket Duo: the new background, ENEMIES AT THE EDGE's setting, RESTART STAGE,
  the MAP's ?, the report card's touch signature, 60 fps; enemies at the edge in play and TIME ATTACK still to see there.

### 0.4 (2026-11-30): the user's picks from the ideas list: 1, 5, 10, 12. PC-tested; not yet on the device.
- ENEMIES AT THE EDGE (idea 1): a second object scan at WIDE VIEW's edge (`native/wake.c`). Corpus: objects first seen
  at 224-239 px from the camera instead of 176-191; over all 408 states 231 objects woken instead of 139 and no wake-up
  found every slot taken; 402 of 408 runs of the same input end in the same place.
- The MAP's ? (idea 5): each stage's treasure door and secret exit from the game's block handlers and room table; all
  50 stages have their treasure door; secret exits in 1-5, 4-4 and 4-5 (the others are events). 2-1's door checked in
  the game: Wario pressing UP there goes to the treasure game.
- TIME ATTACK splits and best (idea 10), from the game's clock ($D542) and room number ($D535).
- REPORT CARD with a signature (idea 12), on an ending's first clear or from STAGE.

### 0.3 (2026-11-30)
- The Link page takes the game's font when the first start has read it (on a first start 0.1 and 0.2 kept a system font
  until the app restarted). The launcher's device line is readable on the title's sea.
- On the Retroid Pocket Duo: launcher, quiet screen, CONTINUE into the user's game, WIDE VIEW at 60 fps with the MAP
  showing (every refresh presented), MAP x1 / x1/2 / ALL, STAGE, OPTIONS and the pause menu seen working (0.2 and 0.3).
  Doors and stage starts with 0.2's WIDE VIEW: smooth on the device (the user, with 0.3).

### 0.2 (2026-11-30): from the first device run (the user's notes)
- WIDE VIEW no longer flickers in after a transition. 0.1 held the game's loading steps: at a stage's start the level
  faded in 160 wide and then widened at once; after a door the new room faded in between the old room's white sides, then
  the sides and the picture's place jumped. Loading frames are now drawn whenever the model gives the real picture's own
  pixels (checked per frame), and a one-colour frame there goes wide. Self-check: 1,588 more wide frames, the same 33,259
  wrong pixels (none in the new frames); 0 border flashes.
- Link MAP drawn from the level's real tiles, like Shantae Link's, with x1, x1/2 and ALL (the places visited).
- Link page, menus, touch pad, borders and icon themed on the stage card (they were Shantae's purple and gold).
- The quiet screen's logo twice the size, cut cleanly from the title's banner (no frame lines; white inside the letters
  kept). The Link page keeps its tabs through doors (0.1 flashed the logo at every door).

### 0.1 (2026-11-30): first build. Desktop-tested only; not yet run on a device.
- WIDE VIEW written for Wario Land II (`native/wide.c`), with a per-line record in the core.
  Tested: 2.05 billion pixels of the middle checked against the drawing model over 94,042 wide frames, 99.998% exact (the
  rest: coins being picked up, a frame early in the sides); 182,241 side sprite pieces against the real OAM, 99.86%
  exact; no border flashes in 1.38 million frames of all 51 stages.
- First-start capture: title theme, title screen, the Chapter 1 card's font and frame.
- Launcher and pause menu in the game's font over its title; RESTART STAGE.
- Link page: MAP, STAGE, OPTIONS (save states), quiet screen, FF.
- Not reached on the desktop: the device itself (layout, touch, panel, sound, speed).
