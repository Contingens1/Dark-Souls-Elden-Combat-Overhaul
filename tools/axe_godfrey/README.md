# Axe of Gwynfrey as a player weapon

Elden Ring's Axe of Godfrey as a new Dark Souls Remastered greataxe, given once for beating the ported Godfrey (called Gwynfrey in the mod). Values come from `EquipParamWeapon` 23050000,
the model is the axe the boss himself carries (both blades), scaled to the size of the player weapon `wp_a_0755`. `build_model.py --blade broken` makes the player version of Elden Ring, with the back blade broken off.

| File | What it does |
|---|---|
| `axe_spec.py` | every id and value, each with its source |
| `build_model.py --out DIR [--scale 1.0] [--blade whole\|broken]` | `parts/wp_a_0755.partsbnd.dcx`: ER mesh and textures in the container of the Black Knight Greataxe, hit points fitted to the head |
| `icon.py`, `icon_blender.py` | 160 x 180 inventory icon rendered from the model |
| `apply_axe.py STEP --in FILE --out FILE` | idempotent steps `gameparam`, `msg`, `atlas`, `menu`, `event`, `labevent`; stops on an id that is already used by something else |
| `build_pack.py` | test pack `dist/mods/topor_proba` from the current port files (read only) |
| `verify_pack.py` | what changed against the port files, texts, reward, second run of every step; `--release` for the merged boss module |
| `verify_params.py GAMEPARAM...` | every GameParam variant of a release holds the same rows of the axe and nothing of the test pack |

`build_model.py` and `icon.py` need `tools/er_extract.py` and `tools/grafika/dsr_textures.py` (the second one only on branch `wip/grafika`). Everything else works from the
built pack: the model in `dist/mods/topor_proba/files/parts` and the picture `work/topor_godfreya/icon/icon.png`.
No game file is part of the repository: the scripts read your own installed copies.

Traps:
- The game's Award Item Lot also awards the lot ids that follow without a gap. Lot 4721 must stay empty; `apply_axe.py` refuses to run if it exists.
- The weapon stays in the save, so its rows, texts, icon and model belong in every preset of a release (like the ring and the miracle).
  Without them the save still loads: empty slot, fists.
- `apply_portevent.py` can give the reward itself (`reward_lot` 4720, `reward_flag` 11510881 in `porty_m15.py`). Step `event` uses that same code on the merged file,
  so the port list and the port packs stay as they are.

## Release

`tools/porty/merge_release.py` adds the axe after it has merged the packs: 17 merged files get its rows, texts, icon and reward, one new file is the model
(102 -> 103 files). `--out DIR` makes a try-out next to the release's own `files_release`. The boss module alone is not enough, because the axe stays in the save
whatever the player switches off. In `build_release.ps1` (branch `wip/0.7`):

1. `$portFileCount = 103`.
2. `msg\*`, `menu\menu_0.tpf.dcx` and `parts\wp_*` go to `files\movement`, which every preset loads (already there).
3. After the two `apply_cud.py` calls and **before** `gameparam_vanilla_cam.py` makes `cam_orig` from `cam_er`:

```powershell
# Axe of Gwynfrey (Gwynfrey's reward) also stays in the save: its icon sprite and rows in every preset, like the ring.
& python -B "$root\tools\axe_godfrey\apply_axe.py" menu --in $releaseMenu --out $releaseMenu
if ($LASTEXITCODE -ne 0) { throw 'apply_axe.py menu failed.' }
& python -B "$root\tools\axe_godfrey\apply_axe.py" gameparam --in "$prm\cam_er\param\GameParam\GameParam.parambnd.dcx" --out "$prm\cam_er\param\GameParam\GameParam.parambnd.dcx"
if ($LASTEXITCODE -ne 0) { throw 'apply_axe.py gameparam (cam_er) failed.' }
```

4. After `$variants` is set (all four GameParam files exist):

```powershell
& python -B "$root\tools\axe_godfrey\verify_params.py" @variants
if ($LASTEXITCODE -ne 0) { throw 'The GameParam variants do not hold the same Axe of Gwynfrey.' }
```

No change is needed in `modules.json` (the axe only adds rows, and `m15_01` with the reward belongs to option `gwynfrey` alone), `options.json` and `test_package.py`
(both name the axe already). With `gwynfrey` off nobody gives the axe; an axe already in the save works as before.
