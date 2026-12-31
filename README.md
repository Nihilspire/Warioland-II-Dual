# Wario Land 2 Dual 0.25 and Link 0.2

*Wario Land II* (Game Boy Color, USA/Europe) on two screens: the game on the main screen, drawn wider than the Game
Boy could, and a companion page (the Link screen) on the other. The Link screen shows a live map of the stage, what
you've collected and what's left, and where the hidden treasure doors and secret exits are, if you want to know.

<img width="1280" height="640" alt="social-preview" src="https://github.com/user-attachments/assets/75d6b38a-8117-4efe-8af7-e430c279c1f2" />


## Two apps: DUAL and LINK
Pick one. Both give you the Link screen; they differ in what runs the game.

| | **Wario Land 2 Dual** | **Wario Land 2 Link** |
|---|---|---|
| What it is | Standalone: plays the game itself, with added features | A second-screen companion for the game running in **RetroArch** |
| Download | `Wario.Land.2.Dual.0.25.apk` | `Wario.Land.2.Link.0.2.apk` |
| Runs the game | Its own built-in gambatte core | RetroArch nightly with the Gambatte core |
| WIDE VIEW, ENEMIES AT THE EDGE, RESTART STAGE | Yes (they change how the game is drawn and played) | No (it only reads the game) |
| Launcher, pause menu, touch pad, controller mapping | Its own | RetroArch's |
| MAP, ?, STAGE, ROUTES, report card, FF | Yes | Yes |
| Save states | Four slots with pictures, quick save, CONTINUE | RetroArch's slots 1-4, from the Link screen |
| RetroAchievements | Its own (softcore, see RetroAchievements) | RetroArch's own |

**DUAL** is everything in one app: the sections below (What it does, Install, Screens, Controls, Settings, Saves) are
about it.

**LINK** hooks up to RetroArch: it reads the game's memory as you play, over RetroArch's network commands, on the same
device (Android 6.0 or newer, any CPU). Use it if you'd rather keep playing in RetroArch, with your own shaders,
controls and saves. The port is fixed at 55355.
1. Install **RetroArch nightly** (the network commands it needs are in recent builds) and the **Gambatte** core.
2. In RetroArch: **Settings > Network > Network Commands: ON**, **Network Command Port: 55355** (the default).
3. Load your *Wario Land II* (USA, Europe) file in RetroArch with Gambatte.
4. Install `Wario.Land.2.Link.0.2.apk`, open it on the second screen, and tap **PICK ROM** once to choose the same game
   file. The Link reads the level layout and stage names from it (nothing from the game comes with the app).
5. Play. The setup screen tells you what's missing if the Link can't see the game (RetroArch not answering, no game
   loaded, another game, wrong core).

On the Link screen's OPTIONS: four save slots (RetroArch's slots 1-4), **RETROARCH MENU** (opens RetroArch's Quick
Menu), ROUTE NOTES on or off, and the button size. The Link's colours match RetroArch's Gambatte at its default colour
settings.

Link's known limits: RetroArch can't hand over everything the Dual reads, so the Link rebuilds the level from your game
file. Coins and blocks you took in this stage before the Link was watching show as untaken until Wario passes them
again. The game's font shows up after the first chapter card the Link sees. There are no save-slot pictures.

## AI assisted?
- Feel free to skip if you feel strongly about the topic. Initial RAM mapping and code was done with assistance of
  Claude's `Opus 5.5` model. Code is open source so feel free to human it up if you want to.

An unofficial fan project for Android. You need your own copy of the game: nothing from the game comes with the app.

## What it does
- **16:9 wide rendering (WIDE VIEW):** the level carries on at both sides of the Game Boy's picture, as wide as a 16:9
  screen, drawn from the game's own level and colours. Enemies and items in the sides are the game's own, and with
  ENEMIES AT THE EDGE they wake at the wide picture's edge and walk in instead of popping up. Title, stage select,
  stage cards and story scenes stay the Game Boy's shape.
- **Live mini-map (MAP):** the stage drawn from its own tiles, at x1/2, x1 or ALL (every place you've been in this
  stage). Drag to look around; it drifts back to Wario.
