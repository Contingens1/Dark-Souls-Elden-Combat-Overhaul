"""Test package: the port boss stays dead after resting at a bonfire (EMEVD RestBehavior Default -> Restart).

Takes the EMEVD **as shipped** in dist\\mods\\bossy_nightreign\\files_porty (so the player's current loot / reward
instructions stay exactly as they are) and changes one header field of the port's own event: RestBehavior 0 -> 1.
Vanilla does the same in every map: 11505392 / 11515392 / 11205392 / 11805392 ("boss starts moving") and the unique
enemy defeat events 11200800 / 11200801 all have RestBehavior = Restart; without it the event ends at the kill and
nothing disables the boss again when the game respawns characters on rest.

Writes only under --out (default _strata\\devonia_noresp): one mod folder per port, each with just the one emevd.
Read-only on dist and on the game.

  python -B tools\\porty\\make_noresp_test.py [--out <dir>] [--ports c5800 c4720 c5810]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, read_file  # noqa: E402
from porty_m15 import PORTS  # noqa: E402

REPO = Path(r"G:\Projekty\workspace\ds1-elden-port")
SRC = REPO / r"dist\mods\bossy_nightreign\files_porty"
SF_DIR = REPO / r"work\scratch\sf\pub"
DEFAULT_OUT = REPO / r"_strata\devonia_noresp"


def fingerprint(em):
    """Every event: id, rest behavior, parameters and the full instruction list (bank, id, raw args)."""
    out = []
    for e in em.Events:
        out.append((int(e.ID), int(e.RestBehavior),
                    tuple((int(p.InstructionIndex), int(p.TargetStartByte), int(p.SourceStartByte),
                           int(p.ByteCount), int(p.UnkID)) for p in e.Parameters),
                    tuple((int(i.Bank), int(i.ID), bytes(i.ArgData)) for i in e.Instructions)))
    return out


def patch(sf, port: str, src: Path, out_dir: Path) -> dict:
    s = PORTS[port]
    m, eid = s["map"], int(s["event_base"])
    src_file = src / "event" / f"{m}.emevd.dcx"
    em = read_file(sf.EMEVD, str(src_file))
    before = fingerprint(em)
    mine = [e for e in em.Events if int(e.ID) == eid]
    assert len(mine) == 1, f"{m}: event {eid} not found exactly once"
    old_rest = int(mine[0].RestBehavior)
    mine[0].RestBehavior = sf.EMEVD.Event.RestBehaviorType.Restart

    folder = out_dir / f"files_{s['label'].lower()}_noresp"
    dst = folder / "event" / f"{m}.emevd.dcx"
    dst.parent.mkdir(parents=True, exist_ok=True)
    em.Write(str(dst))

    chk = read_file(sf.EMEVD, str(dst))
    after = fingerprint(chk)
    assert len(after) == len(before), "event count changed"
    diffs = [(a[0], a[1], b[1]) for a, b in zip(before, after) if a != b]
    assert diffs == [(eid, old_rest, 1)], f"unexpected changes: {diffs[:5]}"
    return {"port": port, "label": s["label"], "map": m, "event": eid, "entity": s["entity"],
            "flag_defeated": s["flag_defeated"], "rest_before": old_rest, "rest_after": 1,
            "events": len(after), "instructions": len(after[[e[0] for e in after].index(eid)][3]),
            "src": str(src_file), "out": str(dst), "bytes": dst.stat().st_size}


def rel(target: Path, start: Path) -> str:
    import os
    return Path(os.path.relpath(target, start)).as_posix()


def write_config(out_dir: Path, report: list[dict], base: Path) -> Path:
    """devonia_noresp.toml: the normal test set (config_test_all.toml) with the patched emevd folders first."""
    import tomllib
    cfg = tomllib.loads(base.read_text(encoding="utf-8-sig"))
    lines = [
        "# Test: Devonia ma zostac martwa po odpoczynku przy ognisku.",
        "# Przeciagnij ten plik na GRACZ\\uruchom\\debug.bat (panel + hitboxy). Reszta zestawu jak w normal.bat.",
        "#",
        "# Zmienia sie jeden plik: event\\m15_00_00_00.emevd.dcx, wziety 1:1 z files_porty, z jedna poprawka",
        "# w naglowku eventu 11500880: RestBehavior 0 (Default) -> 1 (Restart). Po odpoczynku event startuje od nowa,",
        "# widzi flage \"pokonana\" i znowu wylacza Devonie. Tak robi wanilia (11505392 / 11515392 / 11205392 /",
        "# 11805392 oraz eventy unikalnych przeciwnikow 11200800 / 11200801).",
        "# Paramy, modele, AI, dzwieki i nagrody zostaja z files_porty - nic innego sie nie zmienia.",
        "#",
        "# Godfrey i Ordovis maja ten sam blad i ten sam lek; ich linie sa wylaczone (enabled = true, zeby sprawdzic).",
        "# Powrot do zwyklego zestawu: normal.bat albo debug.bat bez przeciagania.",
        "[modengine]",
        "debug = false",
        "external_dlls = [",
    ]
    for d in cfg.get("modengine", {}).get("external_dlls", []):
        p = Path(d) if Path(d).is_absolute() else (base.parent / d)
        lines.append(f'    "{rel(p.resolve(), out_dir)}",')
    lines += ["]", "", "[extension.mod_loader]", "enabled = true", "loose_params = false", "mods = ["]
    for i, r in enumerate(report):
        on = "true" if i == 0 else "false"
        folder = f"files_{r['label'].lower()}_noresp"
        lines.append(f'    {{ enabled = {on}, name = "{r["label"].lower()}_noresp", path = "{folder}" }},')
    for m in cfg["extension"]["mod_loader"]["mods"]:
        p = Path(m["path"]) if Path(m["path"]).is_absolute() else (base.parent / m["path"])
        on = "true" if m.get("enabled", True) else "false"
        lines.append(f'    {{ enabled = {on}, name = "{m["name"]}", path = "{rel(p.resolve(), out_dir)}" }},')
    lines += ["]", "", "[extension.scylla_hide]", "enabled = false", ""]
    dst = out_dir / "devonia_noresp.toml"
    dst.write_text("\n".join(lines), encoding="utf-8")
    back = tomllib.loads(dst.read_text(encoding="utf-8"))
    assert len(back["extension"]["mod_loader"]["mods"]) == len(report) + len(cfg["extension"]["mod_loader"]["mods"])
    for m in back["extension"]["mod_loader"]["mods"]:
        assert (out_dir / m["path"]).is_dir(), f"missing mod folder: {m['path']}"
    for d in back["modengine"]["external_dlls"]:
        assert (out_dir / d).is_file(), f"missing dll: {d}"
    return dst


README = """# Devonia: ma zostać martwa po odpoczynku (test 10c)

