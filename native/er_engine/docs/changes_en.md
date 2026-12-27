### 0.7.4

Test version (pre-release).

- **Centipede Demon:** the lava of his arena does not hurt during the fight. After the victory, from the next load on, it burns as in the game. His highest jump no longer flies through the ceiling.
- **Ordovis, Devonia and Gwynfrey:** one stomp takes health once. Until now the foot and two rows of spikes hit separately next to the foot, together more than a third of the health bar. The spikes move as before.

### 0.7.3

Test version (pre-release).

- **The window of the mod on Linux too.** The file `Setup_Linux`: the same presets, options, keys and graphics mods as on Windows. No terminal needed any more; you paste one line, shown by the window, into Steam once.
- **Fewer files.** The mod folder now has three: `Setup.bat`, `Setup_Linux` and a short `README.txt`. The game with the log and co-op start from the window (Settings).
- **Manual.** All descriptions are on one page, behind the button "Manual" in the window.
- **Co-op:** the window asks for the Seamless Co-op folder with a normal folder dialog, not in a console.
- **Mod Engine 2:** the window has a "Download" button that opens the right page.
- The update from 0.7.2 and older tidies the folder by itself. Your settings stay. If you have a shortcut of your own to `Launch_with_logs.bat` or `Launch_SeamlessCoop.bat`, make it again: these files are now in the folder `setup`.

**Possible bugs in 0.7.3**

- **Linux:** the window was checked on Ubuntu with a stand-in for Steam, without the game itself.

### 0.7.2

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

**Possible bugs in 0.7.2**

- **Graphics mods:** not tested in the game together with this mod yet. If the game stops starting, turn off the one you added last.
- **Taurus Demon:** the reach of the wave is a first guess.

### 0.7.1

Test version (pre-release).

- **Axe of Gwynfrey** (formerly Axe of Godfrey) now looks like the axe Gwynfrey fights with: both blades, scaled down to the size of a player's weapon. New name, description and icon. Its strength is the same. An axe from version 0.7.0 changes in your save by itself.
- **Taurus Demon** hurts only with what you see. His feet no longer hit while he turns on the spot or steps sideways. The invisible second hit after a blow, when the axe was already lying still, is gone. This also applies to the Taurus Demons in the Demon Ruins.
- **Pinwheel** is harder: shorter pauses, faster attacks, more attacks up close and more health (about 2200 instead of 1326). His copies also wait less.
- Taurus Demon and Pinwheel have options of their own in the mod's window. The faster moves of Pinwheel belong to the option "Faster bosses".

**Possible bugs in 0.7.1**

- **Pinwheel:** the values are a trial. He may be too hard for the start of the Catacombs, or still too easy.
- **Taurus Demon:** the hitboxes were checked in the data and in a short trial, not in a whole fight.

### 0.7.0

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

**Possible bugs in 0.7.0**

- **Axe of Gwynfrey:** its strength comes from a comparison with the axes of the game and was checked on enemies standing still, not in a normal fight. The strong jump attack may fall short from about 5 m. The axe stays in the save: without the mod or with an older version its place is empty and the character fights with fists; back in this version the axe is there again.
- **Your own choice:** it is checked that the game gets the right files, but not every fight with every mix. If something is wrong, tell us which options were on (they are in `bin\er_engine.ini`, sections `[Launcher]` and `[Content]`).
- **Linux:** checked only on a mock Steam installation, without starting the game.

### 0.6.0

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

**Possible bugs in 0.6.0**

- **Demon Prince:** the strength of his attacks is only a rough choice. Two meteors right after each other may hit in spite of one roll. The series of comets in the second phase was checked in only a few fights.
- **Kaiden in Undead Burg:** a new place and a new strength, checked only briefly. If you defeated him in the Kiln, he stands in Undead Burg again.
- **Capra Demon:** the look of the new arena and how the dogs behave on the stairs.
- **Waves:** does the picture match the damage, above all right next to the boss? Seath's crystals stand for a few more seconds after the wave and hurt, as in the game.
- **Tempo of the bosses:** may be too high for slow characters.
- **Co-op:** the news of this version have not been checked with two players.

