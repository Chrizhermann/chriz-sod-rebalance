# SoD Remix v0.6.18-fix2 — Carried Companion Continuity & Bridgefort Portal Hotfix

Standalone Windows hotfix for **Chriz Easy BG 0.1.2** (and existing SoD Remix v0.6.17 installs).

## What this fixes
- Prevents duplicate SoD companion spawns when you already carry that companion from BG1 (including Baldur's Gate city, Three Old Kegs, Coast Way, Bridgefort, Dragonspear exterior, and camp events).
- Keeps dismissal, boot dialogue, camp travel, and rejoin routes working cleanly for carried SoD and BG1 companions across all SoD camps (`BD1000`, `BD7100`, `BD3000`).
- Fixes Khalid & Jaheira carryover detection and adds Jaheira's greeting when Khalid is already in your party as well as her solo Bridgefort lines when she came north without him.
- Restores the Bridgefort Wardstone portal re-entry block in `BDCUT24.BCS` (and the hostile surrender progression block in `BD2000.BCS`) so re-entering Bridgefort after the first visit no longer stalls on a black screen.
- Also fixes Beamdog's Bridgefort Spellstone Khalid-in-party interjection target (`BDKHALID` -> `KHALIJ`/`BDKHALIJ`) so `BD_SDD200` always progresses cleanly with Khalid in the party.

## How to install
1. **Quit Baldur's Gate completely to the desktop first** (BG2:EE caches cutscene scripts in memory, so reloading a save while the game is open is not enough).
2. Open **Chriz Easy BG** and click **Open game folder**.
3. Extract **all** files from `CSR_COMPANION_HOTFIX-v0.6.18-fix2-windows.zip` directly into that game folder (right next to `chitin.key` and `Baldur.exe`, overwriting existing files).
4. Double-click **`Install-Patch.bat`** and wait until it prints **`[VERIFIED] ...`** and **`SUCCESS! (v0.6.18-fix2)`**.
5. Close the window, launch the game fresh from Chriz Easy BG, and load your save.

## How to uninstall
Quit Baldur's Gate to the desktop first, then double-click **`Uninstall-Patch.bat`** in your game folder.
