# ER-Inspired DSR Remake v{VERSION} — Dark Souls Remastered

Elden Ring-style movement, dodging, jumping and drinking Estus in Dark Souls Remastered. Since 0.4.0 also the first reworked boss: Knight Artorias, with a second phase and attacks from Nightreign. Since 0.5.4 Capra Demon and Gaping Dragon are in testing too, since 0.5.5 Gwyn with a second phase (Soul of Cinder from Dark Souls III).

## Requirements

> **Mod Engine 2 with Dark Souls Remastered support is REQUIRED to run the mod.**
> Without it the mod will not start. Mod Engine 2 is not included in the package.

- **Mod Engine 2 with Dark Souls Remastered support** — a release that contains the file `launchmod_darksoulsremastered.bat` in its folder (the launcher accepts `-t dsr`). Working DSR build: <https://www.nexusmods.com/darksoulsremastered/mods/790>. The official GitHub release (`ModEngine-2.1.0.0`) does not support DSR. Older releases made only for Dark Souls 3 / Elden Ring will not work either. Unpack it anywhere (it does not have to be in the game folder).
- **Dark Souls Remastered** (Steam), exe with SHA-256 `A45AAA36…` (the version current at the time of the mod release). The setup tool checks the same and warns if you have a different one.
- Windows 10 / 11. Linux (Steam + Proton): experimental, see "Linux".

## Running (no installation)

The mod does not install anything: it does not change game files or Mod Engine 2. Just unpack the folder and point the tool once to where Mod Engine 2 is.

1. Unpack the **whole** archive into a normal folder, e.g. `Documents\ER-Inspired_DSR_Remake_v{VERSION}`. **Do not unpack into the game folder.**
2. Run **`Setup.bat`** (double-click). The mod window opens, in English or Polish (switch in the top right corner).
3. The window searches your drives for Mod Engine 2. A green dot at the bottom = ready. If it does not find it, or finds the wrong one, click **Choose the folder** and select the one that holds `modengine2_launcher.exe`.
4. Choose how you want to play (section "Presets and options" below) and click **PLAY**.
5. Next time use the desktop shortcut. It opens the mod window; in **Settings** you can make it start the game straight away. The file **`Launch_ER-Inspired_DSR_Remake.bat`** does the same.

**What `Setup.bat` does:** it saves the path to Mod Engine 2 and your choices (in `bin\er_engine.ini`) and creates `ER-Inspired_DSR_Remake.toml`, `ER-Inspired_DSR_Remake_logs.toml` and `Launch_ER-Inspired_DSR_Remake.bat` in the mod folder, for some choices a folder `custom` with one parameter file, and an optional desktop shortcut. Nothing else: it does not copy anything into the game or Mod Engine 2 and does not register anything in the system. You can change your choices at any time; they work from the next start of the game.

If you move the Mod Engine 2 folder elsewhere, run `Setup.bat` again. You can move the mod folder freely; the desktop shortcut then has to be created again (run `Setup.bat` again).

**Uninstalling the mod:** delete the mod folder and the shortcut. Game files are not modified — the game started from Steam always runs without the mod.

### Presets and options

| Preset | Elden Ring movement | Dark Souls bosses | New enemies | Stamina and falls |
|---|---|---|---|---|
| **Normal** | yes | reworked | yes | gentler |
| **Easy** | yes | as in the game | no | gentler |
| **Original bosses** | yes | as in the game | yes | gentler |
| **Movement only** | yes | as in the game | no | as in the game |

- **Every option separately** (the folded list below the presets): each movement feature, each reworked boss and each new enemy can be switched on or off by itself. The window then says "Your own choice", and **Back to ...** restores the preset.
- The walk, run and roll animations are in one shared file of the character, so they are always on.
- Switching a boss off does not change your save: a beaten one stays beaten, and items you got stay with you.
- **Graphics mods**: recommended mods of other authors; the window leads to their pages and adds the downloaded file by itself.
- **Other mods**: the folder of a graphics mod or its DLL. The window checks whether both mods change the same files with the current choice.
- **Settings**: Mod Engine 2, shortcut, update check, Seamless Co-op, the game with a log.

## Updates *(since 0.3.0)*

Before each game start, the launcher checks GitHub for a newer version of the mod (this takes a few seconds at most; without internet the game starts normally). If there is one, it asks whether to download and install it:
- **Yes** — downloads the package, replaces the files in the mod folder and starts the game on the new version. Your settings in `bin\er_engine.ini` are kept, and so are the launcher and the Mod Engine 2 path. The previous version goes to `_backup\v<version>` (to revert, copy its contents back into the mod folder).
- **No** — the game starts on the current version; the question will return at the next start.

An update changes only the files in the mod folder — it does not touch the game or Mod Engine 2. To disable the check: `CheckForUpdates=0` in `bin\er_engine.ini`. Manual check: `powershell -ExecutionPolicy Bypass -File setup\Update.ps1 -Manual`.

