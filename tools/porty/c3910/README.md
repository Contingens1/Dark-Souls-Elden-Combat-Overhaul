# Firesage (c3910) port

- `apply_c3910.py`: the step `build_porty_all.py` runs (GameParam rows, effects, five scene files, map AI). Inputs are git-ignored game assets.
- `391000_battle.lua`: the boss AI source, checked by `apply_goal_constants.py` against the compiled one in the package.
- `sources\`: an archive of the scripts that made the inputs, state S27 + REMO v5 (2026-12-13). They are not run from here; their paths expect
  the working folders: `mage\` = `_strata\scripts\firesage_mage\` (`build_firesage_aura_vfx.py` in `_strata\scripts\`, `c3910_config.py` and
  `step4_*.py` in `gemini\c3910_port\scripts\`), `remo_v5\` = `codex\firesage-remo\v5\`, `cutscene_poc\` = `codex\firesage-cutscene-poc\`.

After a change of the boss package: rebuild the cutscene overlay (`remo_v5\build.py`, `verify.py`), make a new export (`export_claude.py`), then
refresh this folder. `apply_c3910.py` refuses a package the export was not built on.
