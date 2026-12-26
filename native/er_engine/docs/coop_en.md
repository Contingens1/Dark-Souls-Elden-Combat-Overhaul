Two-player play with this mod through **Seamless Co-op for Dark Souls Remastered** (SC). Neither the mod nor this package contains SC files: download SC separately. Tested with SC version **0.0.4**.

> **Note: co-op needs Steam in online mode.** The mod changes the game in memory, and normal play with the mod should be offline (chapter "Start"). We do not know how the game's servers treat modified files in SC sessions. Play at your own risk. You lower it by playing only with a friend, with a session password, with invasions off and on separate SC saves (SC keeps progress in separate `.co2` files).

## Requirements

- Both players have **the same mod release** (same version, shown in the window), **the same preset** and **the same options** in the mod window. The simplest way: both on Normal without changes. A different set of bosses means different enemies on each screen.
- Both players have **the same SC version** and the same scaling settings in `ds1sc_settings.ini`.
- For the first try: no mods from the pages "Graphics mods" and "Other mods".

## Installation

1. Set up the mod as usual: choose a preset and click "Save".
2. Download Seamless Co-op for Dark Souls Remastered (<https://www.nexusmods.com/darksoulsremastered/mods/899>) and extract it to a **separate** folder (not into the mod folder and not into the game folder). The SC installer and its launcher are not needed.
3. In `SeamlessCoop\ds1sc_settings.ini` both players enter **the same session password**. For the first private try also set `allow_invaders = 0` and `serverless_features = 0`.
4. In the mod window: **Settings → Start co-op**. The first time, point to the extracted SC folder (the one with the `SeamlessCoop` subfolder).
5. In the game: first each player checks that the character has the SC items. The host creates a session with the **Blessed Eye Orb**, the guest joins with the **Crystal Eye Orb**.

## Good to know

- **PLAY** starts the normal game without co-op, as always.
- After changing the preset or an option, "Save" is enough.
- If `ds1sc.dll` is added on the page "Other mods", remove it there.
- **Linux:** the start, the menu and a solo world work; a two-player session has not been checked.
- **Co-op with the log** (for bug reports): `setup\Launch_SeamlessCoop_with_logs.bat`, on Linux `--coop --logs` before `%command%` in Steam. Do not use the test panel while another player is in the session.
- **Another SC folder** on Windows: delete the file `custom\seamless_coop_path.txt` and start co-op again.

## Known limitations and what to report

- This is a first version: a full two-player playthrough has not been tested yet. Of special interest: fights with the reworked bosses on the guest's side (health bar, Gwyn's second phase, Gwynfrey and the light wall, the defeat being saved), dodges and jumps as seen by the other player, and the test panel used during a session (better not to).
- SC has its own enemy HP and damage scaling. How it combines with the mod's bosses is not known yet.
- Report bugs as usual (section "Reporting bugs"), noting that it was a co-op session, who was the host, and the SC version.