**Moving from 0.1.0 / 0.2.0:** these versions have no updater. Unpack the new version into a new folder and run `Setup.bat` again (the new launcher includes the update check). Move your settings from `bin\er_engine.ini` by hand if you changed them.

**Windowless setup** (advanced): `Setup.bat -Silent -ModEngine2Path "D:\path\to\ModEngine2" [-Preset Easy] [-Shortcut]`. Manually, without `Setup.bat`: `modengine2_launcher.exe -t dsr -c "<mod folder>\ER-Inspired_DSR_Remake.toml"`.

## IMPORTANT

- **Play offline only.** The mod changes how the game works in memory — online play risks a ban. The mod has no network block of its own; before launching, switch Steam to offline mode or set the game to start offline.
- On a different version of `DarkSoulsRemastered.exe` the hooks will not install and the DLL mechanics will not work (log: `bin\er_engine.log`).

## New in 0.7.2

Test version (pre-release).

**Fair hits of the bosses**
- **Taurus Demon:** the axe blow has a short shock wave, at the same moment as the dust, with a smaller reach. The axe lying on the ground does not hurt.
- **Asylum Demon:** after a jump the wave hurts at the moment of the landing, not after it. One well-timed roll is enough.
- **Gaping Dragon:** the feet he stands on do not hurt. Turning, stepping and charging hurt as before.
- **Ornstein and Smough:** the big Ornstein no longer hurts with a spear that has already stopped. A bug of the original game is fixed: when one of them died during an attack of the other, an unseen hit stayed in the room after the cutscene.

**Controls**
- **The jump on the keyboard is on the "Jump" key of the game's settings (Space by default), no longer fixed on `J`.** If the game also has the roll on Space (its default), the jump stays on `J` until you give the roll another key. One click in the mod's window does that, on the page "Play". Pad as before: L3.

**Graphics**
- **Page "Graphics mods" in the mod window:** three recommended mods of other authors with links. You download a mod from Nexus Mods; the window finds the file in Downloads, unpacks it and adds it. The mods themselves are not part of this package.
- **Softer light in Izalith** (Demon Ruins and Lost Izalith), an option of its own: rocks are no longer black and the lava no longer floods the picture.

### Possible bugs in 0.7.2
- **Graphics mods:** not tested in the game together with this mod yet. If the game stops starting, turn off the one you added last.
- **Taurus Demon:** the reach of the wave is a first guess.

## New in 0.7.1

Test version (pre-release).

- **Axe of Gwynfrey** (formerly Axe of Godfrey) now looks like the axe Gwynfrey fights with: both blades, scaled down to the size of a player's weapon. New name, description and icon. Its strength is the same. An axe from version 0.7.0 changes in your save by itself.
- **Taurus Demon** hurts only with what you see. His feet no longer hit while he turns on the spot or steps sideways. The invisible second hit after a blow, when the axe was already lying still, is gone. This also applies to the Taurus Demons in the Demon Ruins.
- **Pinwheel** is harder: shorter pauses, faster attacks, more attacks up close and more health (about 2200 instead of 1326). His copies also wait less.
- Taurus Demon and Pinwheel have options of their own in the mod's window. The faster moves of Pinwheel belong to the option "Faster bosses".

### Possible bugs in 0.7.1
- **Pinwheel:** the values are a trial. He may be too hard for the start of the Catacombs, or still too easy.
- **Taurus Demon:** the hitboxes were checked in the data and in a short trial, not in a whole fight.

## New in 0.7.0

Test version (pre-release).

**A new window of the mod** (`Setup.bat`, in English and Polish)
- **Presets on the first screen:** Normal, Easy, Original bosses and Movement only. Choose one and click **PLAY**.
- **Every option separately:** each movement feature, each reworked boss, each new enemy and the additional bonfire before Bed of Chaos. See "Presets and options" above.
- The same on Linux: `Setup.sh --preset`, `--on`, `--off`, `--options`.
- **Your settings stay after the update.** The variant Easy becomes the preset Easy, and a bonfire that was switched off stays off.
- The files of the bosses are now in separate folders in `files\bosses`, one per option.

**A new weapon**
- **Axe of Godfrey** ("Axe of Gwynfrey" since 0.7.1) — a great axe from Elden Ring, the reward for Gwynfrey in Anor Londo, one per character. If Gwynfrey is already dead in your save, the axe comes when you enter Anor Londo. Needs 42 strength (28 with two hands) and 14 dexterity, weighs 20, upgraded with Twinkling Titanite up to +5. It has the moves of the normal great axes, also from a run, a roll and a jump. Resins and weapon spells cannot be used on it.

**Fixed**
- The desktop shortcut was not created when the path of the mod had letters outside the Windows code page.

