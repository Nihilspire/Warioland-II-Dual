What's new since 0.16. Wario Land 2 Link hasn't changed (still 0.2); its APK is attached again so this release has both apps.

## New: import and export your save
- **SETTINGS > SYSTEM > IMPORT SAVE** (from the launcher): bring in a save from RetroArch or another emulator (`.srm` or `.sav`, 32 KB).
- **The game checks the file first.** The app starts the game with it in the background and takes it only if the game accepts it as its own save. A blank, damaged or wrong file is refused with THE GAME DOES NOT TAKE IT, and your save stays as it was.
- RetroArch's compressed saves are opened. If the app says TURN OFF SAVE COMPRESSION, turn off Settings > Saving > SaveRAM Compression in RetroArch and save again.
- **REPLACE SAVE AND STATES?** Importing replaces your save and clears your save states and CONTINUE, because a save state holds the save and would bring the old one back. The app keeps the old ones in its own storage.
- **SETTINGS > SYSTEM > EXPORT SAVE** (launcher or pause menu): your save as `<your ROM's name>.srm` wherever you choose, ready for RetroArch. Do this before uninstalling to keep your progress.

## New: crash reports
- If the app closes by itself, it writes a report of what went wrong at its next start and offers to save it **next to your ROM** (pick the ROM's folder once; later reports go there by themselves).
- The report lists the steps before the crash, the error, your device and the app's settings. It holds no passwords, account names or saves. Copies are also kept in `Android/data/com.jack.wl2dual/files/reports`.
- Please send the whole file with any crash you report.

## Fixed
- **The app closed on START on some devices** (found on a MagicX One35 through the first crash report): Android refused the size of sound buffer the app asked for. The size is now always one Android accepts, and a device that refuses sound altogether now plays without sound instead of closing.
- The ROM's name is now its real file name. Some file pickers gave an id like `msf:73883`, which the export's file name would have used.

## Known issues
- Import, export and crash reports have been checked on the PC so far, not yet on a handheld.
- The MagicX One35 fix hasn't been confirmed on that device yet.

## Downloads
- `Wario.Land.2.Dual.0.20.apk`: install over 0.16; your saves stay.
- `Wario.Land.2.Dual.0.20.source.zip`: the source for this build (GPL-2.0).
- `Wario.Land.2.Link.0.2.apk` and `Wario.Land.2.Link.0.2.source.zip`: unchanged since 0.13.