- **Treasure doors and secret exits:** tap **?** on the MAP to mark this stage's treasure door (T) and secret exit (S).
  Hidden until you ask, per stage, and dimmed once found.
- **Tracks collectibles as you play (STAGE):** the chapter and story, the stage's coins and your coin bank, this
  stage's treasure, picture piece and clear, and the game's totals.
- **Alternative routes:** with ALT ROUTE NOTES on, STAGE says how this stage can lead to a secret chapter, and
  **ROUTES** shows a flowchart of where every chapter leads. Off by default, as it gives the secrets away.
- **Report card:** your stages, treasures, picture pieces, endings, coin bank and DONE %, signed with a finger and
  kept on the device. It opens by itself when you reach an ending for the first time, over the credits. SETTINGS >
  SIGNED CARDS shows the ones you signed.
- **Time Attack splits:** in Time Attack, STAGE shows the game's clock, a split at each door against your best run,
  your best time and the sum of your best segments.
- **RESTART STAGE** in the pause menu: back to the moment the stage started.
- **Fast forward** with one tap (FF on the Link screen, or R1).
- **Save states:** four slots, each with a picture and the date, plus a quick save and CONTINUE.
- **RetroAchievements (softcore):** log in with your RetroAchievements.org account and earn Wario Land II's
  achievements as you play. Off until you turn it on (see RetroAchievements).

## What you need
- **Android 6.0 or newer**, 64-bit (arm64-v8a).
- **Two screens** for the full layout. Played on the Retroid Pocket Duo. On one screen, SINGLE SCREEN gives the game
  the whole screen and slides the Link screen in from the right (see Screens).
- **Your own *Wario Land II* (USA, Europe) game file:** a plain `.gbc` file, not zipped, 2 MB.
  CRC32 `047BDF80`, SHA-1 `ae37915058035df4ceedd72d709f91efb4878eff`. The app checks the file when you pick it: the
  launcher says WARIO LAND II - OK. Another file still starts, but the launcher shows UNKNOWN ROM, and the wide view
  and the Link screen are made for this one only.
- **For RetroAchievements:** an internet connection and a RetroAchievements.org account. The same game file: it's the
  one RetroAchievements links Wario Land II's set to.
- Nothing else: on its first start the app reads the title theme, the title screen and the font from your game file
  (about a second).

## Install
1. Download `Wario.Land.2.Dual.0.25.apk` from the Assets of the latest release:
   <https://github.com/Nihilspire/Warioland-II-Dual/releases/latest>
2. Open it on the device. The first time, Android asks you to allow installs from the app you opened it with (your
   browser or file manager).
3. Start **Wario Land 2 Dual** and choose **SELECT ROM**, then pick your game file. The app keeps its own copy (2 MB),
   so the file can stay where it is.
4. Choose **START**.

**Updating:** install the new APK over the old one. Your saves stay.
**Uninstalling deletes your saves and save states.** Take your save out first with SETTINGS > SYSTEM > EXPORT SAVE.

## Screens
SETTINGS > SCREENS > LAYOUT. SECOND SCREEN is the default.

| LAYOUT | Main screen | Second screen |
|---|---|---|
| **SECOND SCREEN** | The game, with WIDE VIEW | The Link screen |
| **SINGLE SCREEN** | The game fills it; the Link screen slides in from the right (the arrow at the edge, or L1) | Not used |

On a single tall or spanned screen, **SPLIT** (AUTO, OFF, SIDE BY SIDE, TOP + BOTTOM) and **HINGE GAP** divide it into
two. **SWAP SCREENS** puts the game on the other screen. **SECOND DISPLAY** (on by default) puts the Link screen on a
second display when one is connected. **LINK SIDE PANEL** puts the Link screen beside the game on one wide screen.

## Controls
| Button | Does |
|---|---|
| D-pad, left stick | D-pad |
| Right face button / bottom face button | A / B, in the Game Boy's positions |
| X / Y | Turbo B / turbo A |
| Start, Select | Start, Select |
| R1 | Fast forward |
| L1 | Slide the Link screen in or out (SINGLE SCREEN) |
| L2 / R2 | Quick save / quick load |
| Back, Mode, or Select + Start | Pause menu |

