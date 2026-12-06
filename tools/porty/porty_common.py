"""Shared helpers for the port apply scripts (tools/porty; data in work/porty). Read-only on inputs; writes only to --out."""
from __future__ import annotations

import ntpath
import sys
from pathlib import Path

sys.dont_write_bytecode = True

REPO = next(p for p in Path(__file__).resolve().parents if (p / "native").is_dir() and (p / "tools").is_dir())
WS = Path(r"C:\Users\nemos\workspace")  # junction to G:\Projekty\workspace
TOOLS_DIR = REPO / "tools"
DS1_PARAM_DEFS = WS / "toolsy" / "Smithbox_2_2_6_2026_09_20_b" / "Assets" / "PARAM" / "DS1R" / "Defs"
SOULSTRUCT_SRC = WS / "toolsy" / "soulstruct" / "src"

for p in (TOOLS_DIR,):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from sfbridge import load_soulsformats, read_binder, read_file, to_memory  # noqa: E402,F401

# (param file name, paramdef name) for the four tables Kaiden touches
PARAM_TABLES = (
    ("NpcParam", "NpcParam"),
    ("NpcThinkParam", "NpcThinkParam"),
    ("AtkParam_Npc", "AtkParam"),
    ("BehaviorParam", "BehaviorParam"),
)


def open_param(sf, bnd, pname: str, dname: str):
    """Return (binder file, PARAM with paramdef applied) for a table inside a GameParam BND3."""
    files = {ntpath.basename(str(f.Name)).lower(): f for f in bnd.Files}
    f = files[f"{pname.lower()}.param"]
    p = read_file(sf.PARAM, f.Bytes)
    p.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(DS1_PARAM_DEFS / f"{dname}.xml"), False))
    return f, p


def row_cells(row) -> dict:
    """Row -> {field: value} with plain python values (for comparisons)."""
    return {str(c.Def.InternalName): str(c.Value) for c in row.Cells}


def ensure_soulstruct() -> None:
    if str(SOULSTRUCT_SRC) not in sys.path:
        sys.path.insert(0, str(SOULSTRUCT_SRC))