### Possible bugs in 0.7.0
- **Axe of Gwynfrey:** its strength comes from a comparison with the axes of the game and was checked on enemies standing still, not in a normal fight. The strong jump attack may fall short from about 5 m. The axe stays in the save: without the mod or with an older version its place is empty and the character fights with fists; back in this version the axe is there again.
- **Your own choice:** it is checked that the game gets the right files, but not every fight with every mix. If something is wrong, tell us which options were on (they are in `bin\er_engine.ini`, sections `[Launcher]` and `[Content]`).
- **Linux:** checked only on a mock Steam installation, without starting the game.

## New in 0.6.0

Test version (pre-release). Many boss changes; checked in short, largely automated trials in the game, not yet in a normal playthrough. What to check and possible bugs: "Possible bugs in 0.6.0" below.

**A new boss**
- **Demon Prince from Dark Souls III** (Demon Ruins, the field after Ceaseless Discharge; instead of the group of Taurus Demons) — two demons first, Demon in Pain and Demon from Below, then the Demon Prince. The second phase depends on which demon dies last: a laser or a rain of meteors. 40,000 souls. The lava has to be dry already.

**Reworked bosses**
- **Capra Demon:** the complete Omen Killer move set from Elden Ring (stance, walk, run, leaps and pairs of strikes) and a **larger arena** with an empty middle, so that the camera has room. The stairs with the landing stay.
- **Gaping Dragon:** wings and arms no longer snap between attacks; dust, shake and damage of the jump come at the moment of landing.
- **Ornstein and Smough, Quelaag and others:** faster attacks; in their second phase Ornstein and Smough chain strikes more often. The old way: `BossTempo=0` in section `[Bosses]`.
- **Explosions as a wave:** with Quelaag, Stray Demon, the Four Kings, Smough, the large Ornstein, Gravelord Nito and Seath an explosion is now a wave that starts at the boss. A roll **towards the boss** when the wave arrives avoids it; a roll away or at the wrong moment does not.
- **Ceaseless Discharge:** the arm resting after a blow no longer hurts. **Moonlight Butterfly** and **Centipede Demon** have a shorter explosion.

**Enemies from Elden Ring**
- **Kaiden** moved from the Kiln of the First Flame to **Undead Burg** (the lower part, the yard with the dogs). His strength fits the area: as dangerous as a Black Knight. He does not respawn and leaves the **Murakumo**.
- **Devonia:** during the fight a fog closes the gap in the wall above the bonfire, to keep her from falling down there.
- Leather, metal and hair of Kaiden, Gwynfrey, Devonia, Ordovis and the Dragonslayer Armour have the right gloss.

**Movement and weapons**
- **Whips** uncoil in a jump attack, and the strong strike hits the ground.
- **Jumping sideways while locked on:** the character faces the target and no longer turns its back to it.

**On and off**
- **An additional bonfire before Bed of Chaos** (Lost Izalith, the small tower before the bridge to the boss) — `Setup.bat`, "Every option separately". On by default, also in Easy.
- **The mod in a folder with special letters:** when the path of the mod had letters outside the Windows code page (e.g. `C:\Users\Łukasz` on an English Windows), the game started without the mod and without a message. Now the mod works. Run `Setup.bat` once after the update.

### Possible bugs in 0.6.0
- **Demon Prince:** the strength of his attacks is only a rough choice. Two meteors right after each other may hit in spite of one roll. The series of comets in the second phase was checked in only a few fights.
- **Kaiden in Undead Burg:** a new place and a new strength, checked only briefly. If you defeated him in the Kiln, he stands in Undead Burg again.
- **Capra Demon:** the look of the new arena and how the dogs behave on the stairs.
- **Waves:** does the picture match the damage, above all right next to the boss? Seath's crystals stand for a few more seconds after the wave and hurt, as in the game.
- **Tempo of the bosses:** may be too high for slow characters.
- **Co-op:** the news of this version have not been checked with two players.

## New in 0.5.12

Test version (pre-release).

- **Updating from an older version:** after the update to 0.5.11 the old landing settings stayed in `bin\er_engine.ini` (e.g. `LandBlend=300`), so the landing of a jump attack did not look as it should. This update corrects them by itself. Values you changed yourself are kept. Everything else is the same as in 0.5.11.

## New in 0.5.11

Test version (pre-release).

