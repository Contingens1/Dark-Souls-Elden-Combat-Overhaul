# ER-Inspired DSR Remake

Polska wersja: [README.md](README.md)

A mod for **Dark Souls: Remastered**: movement, dodges, jump and combat pace from **Elden Ring**, reworked bosses and new enemies.

## How to play

1. Download [Mod Engine 2 for Dark Souls Remastered](https://www.nexusmods.com/darksoulsremastered/mods/790) and extract it anywhere.
2. Download the package of the mod from **[Releases](../../releases)** and extract it outside the game folder.
3. Run `Setup.bat` (Windows) or `Setup_Linux` (Linux), choose how you want to play and click **PLAY**.

**Play offline only.** The mod does not change the game's files. These are test versions (pre-releases), so bugs happen.

## What is in the mod

* **Movement:** walk, run, sprint and roll animations from Elden Ring, roll and sprint in every direction while locked on, drinking Estus and picking up items while walking.
* **Jump** on its own button (L3 on the pad, Space on the keyboard), with control in the air and jump attacks.
* **Combat:** attacks at Elden Ring's pace, a lock-on camera like in Elden Ring.
* **Reworked bosses:** Artorias, Gwyn, Capra Demon, Gaping Dragon, Centipede Demon, Asylum Demon, Stray Demon, Taurus Demon, Pinwheel, and Ornstein and Smough. Waves instead of invisible explosions for several others.
* **New enemies from Elden Ring and Dark Souls III:** Kaiden, Gwynfrey, Devonia, Ordovis, Dragonslayer Armour, Firesage and Demon Prince. Among the rewards: Axe of Gwynfrey, Ring of the Crucible and the miracle Crucible Tremor.
* **A window for the mod** with ready presets. Every feature, every boss and every enemy can be switched on and off separately.

Details, controls, the change history and known bugs are in the manual (button in the window of the mod) and in the release notes. Sources of the manual: [native/er_engine/docs](native/er_engine/docs).

## Repository

* `native/er_engine/` — the hook library `er_engine.dll` (C++, MinHook), the Windows window (`setup/`), the texts of the package (`docs/`) and the release build script.
* `native/launcher_linux/` — the Linux window (C#, Avalonia).
* `native/ghidra_scripts/` — scripts for analysing the game's engine in Ghidra.
* `tools/` — tools for the game's files (`.dcx`, `.bnd`, `.tae`, ESD, params), enemy ports and the tests of the package (`tools/launcher/`).
* `docs/` — project plan, tests and animation maps.

## Acknowledgements and resources

* **Player Animations Repository** (Nexus Mods, DSR #748) — Elden Ring animations ported to the DSR skeleton (used in the `.anibnd.dcx` files). **Further redistribution of these files without the repository authors' permission is prohibited.**
* **DSROmniRoll** (Nexus Mods, DSR #1378) and **Simple Estus Walking** — conceptual inspiration for our own implementations of omni-directional rolling and drinking while moving (their files are not part of this project).
* **Mod Engine 2** (`soulsmods`) — mod loading environment for Dark Souls: Remastered.
* **Avalonia** (AvaloniaUI), the fonts Inter and Marcellus — the Linux window.
* **MinHook** (Tsuda Kageyu) — hooking library used in `er_engine.dll`.
* **Elden Ring Nightreign** (FromSoftware) — second-phase Artorias attack animations ported into the package; Gaping Dragon animations and AI logic as the model.
* **Elden Ring** (FromSoftware) — Omen Killer attack animations ported to Capra Demon.
* **Dark Souls III** (FromSoftware) — Soul of Cinder animations and phase transition ported to Gwyn; the SoC attack combos as the model for his AI.
* **Community tools:** SoulsFormats, soulstruct, Ghidra, DS Anim Studio.

**License:** the project code (`native/`, `tools/` and scripts) is released under the **GPL-3.0 License**; see [LICENSE](LICENSE). The license does not cover game files, Elden Ring, Nightreign and Dark Souls III animations, or third-party tools (Mod Engine 2, MinHook, Ghidra, etc.), which remain under their own licenses.

## Disclaimer

This is an unofficial, non-commercial, fan-made modification created for educational and personal use.

All original game assets, animations, names, and trademarks belong to **FromSoftware, Inc.** and **Bandai Namco Entertainment Inc.**

To use this mod, you must legally own copies of the respective games (*Dark Souls: Remastered*, *Dark Souls III*, *Elden Ring* and *Elden Ring Nightreign*). Do not monetize, re-upload, or redistribute these files commercially.

## Support the Project

This mod is and will always remain 100% free and open-source. However, if you enjoy my work and want to support future updates, feel free to buy me a coffee:

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://www.buymeacoffee.com/contingens)