**Uruchom:** przeciągnij `devonia_noresp.toml` na `GRACZ\\uruchom\\debug.bat`.
To zwykły zestaw z `normal.bat` (panel + hitboxy) plus jeden podmieniony plik skryptu mapy.

## Kroki
1. Teleport na dach Sen's Fortress: Ctrl+Alt+8 (albo dojdź normalnie). Bossy wracają po Ctrl+Alt+9.
2. Zabij Devonię.
3. Odpocznij przy ognisku, wróć na dach — ma jej nie być. Usiądź drugi raz i sprawdź ponownie.
4. Wyjdź z gry i wczytaj zapis — też ma jej nie być.
5. Ctrl+Alt+9, odpocznij — ma wrócić i normalnie walczyć, z paskiem bossa.

Napisz „zostaje martwa” albo co się stało (czy wróciła, czy miała pasek bossa). F8 zapisuje log.

## Co jest w środku
`files_devonia_noresp\\event\\m15_00_00_00.emevd.dcx` — kopia 1:1 z `dist\\mods\\bossy_nightreign\\files_porty`,
z jedną zmianą w nagłówku eventu 11500880: `RestBehavior` 0 (Default) → 1 (Restart).
Przy odpoczynku gra odradza postacie mapy, a event z `Default` zostaje zakończony i nikt nie wyłącza pokonanego
bossa ponownie. Wanilia ma `Restart` we wszystkich eventach bossów (11505392 / 11515392 / 11205392 / 11805392)
i w eventach unikalnych przeciwników (11200800 / 11200801).
Paramy, modele, AI, dźwięki i nagrody zostają z `files_porty` — ten folder podmienia tylko skrypt mapy.

Godfrey (`files_godfrey_noresp`) i Ordovis (`files_ordovis_noresp`) mają ten sam błąd i ten sam lek; ich linie
w tomlu są wyłączone. Ustaw `enabled = true`, żeby sprawdzić je w Anor Londo / Darkroot Garden.

## Odtworzenie
`python -B tools\\porty\\make_noresp_test.py` (czyta `dist`, pisze tylko tutaj). Raport: `noresp_report.json`.
Poprawka źródłowa: `tools\\porty\\apply_portevent.py` (`RestBehaviorType.Restart`) + sprawdzenie w `verify_porty_all.py`.
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", type=Path, default=SRC)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--sf-dir", type=Path, default=SF_DIR)
    ap.add_argument("--ports", nargs="*", default=["c5800", "c4720", "c5810"], choices=sorted(PORTS))
    ap.add_argument("--base-config", type=Path, default=REPO / r"dist\mods\bossy_nightreign\config_test_all.toml")
    a = ap.parse_args()
    sf = load_soulsformats(str(a.sf_dir))
    out = a.out.resolve()
    report = [patch(sf, p, a.src.resolve(), out) for p in a.ports]
    cfg = write_config(out, report, a.base_config.resolve())
    (out / "README.md").write_text(README, encoding="utf-8")
    (out / "noresp_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("config:", cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())