- **Landing after a running or sprinting jump:** the legs run on in the same stride and the feet no longer snap. A sprint jump up a flight of stairs no longer slows down.
- **Jump attacks:** the strike can hit until the end of the move, also at the moment of landing, and never hits anyone twice. The strong attack (R2) is one blow, always stronger than the light one. With a weapon that is too heavy for the character the jump attack works too, but deals only token damage.
- **A roll or attack pressed while landing** from a jump attack is no longer lost: it comes out as soon as the character can move.
- **Rolls while locked on** have separate forward, back, left and right animations, as in Elden Ring, and the character keeps facing the target. The old way: `DirectionalRolls=0` in section `[Roll]` of `bin\er_engine.ini`.
- **The hang while locked on** with the target behind (the character stood still despite a held direction) is fixed at its cause.
- **Shield block while running and sprinting:** the character no longer leans forward unnaturally.
- **Kaiden:** can be parried and riposted, or backstabbed. He hits harder (×1.5) and has more health, but lighter armour.
- **Ordovis:** can be parried and riposted.
- **Firesage:** single blows are 30% stronger.
- **Easy with the original camera:** the ring, the miracle and the strong jump attack now work with this setting too.
- **Test panel** (only with `Launch_with_logs.bat`, off by default): a bonfire menu with warping, souls, materials, all weapons and changing the weapon level. Author: [kiki-okami](https://github.com/kiki-okami). The keys are listed in "Reporting bugs".

**Known bug:** whips do not uncoil in a jump attack.

## New in 0.5.10

Test version (pre-release).

- **Linux:** the package can be unpacked with any program. Before, `unzip` and 7-Zip restored the folders wrongly and `Setup.sh` reported missing files. `Setup.sh` now prints only the line to paste in Steam; the rest is in `--help`.
- **Test panel** (only with `Launch_with_logs.bat`, off by default): shows on screen what is on, and `Home` opens a menu for changing the keys. The default keys are now plain digits without Ctrl+Alt, and the sounds are off. Idea and first version: [kiki-okami](https://github.com/kiki-okami).

## New in 0.5.9

Test version (pre-release).

- **Seamless Co-op** *(experimental)*: two-player play with this mod through a separately downloaded Seamless Co-op for Dark Souls Remastered. Launcher `Launch_SeamlessCoop.bat`, instructions in **`Seamless_Coop_en.md`** next to this README. Co-op needs Steam online: read the note at the top of those instructions.
- **Jump in every direction while locked on.** With a lock-on target the run jump goes where you point the stick: forward, back, left or right, and the character keeps facing the target, as in Elden Ring (separate jump and landing animations). Before, it always went toward the target. The sprint jump goes the way you are sprinting. To turn it off: `LockOnDirections=0` in section `[Jump]` of `bin\er_engine.ini`.
- **Dragonslayer Armour** *(in testing)*: a Dark Souls III boss on the Undead Parish bridge with its own cutscene: the Hellkite Drake flies in, burns the hollows on the bridge and is struck down by lightning. Boss bar, 8,000 souls and the **Drake Sword**, does not come back once defeated.
  - The scene plays only on a save where the drake has not flown over the bridge yet (or in NG+). On an older save the regular Hellkite stays, without the new boss.
  - After the scene the Hellkite is gone, so the Drake Sword from its tail comes as the reward for the boss.
- **Firesage, a fire mage** *(in testing)*: takes the place of the Demon Firesage in Demon Ruins. Fights with a staff and fire; a new cutscene opens the fight, and his wave of fire clears the trunks and branches from the arena. Boss bar name and rewards as in the original game.
- **Ordovis, Knight of the Crucible** *(in testing)*: an Elden Ring enemy in Darkroot Garden, behind the door with the Crest of Artorias. No boss bar, does not respawn. Reward: **Ring of the Crucible** (+60 poise, slower stamina recovery).
- **Crucible Tremor** *(in testing)*: a new miracle for defeating Devonia, a golden wave around the character (faith 32).
- **Devonia** swings the hammer on the run more often and uses the golden charged overhead strikes less. More effects on her and on Gwynfrey.
- **Gwynfrey, Devonia and Ordovis stay dead** after resting at a bonfire once defeated.
- **A ladder in Sen's Fortress:** a short way to the bonfire from the stair landing, bypassing Devonia.
- **Linux:** `setup/Setup.sh` fixed. The game with the mod starts under Proton with the normal Play button (before, the launcher looked for the game in the wrong folder), and the script follows the variants and the "restore from the original game" boxes. After updating run `Setup.sh` again. Seamless Co-op: `Setup.sh --coop <folder>` and `--coop` before `%command%`.
- **For testers:** a list of things to check in **`For_testers.md`** next to this README.
- **The update window** no longer lists the changes; it points to the README and GitHub.
- **Asylum Demon** *(in testing)*: a new AI with combos and attacks with Elden Ring animations (among them a jump that ends with a slam into the ground), less dust on hammer strikes.
- **Stray Demon**: a new AI that picks the attack by distance and direction, with two- and three-hit combos and new Avatar strikes from Nightreign. The wave attacks stay as in the game, but the boss uses them less often.
- **The mod's version number in the game's main menu**, next to the game version.
- **Polish boss-bar names** for Gwynfrey and Devonia when the game runs in Polish; all other languages keep the English names.

## New in 0.5.8

Test version (pre-release).

- **Two mod variants to choose in `Setup.bat`** (tab "Rozgrywka"):
  - **Normal** — Elden Ring movement and the reworked bosses (Artorias, Gwyn, Capra Demon, Gaping Dragon, since 0.5.8 also Centipede Demon and Stray Demon);
  - **Easy** — Elden Ring movement only, the bosses as in the original game.
- **Fall damage 75%** of the game's (was 60%; e.g. about 970 HP from 21 m at 1300 HP). A fall kills from 26 m. With a heavy load the damage alone can kill earlier. The box "Obrażenia od upadku" (below) gives the game's 100% and death from 20 m.
- **"Przywróć z oryginalnej gry"** (restore from the original game, tab "Rozgrywka") — each box brings a whole feature back to the game's: the camera (lock-on distance, FOV, height; camera push-out at large enemies), Estus drinking (standing, full body), jump and landing (jump only from a sprint, the game's clips, no jump attacks), attack speed, fall damage (100%, death from 20 m), lock-on rolls, lock-on, sprint stamina and item pick-up. Hover over a box for details. Fine settings stay in `bin\er_engine.ini` (the button opens the file).
- **Passing through walls at the start of a jump** is now a switch and is **off** by default. A jump started right at a wall went through it (also through closed doors and boss fog). Whoever wants it for skips switches it on in `Setup.bat`.
- **Tab "Inne mody"** (other mods) — add the folder of a graphics mod (or another Mod Engine 2 mod) or its DLL and the game loads it together with this mod. The tool shows whether both mods change the same files; then the game takes them from this mod. Graphics mods (textures, models) usually share no files with this mod.
- The mod files are now in the folders `files\movement` (movement), `files\bosses` (bosses), `files\params` and `files\player` (variants for the "restore" boxes).
- **Test panel** for the log mode (`Launch_with_logs.bat`): Ctrl+Alt+digit shortcuts, off by default. See "Reporting bugs".
- **Three enemies from Elden Ring** *(in testing)*: Kaiden (Kiln of the First Flame), Gwynfrey, Champion of Another Age (Anor Londo, the passage to the elevator) and Devonia, Knight of the Crucible (the roof of Sen's Fortress). They belong to the Normal variant together with the other reworked bosses. See "Bosses in testing".
- **Hangs in boss fights fixed.** After a roll while locked on, the character could stand still despite a held stick, most often in a boss fight. Cause: the roll left the character facing away from or sideways to the target, the game started a turn in place, and the end of that turn cleared movement. Now after the roll the character turns to face the target by itself. Turn rate: `LockOnRollFaceTarget` in `[Roll]` (degrees per second, `0` = off).
- **Jump closer to Elden Ring:** the character crouches before take-off, and the height and course of the flight (about 1.15 m, a short hang at the top, then the fall) follow the Elden Ring jump animation. Landing and hitting a low ceiling are detected from the character's actual motion.
- **Two rolls in a row:** a roll pressed during the first one now comes out at its end (before, it was sometimes lost).
- **Gwyn:** the switch to phase two also works when the map script triggers it (before, Gwyn could stay at 1 HP).
- Updating from 0.5.7: the `DamagePercent` setting goes away and fall damage changes to 75%. Your other settings stay, the variant is Normal.

## New in 0.5.7

Test version (pre-release).

- **No camera jumps near large enemies.** The game pushed the camera through a zone around large enemies (e.g. Taurus Demon), 3–4 m away from the player in one frame, right into the enemy's model. It no longer does. The camera can still briefly enter an enemy standing right next to it, but for a shorter time and without the jump. Setting: `PushOut` in `[Camera]` (`1` = the game's behaviour).
- **Less fall damage.** The player takes 60% of the game's fall damage (e.g. about 210 HP instead of 360 from 11 m at 1500 HP). A fall kills only from 26 m instead of 20 m, so there is no sudden jump from damage to death. Enemies unchanged. Setting: `DamagePercent` in `[Fall]` (`100` = the game's).

