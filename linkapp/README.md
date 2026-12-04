# Wario Land 2 Link (RetroArch)

A second-screen app for Wario Land II (USA, Europe) (GBC, CRC32 `047BDF80`) played in **RetroArch nightly** with the
**Gambatte** core. It is the Dual's Link page (`app/assets/link`, the same file) on its own, reading the game over
RetroArch's network commands (UDP 55355 on the same device) instead of from a built-in core. Package `com.jack.wl2link`,
made the way Shantae Link was (Dual Playbook).

## Setting up (the app's own setup screen says the same)
1. RetroArch nightly: Settings > Network > Network Commands ON, port 55355.
2. Core: Gambatte. Load Wario Land II.
3. Open Wario Land 2 Link, PICK ROM once (the player's own ROM file: the page reads the level data from it; nothing from
   the game ships in the APK).

## Files
- `src/com/jack/wl2link/MainActivity.java`: the WebView (not focusable, so the game keeps the controller), the bridge
  `window.RA` (memory, status, commands, the ROM), the ROM picker and its CRC check.
- `src/com/jack/wl2link/RetroArch.java`: the UDP transport (Shantae Link's): a block cache read in rounds, hot blocks
  every `hotMs`, the rest every `fullMs`, `GET_STATUS`/`VERSION` once a second, paced commands for the slot hotkeys.
- `ra.js`: builds the `window.Native` the page expects from `window.RA`. What RetroArch can't reach is rebuilt (the level
  map from the ROM, kept up to date from the BG map; the block attributes from ROM bank `$3C`; palettes from the game's
  copies at `$C780`/`$C7C0`); WL2-RAM.md "Wario Land 2 Link (RetroArch)" has the details.
- The build also adds the Dual launcher's island scene (`app/assets/menu/scene.js`, drawn from scratch) to the page; it is
  drawn behind the setup screen only (link.js `raIdleScene`: wide screens put the scroll left and the island right, tall
  ones the island above the scroll). The Dual's own Link page doesn't load it and is unchanged.
- `res/`: name and the coin icon with LINK (`ICON_WORD=LINK python3 tools/make_icon.py coin linkapp/res`).

## Build and test
```
bash /home/claude/wl2-dual/tools/build_link_apk.sh          # out/Wario Land 2 Link <VERSION>.apk
python3 /home/claude/wl2-dual/tools/make_source_zip.py --link
python3 /home/claude/wl2-dual/tests/ralinktest.py [--stages=13,1A]
```
Bump `VERSION` in MainActivity.java on every build. Key: `tools/wl2link.keystore` + `.pass` (made by the first build;
never in git or a zip; keep both, updates need them).

`tests/ralinktest.py` (headless Chromium, `tests/mock_ra.py` answers as RetroArch's Gambatte does from corpus dumps):
every stage's MAP picture, STAGE tab and ? marks against the Dual's page, a live block change, the font from a card,
the setup screen and OPTIONS at several sizes and button scales, and what the buttons send.

**Live on a Windows PC** (real RetroArch, `C:\RetroArch-Win64`, Windows Python):
```
py tests\ra_bridge.py ROM SRM OUTDIR [RA_STATE] [--port 55600] [--http 8765]
```
starts RetroArch with network commands and the network RetroPad (port +100), and serves the page on
`http://127.0.0.1:8765/` with `window.RA` backed by a Python copy of RetroArch.java. From the page: `/ra/pad`
(buttons held, e.g. `['R', 1500]`), `/ra/put` (save a data URL into OUTDIR). `tests/ra_compare.py` compares the MAP's
picture (`window._linkCur`) with RetroArch's own `SCREENSHOT`. `tests/ra_state.py` shows or wraps states; a state from
the desktop driver doesn't restore properly in RetroArch's Gambatte (the same commit with netlink, 21 bytes longer:
the screen kept DMG-style palettes), so boot the save and warp instead: on the stage chart, `WRITE_CORE_MEMORY d510 NN`,
A, wait 2.5 s, A.

## What is the same as the Dual's Link screen, and what isn't
Same: MAP (x1, x1/2, ALL of the places visited, drag, tap), the ? (treasure door, secret exit), route notes on STAGE,
STAGE tab (names from the ROM, treasures, routes chart), FF, the game's font. TIME ATTACK and the REPORT CARD are the
same page code reading the same RAM, but haven't been seen working against RetroArch yet.

Different:
- Colours are RetroArch's Gambatte default (accurate correction, front light central): a little lighter than the Dual.
- OPTIONS: four state slots (RetroArch's slots 1-4, saved with the slot hotkeys; no thumbnails), RETROARCH MENU (opens
  RetroArch's quick menu), ROUTE NOTES and BUTTONS size on the page itself (the Dual has them in its settings).
- The font appears after the first Chapter card the Link sees (it is read from VRAM there) and is kept after that.
- No title logo (it would need the game's art): the quiet screen writes the name instead.
- Cells changed before the Link was watching (coins taken in an earlier visit, in the same stage) show as in the ROM
  until Wario sees them again. 36 of 51 stages are identical to the Dual from any point; the rest differ only so.
- After a door with RetroArch paused, the MAP takes the new room when the game runs again.
- No WIDE VIEW, no ENEMIES AT THE EDGE, no RESTART STAGE: those are changes to the game, which only the Dual can make.