### 0.5.12

Test version (pre-release).

- **Updating from an older version:** after the update to 0.5.11 the old landing settings stayed in `bin\er_engine.ini` (e.g. `LandBlend=300`), so the landing of a jump attack did not look as it should. This update corrects them by itself. Values you changed yourself are kept. Everything else is the same as in 0.5.11.

### 0.5.11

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

### 0.5.10

Test version (pre-release).

- **Linux:** the package can be unpacked with any program. Before, `unzip` and 7-Zip restored the folders wrongly and `Setup.sh` reported missing files. `Setup.sh` now prints only the line to paste in Steam; the rest is in `--help`.
- **Test panel** (only with `Launch_with_logs.bat`, off by default): shows on screen what is on, and `Home` opens a menu for changing the keys. The default keys are now plain digits without Ctrl+Alt, and the sounds are off. Idea and first version: [kiki-okami](https://github.com/kiki-okami).

### 0.5.9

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

### 0.5.8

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

### 0.5.7

Test version (pre-release).

- **No camera jumps near large enemies.** The game pushed the camera through a zone around large enemies (e.g. Taurus Demon), 3–4 m away from the player in one frame, right into the enemy's model. It no longer does. The camera can still briefly enter an enemy standing right next to it, but for a shorter time and without the jump. Setting: `PushOut` in `[Camera]` (`1` = the game's behaviour).
- **Less fall damage.** The player takes 60% of the game's fall damage (e.g. about 210 HP instead of 360 from 11 m at 1500 HP). A fall kills only from 26 m instead of 20 m, so there is no sudden jump from damage to death. Enemies unchanged. Setting: `DamagePercent` in `[Fall]` (`100` = the game's).

### 0.5.6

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

### 0.5.5

Test version (pre-release).

- **Sprint in every direction while locked on** *(work in progress)*. With a lock-on target, holding the sprint key with the stick to the side, back or at a diagonal sprints that way, as in Elden Ring: the character turns toward the stick by the shortest angle and goes into the sprint, follows the stick during it, and on release turns back to face the target. The camera stays on the target. The sprint start is still a bit stiff (a short slowdown during the turn) — a fix is on the way. To turn it off: `LockOnSprintFree=0` in section `[Roll]` of `bin\er_engine.ini` (the locked-on sprint then goes forward only again).
- **Gwyn with two phases** *(in testing)*: see "Bosses in testing".
- **Log for bug reports (F8):** see "Reporting bugs".
- **Linux (experimental):** the `setup/Setup.sh` script, see "Linux".

### 0.5.4

Test version (pre-release): fixes checked in the game, but bugs may still appear.

- **Control on long jumps down.** In the air the character keeps turning toward the stick, slowly as in Elden Ring (60°/s), so on a long jump down the control no longer disappears after a moment. Turn speed: `AirTurnSpeed` in section `[Jump]` of `bin\er_engine.ini` (`0` = off).
- **Two new bosses in testing** (section "Bosses in testing"): Capra Demon with Omen Killer attacks from Elden Ring and Gaping Dragon with a new AI modelled on Nightreign. They passed a test without critical bugs, but may still need polishing. Reports are welcome.

### 0.5.3

Test version (pre-release): fixes checked in the game, but bugs may still appear. The package still contains only the Artorias boss from the reworked bosses.

- **Landing after a jump as in Elden Ring.** After a jump from a run the character lands into a run, after a sprint jump with B held into a sprint, without slowing down or building up speed again. A longer fall keeps a short landing (as in ER). To turn it off: `LandToRun=0` in `bin\er_engine.ini`.
- **No slide** after landing, also after jumping from lower onto higher ground (stairs, ledges).
- **No arm or weapon jump in the air:** the Elden Ring jump animation plays to its end and flows into the ER flight pose.
- **Known problems:** when landing after a jump attack the pose jumps (hips and legs drop, with the katana also the arms), except for the hammer R2; a fix is being prepared.

### 0.5.2

Test version (pre-release): fixes checked in the game, but bugs may still appear. The package still contains only the Artorias boss from the reworked bosses.

