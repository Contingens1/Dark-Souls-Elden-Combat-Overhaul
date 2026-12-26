# Dark Souls: Elden Combat Overhaul

English version: [README-en.md](README-en.md)

Mod do **Dark Souls: Remastered**: ruch, uniki, skok i tempo walki z **Elden Ringa**, przerobieni bossowie i nowi przeciwnicy.

## Jak zagrać

1. Pobierz [Mod Engine 2 dla Dark Souls Remastered](https://www.nexusmods.com/darksoulsremastered/mods/790) i rozpakuj go gdziekolwiek.
2. Pobierz paczkę moda z zakładki **[Releases](../../releases)** i rozpakuj ją poza folderem gry.
3. Uruchom `Setup.bat` (Windows) albo `Setup_Linux` (Linux), wybierz, jak chcesz grać, i kliknij **GRAJ**.

**Graj tylko offline.** Mod nie zmienia plików gry. To wersje testowe (pre-release), więc zdarzają się błędy.

## Co jest w modzie

* **Ruch:** animacje chodu, biegu, sprintu i przewrotów z Elden Ringa, przewrót i sprint w każdą stronę przy namierzeniu, picie Estusa i podnoszenie przedmiotów w marszu.
* **Skok** pod osobnym przyciskiem (L3 na padzie, spacja na klawiaturze), ze sterowaniem w locie i atakami z wyskoku.
* **Walka:** ciosy w tempie Elden Ringa, kamera przy namierzeniu jak w Elden Ringu.
* **Przerobieni bossowie:** Artorias, Gwyn, Capra Demon, Gaping Dragon, Centipede Demon, Asylum Demon, Stray Demon, Taurus Demon, Pinwheel oraz Ornstein i Smough. Fale zamiast niewidocznych wybuchów u kilku innych.
* **Nowi przeciwnicy z Elden Ringa i Dark Souls III:** Kaiden, Gwynfrey, Devonia, Ordovis, Dragonslayer Armour, Firesage i Demon Prince. Do zdobycia między innymi Axe of Gwynfrey, Ring of the Crucible i cud Crucible Tremor.
* **Okno moda** z gotowymi presetami. Każdą funkcję, każdego bossa i każdego przeciwnika włączysz i wyłączysz osobno.

Szczegóły, sterowanie, historia zmian i znane błędy są w podręczniku (przycisk w oknie moda) i w opisach wydań. Źródła podręcznika: [native/er_engine/docs](native/er_engine/docs).

## Repozytorium

* `native/er_engine/` — biblioteka hooków `er_engine.dll` (C++, MinHook), okno na Windowsa (`setup/`), teksty paczki (`docs/`) i skrypt budujący wydania.
* `native/launcher_linux/` — okno na Linuksa (C#, Avalonia).
* `native/ghidra_scripts/` — skrypty do analizy silnika gry w Ghidrze.
* `tools/` — narzędzia do plików gry (`.dcx`, `.bnd`, `.tae`, ESD, parametry), porty przeciwników i testy paczki (`tools/launcher/`).
* `docs/` — plan projektu, testy i mapy animacji.

## Podziękowania i wykorzystane zasoby

* **Player Animations Repository** (Nexus Mods, DSR #748) — animacje z Elden Ringa przeniesione na szkielet DSR (wykorzystane w plikach `.anibnd.dcx`). **Zabrania się dalszej redystrybucji tych plików bez zgody autorów repozytorium.**
* **DSROmniRoll** (Nexus Mods, DSR #1378) oraz **Simple Estus Walking** — inspiracje koncepcyjne dla własnych implementacji przewrotu we wszystkie strony i picia w ruchu (ich pliki nie są częścią projektu).
* **Mod Engine 2** (`soulsmods`) https://www.nexusmods.com/darksoulsremastered/mods/790 — środowisko ładowania modyfikacji dla Dark Souls: Remastered.
* **Avalonia** (AvaloniaUI), czcionki Inter i Marcellus — okno na Linuksa.
* **MinHook** (Tsuda Kageyu) — biblioteka hooków wykorzystana w `er_engine.dll`.
* **Elden Ring Nightreign** (FromSoftware) — animacje ataków drugiej fazy Artoriasa przeniesione do paczki; animacje i logika AI Gaping Dragona jako wzór.
* **Elden Ring** (FromSoftware) — animacje ataków Omen Killera przeniesione na Capra Demona.
* **Dark Souls III** (FromSoftware) — animacje i przejście fazy Soul of Cinder przeniesione na Gwyna; kombinacje ataków SoC jako wzór dla jego AI.
* **Narzędzia społecznościowe:** SoulsFormats, soulstruct, Ghidra, DS Anim Studio.

**Licencja:** kod projektu (`native/`, `tools/` i skrypty) udostępniany jest na licencji **GPL-3.0** — zob. plik [LICENSE](LICENSE). Licencja nie obejmuje plików gier, animacji z Elden Ringa, Nightreign i Dark Souls III ani zewnętrznych narzędzi (Mod Engine 2, MinHook, Ghidra itd.), które podlegają własnym licencjom.

## Disclaimer

This is an unofficial, non-commercial, fan-made modification created for educational and personal use.

All original game assets, animations, names, and trademarks belong to **FromSoftware, Inc.** and **Bandai Namco Entertainment Inc.**

To use this mod, you must legally own copies of the respective games (*Dark Souls: Remastered*, *Dark Souls III*, *Elden Ring* and *Elden Ring Nightreign*). Do not monetize, re-upload, or redistribute these files commercially.

## Wesprzyj projekt

Ten mod jest i zawsze pozostanie w 100% darmowy i open-source. Jeśli jednak podoba Ci się ta praca i chcesz wesprzeć dalsze aktualizacje, możesz postawić mi kawę:

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://www.buymeacoffee.com/contingens)