Every button can be changed in SETTINGS > CONTROLS > CONTROLLER BUTTONS: pick one, then press its new button; a button
already in use swaps with it. RESET TO DEFAULT puts the table above back. On a device without buttons, an on-screen
TOUCH PAD appears (SETTINGS > CONTROLS: TOUCH PAD AUTO, ON or OFF, and PAD OPACITY).

## The Link screen
Tap a tab at the bottom to switch:
- **MAP:** the live mini-map (x1/2, x1, ALL; drag to look around; tap it or the size button to change the size) and
  **?** for the treasure door and secret exit.
- **STAGE:** this stage's coins, treasure, picture piece and clear, your coin bank and the game's totals. With ALT
  ROUTE NOTES on, the stage's route note and **ROUTES** are here too. In Time
  Attack, the splits.
- **OPTIONS:** the four save states (tap SAVE or LOAD, then again to confirm), PAUSE GAME.
- **FF** (bottom right): fast forward on and off.

Outside a stage (title, stage select, cards, scenes) the Link screen shows the game's logo and the FF button.

## Settings
- **DISPLAY:** SHAPE (10:9 or STRETCH), INTEGER SCALE, COLORS (GBC LCD or VIVID), SCREEN LOOK (OFF, LCD GRID, CRT
  CURVED or CRT FLAT, on both screens and the menus), ALL SPRITES (no flicker past ten sprites a line, ON), WIDE VIEW (ON), ENEMIES AT THE EDGE (ON), 16:9 BORDERS, SHOW FPS.
- **SCREENS:** LAYOUT, LINK BUTTONS (NORMAL, LARGE or LARGER tabs on the Link screen), SPLIT, HINGE GAP, SWAP
  SCREENS, LINK SIDE PANEL, SECOND DISPLAY.
