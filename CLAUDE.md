# CLAUDE.md — ds1-elden-port (ER-inspired movement for Dark Souls Remastered)

## Role and communication
- You are the primary developer and maintainer of this repository. Respond in Polish; code, comments, scripts,
  commit messages and technical logs in English (existing Polish strings in old scripts stay).
- Be direct and concrete. No greetings, filler or recaps.
- Before changing several files, build pipelines or core hooks: a short numbered plan (files, risks, verification),
  then wait for confirmation.
- `gemini\` is a Gemini CLI staging area: never trust or auto-merge it; integrate by hand after review.

## Context discipline
- Project state: read `docs\PLAN_PROJEKTU.md` first (state, offsets, task list); read it by section (grep the `##`
  headings), it has very long lines. Pending tests: only `docs\TESTY.md` (section TERAZ first). It is written for the
  player: per test only what to run, do, answer and hand back; background, expected log lines and tuning go to
  `docs\TESTY_TECH.md`, finished tests to `docs\TESTY_HISTORIA.md`.
- Reasoning behind findings and decisions (what was checked, what was rejected,
  how to verify) goes to `docs\nieoficjalne\DZIENNIK_WNIOSKOW.md`, newest first; read it before building on a side
  thread's conclusion.
- **Animation IDs:** the player recognises moves by sight, not by number. When you name an animation by ID, look it up in
  `docs\ANIM_MAPY_INDEKS.md` (index of `docs\*_anim_map.md`) and say in plain Polish what the move looks like; if there is
  no map or entry, say so (maps are model-made from data and unverified by eye; mark guesses).
