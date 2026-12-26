## Start {#start}

1. Download [Mod Engine 2 for Dark Souls Remastered](https://www.nexusmods.com/darksoulsremastered/mods/790) and extract it anywhere. The version on GitHub (`ModEngine-2.1.0.0`) does not support this game.
2. Extract the whole archive of the mod to a normal folder, not to the game folder.
3. Run `Setup.bat` (Windows) or `Setup_Linux` (Linux). The window finds Mod Engine 2 by itself.
4. Choose how you want to play and click **PLAY**.

> **Play offline only.** The mod changes the game in memory, and playing online can get you banned. The mod does not block the network: put Steam in offline mode or set the game to start offline.

The mod installs nothing and does not change the files of the game or of Mod Engine 2. It writes only in its own folder and, outside of it, at most a shortcut and the keys for roll and jump (if you change them in the window). The game started normally from Steam runs without the mod.

The mod is made for the current Steam version of the game. With another version the window warns you, and the Elden Ring movement will not work.

## Controls {#sterowanie}

| | Pad | Keyboard |
|---|---|---|
| **Jump** | L3 (press the left stick) | the "Jump" key of the game's settings, usually Space |
| **Jump attack** | R1 or R2 during a jump | the normal attack during a jump |
| **Sprint and roll** | unchanged | unchanged |

The game also has the roll on Space by default. As long as both share one key, the jump is on **J**, so that one press does not do two things. Give the roll another key in the window of the mod, page "Play" (with the game closed), or in the game: System → Key settings → Keyboard & Mouse. Before the first change the window leaves a copy of the game's settings: `DarkSoulsKeys_before_launcher.ini`.

## Presets and options {#opcje}

| Preset | Elden Ring movement | Dark Souls bosses | New enemies | Stamina and falls |
|---|---|---|---|---|
| **Normal** | yes | reworked | yes | milder |
| **Easy** | yes | as in the game | no | milder |
| **Original bosses** | yes | as in the game | yes | milder |
| **Movement only** | yes | as in the game | no | as in the game |

Every option can be switched on and off separately: page "Play", "Every option separately". Changes work from the next start of the game. Switching a boss off does not change your save: a defeated one stays defeated, and items you have stay.

{OPTIONS}

## Other mods {#mody}

- **Graphics mods:** the window recommends a few mods by other authors and opens their pages. After the download it finds the file in Downloads, extracts it and adds it. They are not part of this package and have not been checked in the game together with it yet. If the game stops starting, switch off the last one you added.
- **A mod of your own:** page "Other mods", a folder with game files or a DLL. The window says which files both mods change. The file of this mod is used then.

## Updating and removing {#aktualizacja}

- **Windows:** before every start of the game the mod checks GitHub for a newer version and asks whether to install it. Your settings stay, and the previous version goes to `_backup`. The check can be switched off in Settings.
- **Linux:** the window tells you about a new version. Extract it to a new folder, run `Setup_Linux` and paste the new line into Steam.
- **After moving the mod folder** open the window again and click "Save".
- **Removing:** delete the mod folder and the shortcut. On Linux also clear the game's Launch Options in Steam. The **Axe of Gwynfrey** stays in the save: in the game without the mod its slot is empty and the character fights with fists.

## Linux {#linux}

1. Extract the mod outside the game folder, for example to `~/Games/`. The path must not contain letters with accents.
2. Start the game once from Steam through Proton, so that its files exist.
3. Run `Setup_Linux`. If a double-click does nothing, mark the file as executable in its properties or type `./Setup_Linux` in a terminal.
4. The window shows one line. Paste it in Steam: Dark Souls Remastered → Properties → General → Launch Options.
5. From now on both **PLAY** in the window and the normal Play button in Steam start the game with the mod.

`python3` is needed (almost every distribution has it). The mod has been run on CachyOS with Proton Experimental and 11.0. Steam Deck and Steam from Flatpak: not checked.

**Without the window:** `bash setup/Setup.sh` does the same in a terminal. Useful options: `--me2 FOLDER`, `--preset Easy`, `--off gwyn,estus`, `--on kaiden`, `--options` (list), `--coop FOLDER`.

{COOP}

## Reporting bugs {#bledy}

If something goes wrong (for example the character hangs), start the game from the window: **Settings → Start with the log**. It is the same mod, it only writes down what happens.
1. Play normally. When something goes wrong, press **F8** right away (it saves the latest events).
2. After quitting the game, send the file **`bin\er_engine.log`** from the mod folder (e.g. in a GitHub issue) and write what happened and roughly when. The previous run stays in `bin\er_engine.prev.log`.

The log holds only game events (animations, buttons, character positions), no personal data.

### Test panel

Shortcuts for quick checks in the game. They work only in a game started with the log and after the panel is switched on in Settings of the window. **Warning:** no-death, one-hit kills, the arena reset, souls, materials, weapons, the weapon level and the bonfire warp change your save (e.g. a defeated boss comes back). Best use the panel on a separate character.

It works with the game window active and shows the result in the top right corner of the screen (the text is in Polish for now). **`Home`** opens a menu where you can change every key (saved in `bin\er_panel.ini`; with a file from an older version, unchanged Ctrl+Alt shortcuts move to the new ones). Sounds are off by default (`Sounds=1` in the same file turns them on).

| Shortcut | What it does |
|---|---|
| 1 | fly through walls (noclip); `PageUp` up, `PageDown` down, `End` faster, `Delete` slower |
| 3 / 4 | the character does not die / every hit kills |
| 5 / 6 | enemies stand still / enemies do not attack |
| 7 / 8 | save the position / return to the saved position (same map) |
| 9 | arena reset: a defeated boss comes back, warp to the last bonfire |
| 0 | write the panel state to the log |
| M | bonfire menu: Up / Down choose, Left / Right jump by 10, `Enter` warps, `M` or `Esc` closes |
| F3 | +1,000,000 souls |
| F4 | +15 of every upgrade material |
| F2 | every weapon, shield and catalyst (one of each) |
| Num9 / Num5 | right hand weapon +1 / −1 (within its upgrade path; not the Pyromancy Flame) |
| Home | key menu |

**Bonfire menu:** the chosen bonfire becomes your last one, so death and the arena reset bring you back there too. You can also choose a bonfire that normally appears only after a boss is defeated (e.g. Nito's). If that boss is still alive, it appears when you step into the spot that starts the fight.

## Known limitations {#ograniczenia}

- Jump attacks, very long falls: the swing ends in the air and ordinary falling continues.
- Sprint in every direction while locked on (work in progress): the start is still a bit stiff, the character slows down for a moment during the turn.
- The hang after a roll while locked on (the character stands still despite a held direction) is fixed at its cause since 0.5.8. If the character still hangs, report it with the log (see "Reporting bugs").
- When stepping off a ledge (without a jump) the legs briefly snap to another pose. The cause is being investigated.
- Artorias: balance tested only on NG+; the explosion on jumps still looks modest (the mechanic matters more). The transition to the second phase waits until Artorias finishes a strike that cannot be interrupted.
- A slight slide when landing after a jump; with a weapon, hands jump to a different pose on the jump → fall transition.
- A roll ending against a wall while locked on can occasionally freeze the character in a pose until the next action.

## Movement and combat: details {#ruch}

| Mechanic | Description |
|---|---|
| **Jump from ER** | Takeoff animations from Elden Ring (standing, walking, sprinting) with a crouch and a height of about 1.15 m. Air control: turning and drifting with the stick/WASD. A separate jump button from standing and walking. Jumping down from a ledge keeps momentum. No roll after landing. |
| **Jump attacks from ER** *(early version)* | An attack during a jump (R1 and R2, one-handed and two-handed) uses Elden Ring's jump attack animations: a swing in the air, the strike finished on the ground, recovery at ER timings. A press right after the jump is queued. 14 melee weapon groups. |
| **Roll in all directions** | When locked on, a roll in any direction relative to the camera instead of 4 directions (own implementation in `er_engine.dll`). Dodge buffer: a dodge pressed just before a direction is not lost. |
| **Sprint while locked on** *(since 0.2.0)* | When locked on, the roll fires on key release (as in ER and as in DSR without lock-on), so holding the key no longer makes a side or back roll. Since 0.5.5 *(work in progress)* sprint in every direction: the character turns toward the stick and turns back to the target on release. |
| **Rolls and backsteps from ER** | Roll animations (4 load tiers × 4 directions) and backsteps from Elden Ring, with ER timings: faster exit from a roll, 13 frames of invincibility. Since 0.2.0 every action after a roll has its own ER timing (attack earliest, then item and another dodge, movement, guard) — a heavy roll can no longer be spammed. |
| **Walk, run and sprint from ER** | Movement animations from Elden Ring in all 9 weapon stance sets (unarmed, one-handed, two-handed, bow, crossbow, two-handed shield) and 3 load tiers. |
| **ER attack pace** | Attacks stay from DSR but are played faster in the parts where ER is faster: the commitment to a hit (max ×1.35) and the ending up to the next action window (max ×2). It never slows down. Covers R1 one-handed and two-handed, the running attack and the roll attack for 14 melee weapon groups (not fists, shields, bows, crossbows or catalysts). R2: a faster ending after a hit. Heavy weapons (great hammers, great axes) get a gentler ending speed-up (max ×1.5). |
| **Estus while moving** | Drinking while walking, including turning (also from an empty flask); during drinking the character slows to a slow walk and does not sprint (as in ER). Since 0.2.0 the timings after a sip match ER: attack, dodge and guard 0.2 s after the flask starts going down, full movement after 0.3 s. |
| **Lock-on camera** | Distance, field of view and camera height while locked on to a target, as in Elden Ring. |

## Bosses and enemies: details {#bossowie}

- **Capra Demon** (Lower Undead Burg) — moves and combos of the Omen Killer from Elden Ring, a larger arena *(since 0.6.0)*.
- **Gaping Dragon** (Depths) — a new AI modelled on Nightreign: the attack is chosen by the player's distance and side, pauses between attacks, turning during an attack, acid spit below 70% HP. The wave after a jump hits at the moment of impact, the charge hurts once.
- **Gwyn, Lord of Cinder** *(since 0.5.5)* (Kiln of the First Flame) — two phases. Phase 1 is the Dark Souls Gwyn. At 0 HP he does not die: he steps back, drops to one knee, drives his sword into the ground (a fire burst and a wave around him, about 4 m — a roll at the right moment or stepping away avoids it) and gets his full HP bar back. In phase 2 he fights with the Soul of Cinder moves from Dark Souls III; fire along the whole blade and a red glow on his chest mark phase 2. Each bar has less HP than the original one; together the fight is a bit longer.
- **Centipede Demon** *(since 0.5.8)* (Demon Ruins) — attacks from Nightreign. Known bug: during the tentacle attacks it cannot be hit.
- **Asylum Demon** *(since 0.5.9)* (Undead Asylum, first fight) — a new AI with combos, four attacks with Elden Ring animations, less dust on hammer strikes.
- **Stray Demon** *(since 0.5.8, new AI since 0.5.9)* (Undead Asylum, return) — Avatar strikes from Nightreign. The AI picks the attack by distance and direction and has two- and three-hit combos; wave attacks less often than in the game.
- **Enemies from Elden Ring** *(since 0.5.8)* — models, animations and AI from Elden Ring:
  - **Kaiden** (Undead Burg, the lower part; up to 0.5.12 in the Kiln of the First Flame) — a regular enemy without a boss bar, does not respawn; 2,000 souls and the Murakumo;
  - **Gwynfrey, Champion of Another Age** (Anor Londo) — appears in the passage to the elevator, a wall of light closes the passage until the fight ends; 30,000 souls;
  - **Devonia, Knight of the Crucible** (the roof of Sen's Fortress) — the fight starts on the stairs before the roof; 15,000 souls and the miracle Crucible Tremor;
  - **Ordovis, Knight of the Crucible** *(since 0.5.9)* (Darkroot Garden, behind the door with the Crest of Artorias) — a regular enemy without a boss bar, does not respawn; 2,000 souls and the Ring of the Crucible.
- **An enemy from Dark Souls III** *(since 0.5.9)*: **Dragonslayer Armour** (the Hellkite bridge in Undead Parish) — the fight starts after a cutscene; 8,000 souls and the Drake Sword.
- **Firesage, a fire mage** *(since 0.5.9)* (Demon Ruins, instead of the Demon Firesage) — model and animations from Elden Ring, the fight starts after a cutscene; rewards as in the original game.
- **Demon Prince** *(since 0.6.0)* (Demon Ruins, after Ceaseless Discharge) — a boss from Dark Souls III: two demons, then the Demon Prince with a laser or meteors; 40,000 souls.

### Artorias

- **Phase 1** — only Dark Souls attacks, no empowerment; shorter than the original fight.
- **Transition** — when the HP bar drops to zero, Artorias does not die: he kneels in an empowerment animation (it cannot be interrupted or damaged), restores full HP, and ends with an explosion and two rings of dark orbs.
- **Phase 2** — permanent empowerment (stronger hits) and new attacks ported from Elden Ring Nightreign: long combos, charges with slashes, two large jumps in a row, flips ending with a downward strike. Throughout the phase the sword has a dark aura; the jumps announce sparks from the sword tip, and after the sword is driven into the ground a small dark explosion erupts.
- Both phases together have about 1.2× the HP of the original Artorias. After killing him in phase 2, Artorias gives his boss soul; souls appear with a delay of a few seconds.
- Disabling the second phase: `ArtoriasPhase2=0` in `bin\er_engine.ini` (default `2`, see "Settings"). Nightreign attacks stay in the files, but without the transition Artorias dies at 0 HP.

## Settings file {#ustawienia}

Everything important is in the window. These are extra values for the curious. Open the file in the window: Settings → Settings file.

`bin\er_engine.ini`:
- `OmniRoll=1` — roll in all directions when locked on (`0` = 4 directions as in DSR),
- `DirectionalRolls=1` — while locked on, separate roll animations forward, back, left and right, the character faces the target (`0` = one roll turned toward the stick),
- `RollBuffer=1` — dodge key buffer (`0` = off),
- `LockOnSprint=1` — roll on key release when locked on (`0` = as in DSR: side and back rolls fire immediately on press),
- `LockOnSprintFree=1` — sprint in every direction while locked on, work in progress (`0` = as in DSR: forward only). Tuning: `LockOnSprintTurnIn` / `LockOnSprintTurnOut` (turn speed in deg/s), `LockOnSprintTurnStart` (ms of the key hold before the turn starts),
- `AttackFaceTarget=1` — an attack right after a roll while locked on turns the character to the target, as in Elden Ring (`0` = as in DSR: the strike goes in the roll direction),
- `FreeOutOfCombat=1` (section `[Stamina]`) — outside combat sprinting does not use stamina; rolls, jumps and attacks always cost stamina (`0` = as in DSR). "Combat" = a locked-on target, HP loss in the last 8 s, or a weapon attack in the last 5 s.
- `HitCancelsItem=1` (section `[Items]`) — a hit reaction interrupts drinking Estus / using an item (`0` = off; the flask may then stay in hand when knocked down),
- `LockTurnLoop=1` (section `[Fixes]`) — fix of the hang while locked on (`0` = the original game's behaviour),
- `ArtoriasPhase2=2` (section `[Bosses]`) — Artorias's second phase: `2` = automatic (on in the variant Normal), `1` = on, `0` = off,
- `GwynPhase2=2` (section `[Bosses]`) — Gwyn's second phase (in testing), values as above,
- `CheckForUpdates=1` (section `[Update]`) — check for a new version at startup (`0` = off),
- `PushOut=0` (section `[Camera]`) — the game does not push the camera through the zone of large enemies (`1` = the game's behaviour),
- section `[Original]` (`Camera`, `Estus`, `Jump`, `AttackSpeed`, `FallDamage`, `LockOnRoll`, `LockOn`, `Stamina`, `Pickup`) — `1` = the whole feature as in the game; `Setup.bat` sets them (after a manual change run it again),
- `WallClip=0` (section `[Jump]`) — `1` = a jump started at a wall passes through it (skips),
- `BossTempo=2` (section `[Bosses]`) — faster attacks of Ornstein, Smough, Quelaag and other bosses of the game: `2` = automatic (on in the variant Normal), `1` = on, `0` = off,
- `Preset=Normal` (section `[Launcher]`) — the preset: `Normal`, `Easy`, `OriginalBosses` or `Movement`; `ExtraMods=` — other mods loaded with this one,
- section `[Content]` — bosses and enemies one by one, e.g. `gwyn=0`: `auto` = as in the preset, `1` = on, `0` = as in the game. `Setup.bat` sets both sections; after a manual change run it again.

{TESTERS}

## Change history {#zmiany}

{CHANGES}

## Credits {#podziekowania}

- **Player Animations Repository** (Nexus Mods, DSR #748) — Elden Ring animations ported to the DSR skeleton, used in the `files\movement\chr\*.anibnd.dcx` files. **Do not redistribute this package further without the repository authors' permission.**
- **DSROmniRoll** (Nexus Mods, DSR #1378) and **Simple Estus Walking** — ideas that our own implementations of rolling in all directions and drinking while moving are based on. Their files are not part of this package.
- **Elden Ring Nightreign** (FromSoftware) — second-phase Artorias attack animations ported to his DSR skeleton (`files\bosses\artorias`); Gaping Dragon attack animations and AI logic from Nightreign as the model for `files\bosses\gaping`.
- **Elden Ring** (FromSoftware) — Omen Killer attack animations ported to the Capra Demon skeleton (`files\bosses\capra`); models, animations, sounds and AI of Kaiden, Godfrey and Crucible Knight Devonia (Elden Ring) ported to DSR as Kaiden, Gwynfrey and Devonia (`files\bosses\kaiden`, `gwynfrey`, `devonia`).
- **Dark Souls III** (FromSoftware) — model, animations and sounds of the Dragonslayer Armour ported to DSR (`files\bosses\dragonslayer`).
- **Elden Ring** (FromSoftware) — model and animations of the Firesage ported to DSR (`files\bosses\firesage`).
- **Dark Souls III** (FromSoftware) — Soul of Cinder animations and phase transition ported to the Gwyn skeleton (`files\bosses\gwyn`); the SoC attack combos as the model for `files\bosses\_scripts\m18_00_gwyn`.
- **Mod Engine 2** (soulsmods; DSR-capable build from AltimorFP, distributed in the Nikolay97 package) — mod loading (not included).
- **MinHook** (Tsuda Kageyu) — hooking library compiled into `er_engine.dll`.
- **Avalonia** (AvaloniaUI, MIT licence), the fonts **Inter** and **Marcellus** (SIL Open Font License) — the Linux window.

Tools: SoulsFormats, soulstruct, Ghidra, DS Anim Studio (TAE template).