- **CONTROLS:** TOUCH PAD, PAD OPACITY, CONTROLLER BUTTONS.
- **SOUND:** GAME SOUND, MENU MUSIC (the game's title theme, or OFF).
- **GAMEPLAY:** NO SLOWDOWN (ON: the game runs at full speed where the Game Boy slowed down), ALT ROUTE NOTES (OFF).
- **SIGNED CARDS:** the report cards you signed at the endings, one at a time, with DELETE.
- **RETROACHIEVEMENTS:** ON or OFF (OFF), LOG IN or LOG OUT, ACHIEVEMENTS; under them, who's logged in and how many of
  the set's achievements you have (see RetroAchievements).
- **SYSTEM:** CHANGE ROM, SKIP LAUNCHER, READ THE ROM AGAIN, IMPORT SAVE, EXPORT SAVE.

## Saves
- **The game's own save** is kept in the app, the same 32 KB battery save other emulators write.
- **CONTINUE** starts where you left off: the app saves your place when it goes to the background.
- **SAVE STATES:** four slots, each with a picture and the date. Press SAVE or LOAD, then again to confirm.
- **Quick save and load** (L2 / R2) use a separate slot.
- **IMPORT SAVE** (SETTINGS > SYSTEM, from the launcher): bring in a save from RetroArch or another emulator (`.srm`,
  `.sav`, 32 KB). The app first boots it in the game and takes it only if the game accepts it. Your current save and
  your save states are set aside (a save state holds the save, so an old one would bring the old save back). If
  RetroArch says the file is compressed, turn off Settings > Saving > SaveRAM Compression and save again.
- **EXPORT SAVE**: your save as `<the ROM's name>.srm`, for RetroArch or another emulator.
- **Pause menu:** RESUME, SAVE STATES, ACHIEVEMENTS (while a set is loaded), RESTART STAGE, SETTINGS, RESET, QUIT TO
  TITLE.

## RetroAchievements
SETTINGS > RETROACHIEVEMENTS: turn it ON, then LOG IN with your RetroAchievements.org name and password.
- **Softcore only.** Save states, fast forward, NO SLOWDOWN and the rest all stay usable; hardcore isn't offered.
- **The game file:** *Wario Land II* (USA, Europe), the one the app is made for, is the file RetroAchievements links the
  set to. With another file the game says there are no achievements for it.
- **Your password** is typed into the app's own box and sent once, over HTTPS, to retroachievements.org. The app keeps
  only the login token it gets back. LOG OUT forgets it.
- **What's sent to retroachievements.org:** your user name and token, the game's fingerprint (a hash of the ROM, not
  the ROM), each achievement you unlock, and while you play, every couple of minutes, what you're doing in the game
  (rich presence). Nothing is sent while RETROACHIEVEMENTS is OFF.
- **Pictures:** the first time the set loads, each achievement's badge and the game's icon are downloaded from
  media.retroachievements.org (nothing of yours is sent with them) and kept on the device. A picture that couldn't be
  downloaded is tried again later.
- **ACHIEVEMENTS:** in the pause menu and SETTINGS > RETROACHIEVEMENTS once the set is loaded. The whole set in groups
  (recently unlocked, almost there, locked, unlocked), each with its badge (grey until you have it), points,
  description, the date you got it or how far along you are, whether it's missable, and, once you have it, how many
  players have it too. Up / down moves a row, left / right a group; the list scrolls by finger too.
- **RetroAchievements' own warning:** RetroAchievements adds an entry of its own to the set for apps it doesn't list,
  "Warning: Unknown Emulator" (0 points; it says hardcore can't be earned, and this app is softcore only anyway). The
  app leaves it out of the list, the counts and the messages, so the numbers are the set's own.
- **Messages:** an unlock shows at the top of the game picture with its badge, title and points; so do the set loading
  (how many you have), going offline and coming back.
- **Progress** toward counted achievements is saved with each save state and comes back when you load it, also when the
  state loads before the set has arrived (CONTINUE right after the app starts, or with no connection): it goes in once
  the set loads.
- **Offline:** an unlock still shows, and is sent when the connection comes back.
- **Wario Land 2 Link** has none of this: RetroArch, which runs the game there, has RetroAchievements itself.

## If the app closes by itself
At its next start the app writes a report of what went wrong and offers to save it **next to your ROM** (pick the folder
your ROM is in; later reports go there by themselves). It's a plain text file, `Wario Land 2 Dual crash <date>.txt`:
please send it with your bug report. It holds the device, the settings, what the app was doing and the error, never
your passwords, account names or saves. Copies are also kept in `Android/data/com.jack.wl2dual/files/reports`.

## Known issues
- **Wario Land 2 Link** is checked on the PC against RetroArch 1.22.2 only so far, not yet on a handheld.
- **Checked on the PC only so far:** SCREEN LOOK, SIGNED CARDS, the Link screen's new layout, ALT ROUTE NOTES and ROUTES, enemies walking in at the wide edge, Time Attack's
  splits, the report card opening at an ending, SINGLE SCREEN's slide-in panel, the train stages, a second display.
- WIDE VIEW: enemies wake a little way into the side rather than right at its outer edge; the rare object the game
  draws into the background shows as plain level in the sides.
- The coin counter in the wide picture's corner is cut at the screen's bottom edge, as the game cuts its own.
- RetroAchievements: unlocks made offline wait in memory; if the app is closed before the connection comes back, they
  aren't sent. Checked on the PC against a stand-in server only so far, not yet on a handheld with a real account.

## Source and licence
Wario Land 2 Dual and Link are free software under the GNU General Public License, version 2 (the licence of the
gambatte core the Dual is built on). The sources are beside the APKs: `Wario.Land.2.Dual.0.25.source.zip` for the Dual
0.25 build, and `Wario.Land.2.Link.0.2.source.zip` for the Link 0.2 build (this repository as released). Building is in
`DEVELOPMENT.md`; the Link app's own notes are in `linkapp/README.md`.

## Credits
- **Emulation:** gambatte by sinamas and contributors, libretro port (GPL-2.0, <https://github.com/libretro/gambatte-libretro>),
  with this project's patch for the wide view.
- **Wide view, map, RAM map and route notes:** this project's own work from the game's ROM and RAM.
- **RetroAchievements:** rcheevos by the RetroAchievements team (MIT, <https://github.com/RetroAchievements/rcheevos>).
  This app isn't affiliated with RetroAchievements.org.
- **Link:** talks to RetroArch (<https://www.retroarch.com>) through its network commands; not affiliated with RetroArch
  or libretro.

*Wario Land* is a trademark of Nintendo. This project isn't affiliated with or endorsed by Nintendo.