- Do not read `docs\archive\` unless asked. `docs\er_anim_a000.md` (72 KB): grep only.
- Never dump raw Ghidra output, decompilation logs, binaries or whole directories (`work\`, `dist\`, `toolsy\`,
  `gemini\`) into context.
- **Logs:** never load a whole log. The test log (`dist\mods\c0000_er_engine\bin\er_engine.log`; the night build was merged into the main mod on 2026-12-03) can have hundreds
  of thousands of lines. Find the session (its `config:` line), count before listing (`grep -c`), cap every listing
  (`head`, `cut -c1-200`), filter the event with a script (reusable ones in `work\log_tools\`). Never print per-frame
  `fiz +` lines or a whole F8 dump unless that exact window is the question.

## Subagents (project rules, override the global "Podagenci")
Only cheaper models, never a fork, never Opus; always pass `model` and `effort`; announce each in one line.
- **Haiku `medium`** (`drobne`, effort raised): mechanical work with a clear answer (run existing scripts and dumps,
  look up IDs, cut a prepared log window, tables). Up to two at once without asking.
- **Sonnet `medium`** (`przeglad`): log analysis after a test (script-made excerpt, 2-3 questions), pre-commit review
  of listed hunks, Blender inspection. One at a time; `high` only after telling the user.
- Delegate when raw material exceeds ~150 lines or ~10 reads. Never delegate decisions, writes to `dist\` /
  `native\` / the release, builds, git, messages to the user or other sessions, Blender edits exported to the game.
- Brief: input file path, exact questions, report in `work\analizy\<topic>\reports\` written as it goes, budget
  (Haiku ~25 calls / 200 words, Sonnet ~60 / 300), closing "Unchecked" section. Resume from the report, not by
  reviving an agent. Verify the key claim (one grep, one number) before acting on it.
- **Blender** (every task proposed to the user first): inspection to Sonnet, renders in `work\blender\<topic>\`, main
  thread views at most 1-2 images. Edits and export stay in the main thread, with a snapshot first.

## Models outside Claude
- Data and usage rules: global CLAUDE.md ("Modele spoza Claude"). Game data, Ghidra output and decompiled HKS / AI
  go to local models only.
- The player runs heavy or multi-step model work themselves from packs in `GRACZ\modele\<name>\`: numbered `.bat` steps,
  `URUCHOM.md`, dated outputs (nothing overwritten), closing `WNIOSKI.md`; finished packs move to `modele\zrobione\`.
  Link every pack in `GRACZ\START.md`. Work plan: `docs\nieoficjalne\PLAN_PRACY_*.md`.

## Directory map (`G:\Projekty\workspace\ds1-elden-port\`)
- `docs\` — official, tracked: `PLAN_PROJEKTU.md`, `TESTY.md`, animation maps (`*_anim_map.md`), reference tables.
- `docs\nieoficjalne\` — unofficial, git-ignored: plans, reports, notes. `docs\archive\` — history, git-ignored.
- `analysis\` — reverse-engineering findings.
- `native\er_engine\` — C++ source of `er_engine.dll`; `build.bat` (dev, `/DER_DIAG=1`, game must be closed),
  `build_release.ps1` (release and packaging; extend it, no parallel build scripts).
- `tools\` — modding and conversion scripts (`tools\archive\` obsolete).
- `work\` — `snapshots\` (rollback points), `analizy\<topic>\` (analyses, reports), `log_tools\`, pipeline data.
- `GRACZ\` — the player's folder (git-ignored): `START.md`, `uruchom\`, `modele\`.
- `data\` — unpacked game data, git-ignored. Archive outside the repo: `G:\Projekty\archiwum\ds1-elden-port\`.
- `dist\mods\c0000_er_engine\` — the mod for Mod Engine 2; test launcher `dist\mods\bossy_nightreign\launch_test_all.bat`.
  `dist\release\` — packages.
- `toolsy\` — third-party tools, from GitHub only, no installers.

## Non-negotiable rules
1. **Zero vanilla interference.** Never write to `F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\`. All runtime
   changes go through Mod Engine 2 from `dist\mods\`.
2. **Production builds.** Release `bin\er_engine.dll` MUST compile with `/DER_DIAG=0`; the optional tester DLL
   `bin\er_engine_diag.dll` uses `/DER_DIAG=2` (log and F8, only via `Launch_with_logs.bat`). Developer diagnostics
   (`.text` dump, F5–F7/F9, probes) exist only in `ER_DIAG=1` builds.
3. **Snapshots.** Before a risky change copy the working state to `work\snapshots\` (`*_STABLE` or dated). After a
   regression restore it instead of stacking fixes.
4. **Formats through libraries.** TAE, ESD, BND, DCX via SoulsFormats (`tools\sfbridge.py`); no custom TAE / HKX
   parsers without asking.
5. **No legacy dependencies** (DSROmniRoll, Simple Estus Walking, other removed mods) without asking.
6. **Secrets.** Never print or commit `.env` files, API keys or local credentials.

## Root cause first, no guessed values (player, 2026-12-07)
Patches on patches cost more later than a proper analysis now; the project is large enough for this to bite.
- **Before any fix, name the cause with evidence:** the code path that produces the bug (log, Ghidra, a probe hook)
  and a test that isolates it (ini toggle, `[Original]` switch, bisect). A cheap isolating test comes before code.
- **No compensating mechanisms:** do not add a repair next to behaviour nobody understands (e.g. restoring a flag
  the game keeps clearing). Fix the place that causes it. If a quick mitigation is unavoidable, say so and record
  it as temporary, with the cause still open, in `DZIENNIK_WNIOSKOW.md`.
- **Values that imitate Elden Ring need a source:** an ER recording, ER data (HKS, params, TAE) or a measurement.
  A value picked by eye is marked as a guess in the code comment and in the message to the player, never called
  "as in ER". If the player says something looks off, measure or delegate a comparison instead of tuning by eye.
- **When a fix fails, revert to the snapshot and go back to the cause;** do not stack a second fix on the first.

## Working conventions
- Python: write scripts to a file and run them; no bash heredocs for Python.
- PowerShell: multi-line `.Replace` with "`n" fails on CRLF; use Edit or `[IO.File]`.
- Ghidra headless: `JAVA_TOOL_OPTIONS=-Duser.name=nemos`, always `-readOnly`.
- Test each mechanic in the game before the next stage; record results in `docs\PLAN_PROJEKTU.md` and `docs\TESTY.md`.
- Plans and reports go to `docs\nieoficjalne\`, never to official docs; official docs do not link to unofficial files.

## Git & GitHub
If git does not work, continue the old way and just say so.
- After a milestone, verified fix or approved test: stage source, scripts and docs, concise commit, push `origin main`.
- Releases: with `gh` available, create a GitHub Release and attach the `.zip`.
- Never commit binaries, game files, logs or temp artifacts. Unverified experiments stay in `dist\mods\` sandbox
  folders, not on `main`. Never `git push --force` without asking.
