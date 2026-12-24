"""Build work/porty/stage/kaiden/files from the chosen bases (read-only inputs) with the apply_kaiden_* scripts.

Bases (see RAPORT_kaiden.md): GameParam = dist/mods/bossy_nightreign/files_bosses_param (first in config_test_all.toml),
m18 luabnd = files_c5370_p2 (Gwyn phase 2), m18 msb = vanilla DSR (no mod overrides it).
Also copies chr/c4050.chrbnd.dcx and c4050.anibnd.dcx from the gemini poc and adds the parry, riposte and backstab to the
anibnd (kaiden/kaiden_parry.py; their ThrowParam rows come from apply_kaiden_gameparam.py).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "kaiden"))
from kaiden_parry import apply_parry_anibnd  # noqa: E402

REPO = next(p for p in HERE.parents if (p / "native").is_dir() and (p / "tools").is_dir())
STAGE = REPO / "work" / "porty" / "stage" / "kaiden" / "files"
POC = REPO / "gemini" / "c4050_port" / "poc_mod" / "files"
BOSS = REPO / "dist" / "mods" / "bossy_nightreign"
VANILLA_MSB = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\map\MapStudio\m18_00_00_00.msb")  # read only

JOBS = (
    ("apply_kaiden_gameparam.py", BOSS / r"files_bosses_param\param\GameParam\GameParam.parambnd.dcx",
     STAGE / r"param\GameParam\GameParam.parambnd.dcx"),
    ("apply_kaiden_luabnd.py", BOSS / r"files_c5370_p2\script\m18_00_00_00.luabnd.dcx",
     STAGE / r"script\m18_00_00_00.luabnd.dcx"),
    ("apply_kaiden_msb.py", VANILLA_MSB, STAGE / r"map\MapStudio\m18_00_00_00.msb"),
)


def main() -> int:
    for script, base, out in JOBS:
        r = subprocess.run([sys.executable, "-B", str(HERE / script), "--in", str(base), "--out", str(out)],
                           capture_output=True, text=True)
        print(f"== {script} rc={r.returncode}\n{r.stdout.strip()}\n{r.stderr.strip()}")
        if r.returncode:
            return r.returncode
    for name in ("c4050.chrbnd.dcx", "c4050.anibnd.dcx"):
        dst = STAGE / "chr" / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(POC / "chr" / name, dst)
        print("copied", dst)
    print("parry:", json.dumps(apply_parry_anibnd(STAGE / "chr" / "c4050.anibnd.dcx")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
