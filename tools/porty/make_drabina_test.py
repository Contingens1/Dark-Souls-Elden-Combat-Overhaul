"""Test package: the short ladder in Sen's Fortress, without touching commits or dist.

Takes the MSB and EMEVD **as shipped** in dist\\mods\\bossy_nightreign\\files_porty (so the player's current ports
and loot stay exactly as they are), adds the ladder part (apply_drabina.py) and the trimmed Sen's ladder model
(make_drabina_model.py), and writes a mod folder + a launcher config that can be dragged onto
GRACZ\\uruchom\\debug.bat. Also applies the bonfire-rest fix to Devonia's event, so the package does not bring
the respawn bug back.

  python -B tools\\porty\\make_drabina_test.py [--out <dir>]
"""
from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_drabina_model  # noqa: E402
from porty_common import load_soulsformats  # noqa: E402
from apply_drabina import LADDER, apply_event, apply_msb  # noqa: E402
from make_noresp_test import REPO, SF_DIR, SRC, rel  # noqa: E402

DEFAULT_OUT = REPO / r"_strata\drabina_devonia"
FOLDER = "files_drabina"

README = """# Drabina w Sen's Fortress — obejście Devonii do ogniska (test, wersja 2)

**Uruchom:** przeciągnij `drabina_devonia.toml` na `GRACZ\\uruchom\\debug.bat`.
To zwykły zestaw z `normal.bat` (panel + hitboxy) plus trzy podmienione pliki.

## Co się zmieniło wobec pierwszej wersji
Pierwsza drabina była z Blighttown (`o4122`, rdza) i kończyła wspinaczkę 0.35 m **pod** podłogą,
bo jej górny punkt wyjścia (dummy 192) jest tylko 3.05 m nad podstawą. Teraz:

- model to **drewniana drabina z Twierdzy Sena `o5402`** (tekstura `m15_obj_wood`, ta sama co pozostałe
  drabiny w tej mapie), przycięta w środku o **1.088 m** — z 5.076 m zrobiło się 3.988 m;
- górne punkty wyjścia (dummy 192 i 194) zjechały razem z górną częścią, więc wyjście z drabiny
  wypada **dokładnie na podłodze** na poziomie ogniska (60.020 przy podłodze 60.025);
- dolny punkt wejścia (dummy 191) stoi na podeście (56.600).

Wanilia nie stawia nigdzie części `o5402`, więc podmiana `obj\\o5402.objbnd.dcx` nie zmienia nic innego.

## Gdzie jest drabina
Na podeście przy schodach, w miejscu znacznika **(77.96, 56.66, 290.05)** — 0.4 m na północ jest ściana,
a nad nią podłoga na poziomie ogniska.

## Kroki
1. Stań na podeście przy znaczniku (Ctrl+Alt+8 teleportuje na ostatnią zapisaną pozycję).
2. Wejdź po drabinie na górę.
3. Idź korytarzem: **na zachód** ok. 5 m, potem **na północ** ok. 8 m — dojdziesz do ogniska.
   Devonia zostaje na dachu, 7 m wyżej; nie trzeba koło niej przechodzić.
4. Zapal ognisko, wróć tą samą drogą i zejdź z drabiny w dół.
5. Przy okazji: zabij Devonię i odpocznij przy ognisku — ma zostać martwa (ta paczka ma też tę poprawkę).

## Co sprawdzić
- **wyjście na górze**: postać staje na podłodze, nie wchodzi w nią i nie zostaje w powietrzu;
- **zejście w dół**: da się zejść i postać staje na podeście;
- drabina wygląda jak drewniane drabiny Sena (nie rdza z Blighttown);
- szyny są ciągłe — w połowie wysokości jest szew po cięciu; sprawdź, czy nie ma tam dziury ani uskoku;
- drabina stoi przy ścianie, nie wisi i nie zapada się w podest, nie blokuje schodów.

## Co jest w środku
- `files_drabina\\obj\\o5402.objbnd.dcx` — przycięty model drabiny Sena (FLVER, bez HKX — wanilia też go
  nie ma dla `o5402`, tak samo jak dla drabin w Depths `o3040`-`o3048`, które działają).
- `files_drabina\\map\\MapStudio\\m15_00_00_00.msb` — kopia z `files_porty` + część `o5402_0000`
  (entity 1501144, pozycja 77.96 / 56.568 / 290.06, obrót 0).
- `files_drabina\\event\\m15_00_00_00.emevd.dcx` — kopia z `files_porty` + `RegisterLadder(11500018, 11500019,
  1501144)` w evencie 0 oraz `RestBehavior = Restart` dla eventu Devonii (11500880).

Paramy, AI, dźwięki i nagrody zostają z `files_porty`.

## Odtworzenie
`python -B tools\\porty\\make_drabina_test.py` (czyta `dist`, pisze tylko tutaj). Raport: `drabina_report.json`.
Źródła: `tools\\porty\\apply_drabina.py` (MSB + event), `tools\\porty\\make_drabina_model.py` (cięcie modelu).
Pomiary i uzasadnienie: `_strata\\PLAN_OBEJSCIE_DEVONIA.md`.
"""


