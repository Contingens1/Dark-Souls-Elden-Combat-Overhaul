# Seamless Co-op with ER-Inspired DSR Remake *(experimental, since 0.5.9)*

The steps below are for Windows. On Linux (no two-player session checked yet): section "Linux" in the README.

Two-player play with this mod through **Seamless Co-op for Dark Souls Remastered** (SC). Neither the mod nor this package contains SC files: download SC separately. Tested with SC version **0.0.4**.

> **Note: co-op needs Steam in online mode.** The mod changes the game in memory, and normal play with the mod should be offline (section "IMPORTANT" in the README). We do not know how the game's servers treat modified files in SC sessions. Play at your own risk. You lower it by playing only with a friend, with a session password, with invasions off and on separate SC saves (SC keeps progress in separate `.co2` files).

## Requirements

- Both players have **the same mod release** (same version, shown in the window), **the same preset** and **the same options** in the mod window (`Setup.bat`). The simplest way: both on Normal without changes. A different set of bosses means different enemies on each screen.
- Both players have **the same SC version** and the same scaling settings in `ds1sc_settings.ini`.
- For the first try: no mods from the pages "Graphics mods" and "Other mods".

## Installation

1. Extract the mod and run its **`Setup.bat`** as usual (the window looks for Mod Engine 2 by itself; choose a preset and click "Save").
2. Download Seamless Co-op for Dark Souls Remastered (<https://www.nexusmods.com/darksoulsremastered/mods/899>) and extract it to a **separate** folder (not into the mod folder and not into the game folder). The SC installer and its launcher are not needed.
3. In `SeamlessCoop\ds1sc_settings.ini` both players enter **the same session password**. For the first private try also set `allow_invaders = 0` and `serverless_features = 0`.
4. In the mod window: **Settings → Start co-op** (the file `Launch_SeamlessCoop.bat` does the same). The first time, paste the path to the extracted SC folder (the one that contains the `SeamlessCoop` subfolder). The path is remembered in `seamless_coop_path.txt`.
5. In the game: first each player checks that the character has the SC items. The host creates a session with the **Blessed Eye Orb**, the guest joins with the **Crystal Eye Orb**.

## How it works

On every start `Launch_SeamlessCoop.bat` creates `ER-Inspired_DSR_Remake_coop.toml` from the current `Setup.bat` configuration, adds `ds1sc.dll` to it (before the mod's DLL) and starts the game through Mod Engine 2. After changing the preset or an option and clicking "Save" nothing else is needed.

- Normal play without co-op: the usual `Launch_ER-Inspired_DSR_Remake.bat` (it also checks for updates; the co-op launcher does not).
- To change the SC folder or check the configuration without starting the game, in PowerShell in the mod folder:

~~~powershell
.\Launch_SeamlessCoop.bat -SeamlessCoopPath 'D:\Mods\Seamless Co-op' -ConfigureOnly
~~~

- If `ds1sc.dll` is already added on the "Inne mody" tab, the co-op launcher refuses: remove it there.
- **Version with logs:** `Launch_SeamlessCoop_with_logs.bat` starts co-op with the same DLL as `Launch_with_logs.bat`: the log `bin\er_engine.log`, **F8** and the test panel (`Panel=1` in the `[Debug]` section of `bin\er_engine.ini`, described in the README). Meant for bug reports. Do not use the panel while another player is in the session: the arena reset and flying through walls change game state the other side does not know about.

## Known limitations and what to report

- This is a first version: a full two-player playthrough has not been tested yet. Of special interest: fights with the reworked bosses on the guest's side (health bar, Gwyn's second phase, Gwynfrey and the light wall, the defeat being saved), dodges and jumps as seen by the other player, and the test panel used during a session (better not to).
- SC has its own enemy HP and damage scaling. How it combines with the mod's bosses is not known yet.
- Report bugs as usual (section "Reporting bugs"), noting that it was a co-op session, who was the host, and the SC version.