## New in 0.5.6

- **Lock-on without target jumps.** The target changes only when you move the right stick or the mouse. The game no longer switches to another enemy on its own; before, this happened mostly while sprinting near several enemies and took the camera with it. When the target leaves the range or dies, the lock is released, as in Elden Ring without auto-lock. The lock-on range is 20 m. The game uses 15 m, and while sprinting away the lock was already lost at 11–12 m. Settings: `LockOnTargetGuard` and `LockOnRange` in `[Roll]`.
- **Sprint while locked on** *(work in progress)*:
  - no slowdown during the turn;
  - with the stick to the side or diagonal, the character strafes until the sprint starts, as in Elden Ring;
  - locking on during a sprint keeps the sprint going;
  - no turn-around animation when locking on or off while moving; the character turns smoothly.
- **Separate roll key for keyboard / mouse and for the pad.** After switching between them, the roll and the locked-on sprint work from the first press.
- **Jump:**
  - a sprint jump also works on the keyboard, and the sprint goes on after the landing;
  - landing into a run or sprint without the body being pulled down, without an arm jump and without speed jerks;
  - no DS1 landing dust and sound when landing into a run;
  - the light landing, where the character stops, starts from 3.5 m of fall instead of 2 m.

## New in 0.5.5

Test version (pre-release).