def write_config(out_dir: Path, base: Path) -> Path:
    cfg = tomllib.loads(base.read_text(encoding="utf-8-sig"))
    lines = [
        "# Test: drabina w Sen's Fortress — dojscie do ogniska z pominieciem Devonii.",
        "# Przeciagnij ten plik na GRACZ\\uruchom\\debug.bat. Reszta zestawu jak w normal.bat.",
        "#",
        "# Podmienia trzy pliki (MSB + EMEVD mapy m15_00 wziete 1:1 z files_porty, plus model drabiny):",
        "#   - przycieta drewniana drabina Sena o5402 (5.076 -> 3.988 m),",
        "#   - czesc drabiny o5402_0000 przy schodach + wpis modelu,",
        "#   - RegisterLadder(11500018, 11500019, 1501144) w evencie 0,",
        "#   - przy okazji RestBehavior = Restart dla eventu Devonii (zostaje martwa po odpoczynku).",
        "# Paramy, modele bossow, AI, dzwieki i nagrody zostaja z files_porty.",
        "[modengine]",
        "debug = false",
        "external_dlls = [",
    ]
    for d in cfg.get("modengine", {}).get("external_dlls", []):
        p = Path(d) if Path(d).is_absolute() else (base.parent / d)
        lines.append(f'    "{rel(p.resolve(), out_dir)}",')
    lines += ["]", "", "[extension.mod_loader]", "enabled = true", "loose_params = false", "mods = [",
              f'    {{ enabled = true, name = "drabina_devonia", path = "{FOLDER}" }},']
    for m in cfg["extension"]["mod_loader"]["mods"]:
        p = Path(m["path"]) if Path(m["path"]).is_absolute() else (base.parent / m["path"])
        on = "true" if m.get("enabled", True) else "false"
        lines.append(f'    {{ enabled = {on}, name = "{m["name"]}", path = "{rel(p.resolve(), out_dir)}" }},')
    lines += ["]", "", "[extension.scylla_hide]", "enabled = false", ""]
    dst = out_dir / "drabina_devonia.toml"
    dst.write_text("\n".join(lines), encoding="utf-8")
    back = tomllib.loads(dst.read_text(encoding="utf-8"))
    for m in back["extension"]["mod_loader"]["mods"]:
        assert (out_dir / m["path"]).is_dir(), f"missing mod folder: {m['path']}"
    for d in back["modengine"]["external_dlls"]:
        assert (out_dir / d).is_file(), f"missing dll: {d}"
    return dst


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", type=Path, default=SRC)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--sf-dir", type=Path, default=SF_DIR)
    ap.add_argument("--base-config", type=Path, default=REPO / r"dist\mods\bossy_nightreign\config_test_all.toml")
    a = ap.parse_args()
    sf = load_soulsformats(str(a.sf_dir))
    out, src, m = a.out.resolve(), a.src.resolve(), LADDER["map"]
    folder = out / FOLDER
    report = [
        make_drabina_model.build(folder),
        apply_msb(sf, src / "map" / "MapStudio" / f"{m}.msb", folder / "map" / "MapStudio" / f"{m}.msb"),
        apply_event(sf, src / "event" / f"{m}.emevd.dcx", folder / "event" / f"{m}.emevd.dcx", noresp=True),
    ]
    cfg = write_config(out, a.base_config.resolve())
    (out / "README.md").write_text(README, encoding="utf-8")
    (out / "drabina_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("config:", cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())