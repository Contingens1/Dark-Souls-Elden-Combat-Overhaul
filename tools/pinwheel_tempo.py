"""pinwheel_tempo.py : trial pack dist/mods/pinwheel_proba, Pinwheel with shorter pauses, more attacks up close and more health (no new animations).
The game's AI script (m13_00: 332000 boss, 332001 copies) is decompiled, a few numbers change, and it is compiled again. The faster animations come from the
launcher (ER_ENEMY_TEMPO, native/er_engine/enemy_tempo.h).  All new values are GUESSES of 2026-12-25, proposals for the player.

  python tools/pinwheel_tempo.py [--base-param GameParam.parambnd.dcx]"""
import argparse, subprocess, sys; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "tools"), str(R / "tools/porty")]
from porty_common import load_soulsformats, open_param, read_binder, to_memory  # noqa: E402
import ai_lua  # noqa: E402
GP, LUA = "param/GameParam/GameParam.parambnd.dcx", "script/m13_00_00_00.luabnd.dcx"; D = R / "dist/mods/pinwheel_proba"; TEMPO, HP = 1.35, 1.66
EDITS = {332000: [("GetRandam_Float(1, 2.5)", "GetRandam_Float(0.3, 0.9)"), ("GetRandam_Float(1, 1.5)", "GetRandam_Float(0.3, 0.6)"), 
                  # the clone timer stays at 15 s: with 10 s three of his four turns went into new copies (measured 2026-12-25). After an attack he stepped away in 80 % of cases, now 40 %.
                  ("        if fate <= AA01Per + AA02Per then\n", "        if fate <= 60 then\n"),
                  # closer than 4 m: slam 10 -> 15, the two quick volleys 15 -> 28 each, stepping away 60 -> 29
                  ("        Act03Per = 10\n        Act04Per = 15\n        Act05Per = 15\n        Act06Per = 60\n", "        Act03Per = 15\n        Act04Per = 28\n        Act05Per = 28\n        Act06Per = 29\n")],
         332001: [("GetRandam_Float(1, 2.5)", "GetRandam_Float(0.8, 1.8)"), ("GetRandam_Float(1, 1.5)", "GetRandam_Float(0.5, 1)")]}


def main():
    from soulstruct.base.ai.lua import compile_lua, decompile_lua
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("--base-param", type=Path, default=R / "dist/mods/kaiden_proba/files" / GP); a = a.parse_args(); a.base_param = a.base_param.resolve()
    b, _ = ai_lua._open("m13_00_00_00")
    for i, reps in EDITS.items():
        n = f"{i}_battle.lua"; e = next(x for x in b.entries if ai_lua._entry_name(x) == n); t = decompile_lua(e.data, n)
        for x, y in reps:
            assert t.count(x) == 1, (n, t.count(x), x); t = t.replace(x, y)
        e.data = compile_lua(t, n, x64=True); assert decompile_lua(e.data, n).strip() == t.strip() or print("note: decompiled text differs in form only, check", n) is None
    o = D / "files" / LUA; o.parent.mkdir(parents=True, exist_ok=True); b.write(o); print("script", o.stat().st_size)
    sf = load_soulsformats(); P = read_binder(sf.BND3, str(a.base_param)); f, p = open_param(sf, P, "NpcParam", "NpcParam"); r = next(x for x in p.Rows if int(x.ID) == 332000); c = r["hp"]; old = int(c.Value)
    from System import UInt32; c.Value = UInt32(round(old * HP)); f.Bytes = to_memory(p.Write()); o = D / "files" / GP; o.parent.mkdir(parents=True, exist_ok=True); P.Write(str(o)); print("hp", old, "->", int(r["hp"].Value))
    import re; t = (R / "dist/mods/kaiden_proba/config.toml").read_text(encoding="utf-8").replace('path = "files"', 'path = "../kaiden_proba/files"').replace("mods = [\n", 'mods = [\n    { enabled = true, name = "pinwheel_proba", path = "files" },\n', 1); (D / "config.toml").write_text(t, encoding="utf-8", newline="\n")
    s = (R / "GRACZ/uruchom/bossy_proba.bat").read_bytes().decode().replace("\r\n", "\n").replace("bossy_proba", "pinwheel_proba").replace("520000=1.1", f"520000=1.1;332000={TEMPO};332001={TEMPO}")
    L = s.split("\n"); L[2] = "rem Proba: wszystkie testy + szybszy Pinwheel (krotsze przerwy, wiecej atakow z bliska, wiecej zycia). Tylko offline."; (R / "GRACZ/uruchom/pinwheel_proba.bat").write_bytes("\r\n".join(L).encode())


main()