- **Sprint in every direction while locked on** *(work in progress)*. With a lock-on target, holding the sprint key with the stick to the side, back or at a diagonal sprints that way, as in Elden Ring: the character turns toward the stick by the shortest angle and goes into the sprint, follows the stick during it, and on release turns back to face the target. The camera stays on the target. The sprint start is still a bit stiff (a short slowdown during the turn) — a fix is on the way. To turn it off: `LockOnSprintFree=0` in section `[Roll]` of `bin\er_engine.ini` (the locked-on sprint then goes forward only again).
- **Gwyn with two phases** *(in testing)*: see "Bosses in testing".
- **Log for bug reports (F8):** see "Reporting bugs".
- **Linux (experimental):** the `setup/Setup.sh` script, see "Linux".

## Reporting bugs *(since 0.5.5)*

When something goes wrong (e.g. the character freezes), start the game with **`Launch_with_logs.bat`** instead of the normal launcher. It is the same mod version, only with a log:
1. Play normally. When something goes wrong, press **F8** right away (it saves the latest events).
2. After quitting the game, send the file **`bin\er_engine.log`** from the mod folder (e.g. in a GitHub issue) and write what happened and roughly when. The previous run stays in `bin\er_engine.prev.log`.

The log holds only game events (animations, buttons, character positions), no personal data. `Launch_with_logs.bat` uses the Mod Engine 2 chosen in `Setup.bat`, so run `Setup.bat` once first.

### Test panel *(since 0.5.8, only with `Launch_with_logs.bat`)*

Shortcuts for quick checks in the game. Off by default: turn it on in `bin\er_engine.ini`, section `[Debug]`, `Panel=1`. **Warning:** no-death, one-hit kills, the arena reset, souls, materials, weapons, the weapon level and the bonfire warp change your save (e.g. a defeated boss comes back). Best use the panel on a separate character.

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

## Linux *(experimental, since 0.5.5)*

Checked on CachyOS with Proton Experimental and 11.0. Steam Deck and Flatpak Steam: not checked, reports are welcome.
1. Unpack the mod outside the game folder, e.g. to `~/Games/`.
2. Download a Mod Engine 2 build with Dark Souls Remastered support (see "Requirements") and unpack it anywhere.
3. In Steam force Proton for the game (Properties → Compatibility) and start it once so the prefix exists.
4. In a terminal, in the mod folder, run `bash setup/Setup.sh` (optionally `--me2 /path/to/ModEngine2`). It installs nothing and never touches the game or Steam; it only writes files inside the mod folder.
   Presets and options: `--preset Easy`, `--off gwyn,estus`, `--on kaiden`; `--options` lists all of them. The choice is saved.
5. Paste the printed line into the game's Launch Options in Steam: `"/path/to/mod/Launch_ER-Inspired_DSR_Remake.sh" %command%`. For bug reports use the log variant: `--logs` before `%command%`.
6. Play offline, starting the game with the normal Play button in Steam. To remove: clear the Launch Options.

**Updating** on Linux is manual: unpack the new package and run its `Setup.sh` again. If your launch line comes from 0.5.5–0.5.8, this is required: that script closes the game after about 1 s.

**Seamless Co-op:** `bash setup/Setup.sh --coop /path/to/SeamlessCoop`, then `--coop` before `%command%`. The start, the menu and a solo world work; a two-player session on Linux has not been checked.

## New in 0.5.4

Test version (pre-release): fixes checked in the game, but bugs may still appear.

- **Control on long jumps down.** In the air the character keeps turning toward the stick, slowly as in Elden Ring (60°/s), so on a long jump down the control no longer disappears after a moment. Turn speed: `AirTurnSpeed` in section `[Jump]` of `bin\er_engine.ini` (`0` = off).
- **Two new bosses in testing** (section "Bosses in testing"): Capra Demon with Omen Killer attacks from Elden Ring and Gaping Dragon with a new AI modelled on Nightreign. They passed a test without critical bugs, but may still need polishing. Reports are welcome.

## Bosses in testing *(since 0.5.4)*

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
- Turning them off: each boss and enemy separately in `Setup.bat` ("Every option separately"), all at once with the preset **Easy**.

## New in 0.5.3

