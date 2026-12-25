# Axe of Godfrey as a player weapon

Elden Ring's Axe of Godfrey (`EquipParamWeapon` 23050000, model `wp_a_0755`) as a new Dark Souls Remastered greataxe, given once for beating the ported Godfrey.

| File | What it does |
|---|---|
| `axe_spec.py` | every id and value, each with its source |
| `build_model.py --out DIR [--scale 1.0] [--blade broken\|whole]` | `parts/wp_a_0755.partsbnd.dcx`: ER mesh and textures in the container of the Black Knight Greataxe, hit points fitted to the head |
| `icon.py`, `icon_blender.py` | 160 x 180 inventory icon rendered from the model |
| `apply_axe.py STEP --in FILE --out FILE` | idempotent steps `gameparam`, `msg`, `atlas`, `menu`, `event`, `labevent`; stops on an id that is already used by something else |
| `build_pack.py` | test pack `dist/mods/topor_proba` from the current port files (read only) |
| `verify_pack.py` | what changed against the port files, texts, reward, second run of every step |

Needs `tools/er_extract.py` (branch `wip/bicze`) and `tools/grafika/dsr_textures.py` (branch `wip/grafika`) for the model and the icon only.
No game file is part of the repository: the scripts read your own installed copies.

Traps:
- The game's Award Item Lot also awards the lot ids that follow without a gap. Lot 4721 must stay empty; `apply_axe.py` refuses to run if it exists.
- The weapon stays in the save, so its rows, texts, icon and model belong in every preset of a release (like the ring and the miracle).
  Without them the save still loads: empty slot, fists.
- `apply_portevent.py` can give the reward itself (`reward_lot` 4720, `reward_flag` 11510881 in `porty_m15.py`); step `event` is for the test pack.