- **Picking up items while moving: fixed a bug from 0.5.1.** After picking up an item while moving, following items could stay on the ground, and the character sometimes stopped in place.
- **R2 from a sprint** (hammers and great hammers, one-handed and two-handed): a running attack as in Elden Ring, instead of stopping and a normal R2.
- **Weapons with unique attacks** (e.g. Great Club, Smough's Hammer, Grant, Large Club, Claymore, Moonlight Greatsword):
  - they have the jump attacks of their ER weapon group (hammers also R2 from a sprint); before, R2 from a jump did not work;
  - their unique attacks now run at the same tempo as other weapons (matched to ER); before, they used the DSR tempo.
- **Jump attacks and R2 from a sprint no longer bounce off the ground**, including when jumping uphill. The weapon may sink into the ground, as in Elden Ring.
- An item of which you already have the maximum amount (e.g. 99 moss) stays on the ground without a message. This is how the game itself works.
- **Known problems:** when landing after R1 the character is still pulled down; after a jump from a sprint the model slides slightly, and after a jump from a run the character slows down a little.

### 0.5.1

Test version (pre-release): fixes checked in the game, but bugs may still appear. The package still contains only the Artorias boss from the reworked bosses.

- **Estus hides the weapon** while drinking, as in Elden Ring, standing still and while moving. The hand holding the flask goes to the mouth, without the weapon flickering between sips.
- **Picking up items while moving** (as in ER): the character does not stop, the item goes to the inventory. To disable: `PickupWhileMoving=0` in `bin\er_engine.ini`.
- **Jump attacks:**
  - katana with its own ER jump attacks (previously stand-ins) and the correct hand position; katana R2 in the air works;
  - fists and hammer R2 with ER attacks;
  - landing without sliding and without the pose jump, no more legs snapping at the end of a landing (section `[Jump]` in `bin\er_engine.ini`).
- **Known problems:** when landing after R1 the character is still clearly pulled down (less so with R2); a hammer on R2 can bounce off the ground, especially after jumping onto higher ground.

### 0.5.0

- **Artorias — refined second-phase effects** (checked in the game):
  - A dense dark aura is visible on the sword throughout the second phase. In 0.4.0 the effect did not show on the sword at all. The aura on the body was removed so it does not blend with the sword.
  - Three jumps (flips ending with a downward strike and two large jumps) announce sparks from the sword tip in the air.
  - On impact the sword sinks into the ground, and a moment later a small dark explosion with sound erupts within 2 m around the blade. In 0.4.0 this explosion dealt no damage.
  - A well-timed dodge avoids both the strike and the explosion. If you roll too early, the explosion will hit you.
  - The jump after the flips has a sword-on-ground impact sound, and the first of the two large jumps is shorter (12 m instead of 15 m).
  - The transition to the second phase starts right after the current strike ends (previously sometimes delayed by up to 3 s).

### 0.4.0

- **Knight Artorias — reworked fight with a second phase** (section "Artorias"). Early version: the second-phase effects (smoke on the sword, sparks before a strike, explosion on landing of jumps) still need checking and polishing.
- **Free sprint:** an enemy already fighting the player (chasing or attacking them) within 40 m also disables free sprint — even without lock-on and without a hit.
- **Hang while locked on:** with the target behind, a character with a held direction kept starting the turn on the spot over and over and did not walk. This is a bug of the original game that rolls in any direction triggered more often; fixed at its cause (`LockTurnLoop`, section "Settings").

### 0.3.0

- **Updates from the launcher** (section "Updates").
- **Sprinting outside combat does not use stamina** (as in ER). Rolls, jumps and attacks always cost stamina.
- **A hit interrupts drinking and item use** — the flask no longer stays in hand when knocked down.
- **Souls and humanity while moving** — while using them the character slows to a walk, as with Estus (previously it could run and had its direction locked).
- **Estus:** the speed limit no longer switches off during a long series of sips.
- **Lock-on rolls:** a roll queued during another animation (e.g. a hit reaction) keeps the chosen direction instead of going forward; the roll on key release also works with the stick at a diagonal (forward–side).
- **Halberds:** an attack from a run-up is no longer unnaturally fast.