Test version (pre-release): fixes checked in the game, but bugs may still appear. The package still contains only the Artorias boss from the reworked bosses.

- **Landing after a jump as in Elden Ring.** After a jump from a run the character lands into a run, after a sprint jump with B held into a sprint, without slowing down or building up speed again. A longer fall keeps a short landing (as in ER). To turn it off: `LandToRun=0` in `bin\er_engine.ini`.
- **No slide** after landing, also after jumping from lower onto higher ground (stairs, ledges).
- **No arm or weapon jump in the air:** the Elden Ring jump animation plays to its end and flows into the ER flight pose.
- **Known problems:** when landing after a jump attack the pose jumps (hips and legs drop, with the katana also the arms), except for the hammer R2; a fix is being prepared.

## New in 0.5.2

Test version (pre-release): fixes checked in the game, but bugs may still appear. The package still contains only the Artorias boss from the reworked bosses.

- **Picking up items while moving: fixed a bug from 0.5.1.** After picking up an item while moving, following items could stay on the ground, and the character sometimes stopped in place.
- **R2 from a sprint** (hammers and great hammers, one-handed and two-handed): a running attack as in Elden Ring, instead of stopping and a normal R2.
- **Weapons with unique attacks** (e.g. Great Club, Smough's Hammer, Grant, Large Club, Claymore, Moonlight Greatsword):
  - they have the jump attacks of their ER weapon group (hammers also R2 from a sprint); before, R2 from a jump did not work;
  - their unique attacks now run at the same tempo as other weapons (matched to ER); before, they used the DSR tempo.
- **Jump attacks and R2 from a sprint no longer bounce off the ground**, including when jumping uphill. The weapon may sink into the ground, as in Elden Ring.
- An item of which you already have the maximum amount (e.g. 99 moss) stays on the ground without a message. This is how the game itself works.
- **Known problems:** when landing after R1 the character is still pulled down; after a jump from a sprint the model slides slightly, and after a jump from a run the character slows down a little.

## New in 0.5.1

Test version (pre-release): fixes checked in the game, but bugs may still appear. The package still contains only the Artorias boss from the reworked bosses.

- **Estus hides the weapon** while drinking, as in Elden Ring, standing still and while moving. The hand holding the flask goes to the mouth, without the weapon flickering between sips.
- **Picking up items while moving** (as in ER): the character does not stop, the item goes to the inventory. To disable: `PickupWhileMoving=0` in `bin\er_engine.ini`.
- **Jump attacks:**
  - katana with its own ER jump attacks (previously stand-ins) and the correct hand position; katana R2 in the air works;
  - fists and hammer R2 with ER attacks;
  - landing without sliding and without the pose jump, no more legs snapping at the end of a landing (section `[Jump]` in `bin\er_engine.ini`).
- **Known problems:** when landing after R1 the character is still clearly pulled down (less so with R2); a hammer on R2 can bounce off the ground, especially after jumping onto higher ground.

## New in 0.5.0

- **Artorias — refined second-phase effects** (checked in the game):
  - A dense dark aura is visible on the sword throughout the second phase. In 0.4.0 the effect did not show on the sword at all. The aura on the body was removed so it does not blend with the sword.
  - Three jumps (flips ending with a downward strike and two large jumps) announce sparks from the sword tip in the air.
  - On impact the sword sinks into the ground, and a moment later a small dark explosion with sound erupts within 2 m around the blade. In 0.4.0 this explosion dealt no damage.
  - A well-timed dodge avoids both the strike and the explosion. If you roll too early, the explosion will hit you.
  - The jump after the flips has a sword-on-ground impact sound, and the first of the two large jumps is shorter (12 m instead of 15 m).
  - The transition to the second phase starts right after the current strike ends (previously sometimes delayed by up to 3 s).

## New in 0.4.0

- **Knight Artorias — reworked fight with a second phase** (section "Artorias"). Early version: the second-phase effects (smoke on the sword, sparks before a strike, explosion on landing of jumps) still need checking and polishing.
- **Free sprint:** an enemy already fighting the player (chasing or attacking them) within 40 m also disables free sprint — even without lock-on and without a hit.
- **Hang while locked on:** with the target behind, a character with a held direction kept starting the turn on the spot over and over and did not walk. This is a bug of the original game that rolls in any direction triggered more often; fixed at its cause (`LockTurnLoop`, section "Settings").

## Artorias *(since 0.4.0)*

- **Phase 1** — only Dark Souls attacks, no empowerment; shorter than the original fight.
- **Transition** — when the HP bar drops to zero, Artorias does not die: he kneels in an empowerment animation (it cannot be interrupted or damaged), restores full HP, and ends with an explosion and two rings of dark orbs.
- **Phase 2** — permanent empowerment (stronger hits) and new attacks ported from Elden Ring Nightreign: long combos, charges with slashes, two large jumps in a row, flips ending with a downward strike. Throughout the phase the sword has a dark aura; the jumps announce sparks from the sword tip, and after the sword is driven into the ground a small dark explosion erupts.
- Both phases together have about 1.2× the HP of the original Artorias. After killing him in phase 2, Artorias gives his boss soul; souls appear with a delay of a few seconds.
- Disabling the second phase: `ArtoriasPhase2=0` in `bin\er_engine.ini` (default `2`, see "Settings"). Nightreign attacks stay in the files, but without the transition Artorias dies at 0 HP.

## New in 0.3.0

- **Updates from the launcher** (section "Updates").
- **Sprinting outside combat does not use stamina** (as in ER). Rolls, jumps and attacks always cost stamina.
- **A hit interrupts drinking and item use** — the flask no longer stays in hand when knocked down.
- **Souls and humanity while moving** — while using them the character slows to a walk, as with Estus (previously it could run and had its direction locked).
- **Estus:** the speed limit no longer switches off during a long series of sips.
- **Lock-on rolls:** a roll queued during another animation (e.g. a hit reaction) keeps the chosen direction instead of going forward; the roll on key release also works with the stick at a diagonal (forward–side).
- **Halberds:** an attack from a run-up is no longer unnaturally fast.

## What it changes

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

## Controls

- **Jump on the pad:** **L3** (pressing the left stick), nothing to set.
- **Jump on the keyboard** *(since 0.7.2)*: the key of the row **"Jump"** in the game's Key settings, **Space** by default. But the game also has "Dash/Roll/Backstep" on Space by default. As long as both rows have the same key, the jump is on **`J`**, so that one press does not do two things. To jump with Space, give the roll another key: in the mod's window, on the page "Play", with the game closed (the window changes only these two keys in the game's settings file and leaves one copy next to it, `DarkSoulsKeys_before_launcher.ini`), or in the game itself: System → Key settings → Keyboard & Mouse.
- The jump from a sprint as in DSR works too.
- **Jump attack:** the normal attack button (R1 / R2) during a jump.

## Settings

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

## Known limitations

- Jump attacks, very long falls: the swing ends in the air and ordinary falling continues.
- Sprint in every direction while locked on (work in progress): the start is still a bit stiff, the character slows down for a moment during the turn.
- The hang after a roll while locked on (the character stands still despite a held direction) is fixed at its cause since 0.5.8. If the character still hangs, report it with the log (see "Reporting bugs").
- When stepping off a ledge (without a jump) the legs briefly snap to another pose. The cause is being investigated.
- Artorias: balance tested only on NG+; the explosion on jumps still looks modest (the mechanic matters more). The transition to the second phase waits until Artorias finishes a strike that cannot be interrupted.
- A slight slide when landing after a jump; with a weapon, hands jump to a different pose on the jump → fall transition.
- A roll ending against a wall while locked on can occasionally freeze the character in a pose until the next action.

## Credits

- **Player Animations Repository** (Nexus Mods, DSR #748) — Elden Ring animations ported to the DSR skeleton, used in the `files\movement\chr\*.anibnd.dcx` files. **Do not redistribute this package further without the repository authors' permission.**
- **DSROmniRoll** (Nexus Mods, DSR #1378) and **Simple Estus Walking** — ideas that our own implementations of rolling in all directions and drinking while moving are based on. Their files are not part of this package.
- **Elden Ring Nightreign** (FromSoftware) — second-phase Artorias attack animations ported to his DSR skeleton (`files\bosses\artorias`); Gaping Dragon attack animations and AI logic from Nightreign as the model for `files\bosses\gaping`.
- **Elden Ring** (FromSoftware) — Omen Killer attack animations ported to the Capra Demon skeleton (`files\bosses\capra`); models, animations, sounds and AI of Kaiden, Godfrey and Crucible Knight Devonia (Elden Ring) ported to DSR as Kaiden, Gwynfrey and Devonia (`files\bosses\kaiden`, `gwynfrey`, `devonia`).
- **Dark Souls III** (FromSoftware) — model, animations and sounds of the Dragonslayer Armour ported to DSR (`files\bosses\dragonslayer`).
- **Elden Ring** (FromSoftware) — model and animations of the Firesage ported to DSR (`files\bosses\firesage`).
- **Dark Souls III** (FromSoftware) — Soul of Cinder animations and phase transition ported to the Gwyn skeleton (`files\bosses\gwyn`); the SoC attack combos as the model for `files\bosses\_scripts\m18_00_gwyn`.
- **Mod Engine 2** (soulsmods; DSR-capable build from AltimorFP, distributed in the Nikolay97 package) — mod loading (not included).
- **MinHook** (Tsuda Kageyu) — hooking library compiled into `er_engine.dll`.

Tools: SoulsFormats, soulstruct, Ghidra, DS Anim Studio (TAE template).
