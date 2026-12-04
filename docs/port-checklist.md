# Wario Land 2 Dual: port checklist

From the Dual Playbook's template (`DUAL PLAYBOOK\templates\port-checklist.md`), as of 0.5 (2026-11-30).

## Before starting
- [x] Sibling for layout named by the user: Shantae ("actual wide rendering like Shantae")
- [x] Base chosen: Shantae Dual at version 0.60 (the playbook's GBC base)
- [x] ROM in the folder hashed. CRC32: 047BDF80 Region: USA, Europe Game code: CGBWARIOLAND2 (CGB flag $80)
- [x] Decomp or disassembly looked for: none for Wario Land II (Wario Land 1 and 3 have ones)
- [x] User's saves converted: `Wario Land 2.srm` (32 KB, a 100% save) used as is
- [x] `~/wl2-work` created as `/home/claude/wl2-work`, `WL2_WORK` read by scripts
- [x] `CLAUDE.md` and `WL2-RAM.md` started

## Fork
- [x] Copied without `.git`, `out/` and unused targets (3DS, recomp, VC plugin, NDS, RetroArch Link)
- [x] Package `com.jack.wl2dual`, Manifest, prefs `wl2dual`, `loadLibrary("wl2dual")`, soname, JNI prefix, log tag `WL2Dual`
- [x] App label, stand-in icon with no game art, new keystore, `build_apk.sh`, cache path `~/.cache/wl2-dual-build`
- [x] localStorage prefix `w2.`; no kit or capture magic (the capture is three plain files)
- [x] Grepped for the parent's names: none left in app/, native/ (tests not ported keep theirs)
- [x] `.gitignore` covers `tools/*.keystore*`, `*.jks`, `*.pass`
- [x] Password in a one-line `.pass` beside the key, read with `--ks-pass "file:$KS.pass"`
- [x] `tools/make_source_zip.py` copied from the templates, its two names set
- [x] Setup and build scripts agree on the core's checkout path (`~/src/gambatte-wl2`)
- [x] Driver boots the new ROM, `shot` and `dump` work
- [x] Base's 3D view removed (settings, toggle, bridge, assets)

## Carried forward
- [x] `FrameQueue`, UI-thread bitmaps (from Shantae)
- [x] Hotkeys, overclock (NO SLOWDOWN on), HBlank/OAM DMA at normal speed (from Shantae's patch)
- [x] Touch pad AUTO (from Shantae)
- [x] Licence file (`assets/licenses/gambatte-GPLv2.txt`) and a line in SYSTEM
- [ ] `upgradeDefaults` (none needed yet: first version)

## Game
- [x] In-play test from the game's own modes (`Gb.inGame`: $C6F1 3, $C6F2 $x1)
- [x] Constants class, CRC, size limits, ROM extension
- [x] Font from the game (captured from the Chapter 1 card on first start: it's compressed in the ROM)
- [x] Frames and colours from the game (the card's scroll frame; the title as the launcher backdrop)
- [x] RAM map with how each address was established (WL2-RAM.md)

## Screens / launcher / Link
- [x] Dual screen, second display, one screen, SINGLE SCREEN panel (Shantae's, unchanged)
- [x] Launcher backdrop from the title, logo clear, card low; capture waits on the game's state, validated, timed out
- [x] Map drawn from the level's own tiles and colours (x1, x1/2, ALL of the places visited), marker unmissable; status
      from the game; 4 save cards with pictures, tap again
- [x] Quiet screen: the game's logo from the title capture, large, cut cleanly from its banner, FF only
- [x] Theme from the game: the stage card (parchment, maroon rolls, ink) on a dark maroon-brown, on the Link page, menus,
      pad, borders, icon (0.5: no more grass green, harsh as a background)
- [x] End report (REPORT CARD with a signature), treasure door and secret exit on the map (?), Time Attack splits (0.4)
- [ ] NEXT guide, encounter table (ideas list)

## Wide render
- [x] Method chosen by what the game draws: tile map (the level map in save RAM)
- [ ] Renders shown first: the user asked for "like Shantae" (16:9); renders in `..\Renders\Wide view 0.1` for a look
- [ ] Every screen: levels only in 0.1, like Shantae (title, map, cards, scenes stay 160: idea 13)
- [x] Past the map: stops at the section's camera pages (the game's own void inside them)
- [x] Falls back to the native shape where it can't hold (menus, cards, scenes); draws the loading steps' fade-ins when
      its pixels agree with the real picture (0.2), else holds; stays wide through fades
- [x] Off = unchanged (WIDE VIEW off: `view 160`, gb_wide_frame returns 0 at once)
- [x] Long play across all 51 stages, sides checked against the real picture's drawing (tests/widetest.py)

## Before delivering
- [x] Version bumped (0.1)
- [x] APK contents listed: no game data (tools/check_apk.sh)
- [x] Source zip made with `tools/make_source_zip.py`
- [x] README: test status; CLAUDE.md: open issues, awaiting device check
- [x] Lesson added to `porting-log.md`
- [x] Report says where the file is, and what only the device can confirm
