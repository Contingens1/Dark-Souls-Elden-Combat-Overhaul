"""Read-only: which LuaGNL symbols / LuaInfo goals does the c4050 poc luabnd add vs the p2 base."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, ensure_soulstruct  # noqa: E402

ensure_soulstruct()
from soulstruct.base.ai.luagnl import LuaGNL  # noqa: E402
from soulstruct.base.ai.luainfo import LuaInfo  # noqa: E402
from soulstruct.containers import Binder  # noqa: E402

poc = Binder.from_path(REPO / r"gemini\c4050_port\poc_mod\files\script\m18_00_00_00.luabnd.dcx")
p2 = Binder.from_path(REPO / r"dist\mods\bossy_nightreign\files_c5370_p2\script\m18_00_00_00.luabnd.dcx")
van = Binder.from_path(Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\script\m18_00_00_00.luabnd.dcx"))


def gnl(b):
    return b.find_entry_by_id(1000000).to_binary_file(LuaGNL).names


def goals(b):
    return [(int(g.goal_id), str(g.goal_type), g.goal_name) for g in b.find_entry_by_id(1000001).to_binary_file(LuaInfo).goals]


for label, b in (("poc", poc), ("p2", p2), ("vanilla", van)):
    print(label, "entries", [(int(e.entry_id), e.name) for e in b.entries if int(e.entry_id) < 1000000][-4:],
          "gnl", len(gnl(b)), "goals", len(goals(b)))
print("poc-p2 gnl:", [n for n in gnl(poc) if n not in set(gnl(p2))])
print("p2-poc gnl:", [n for n in gnl(p2) if n not in set(gnl(poc))][:20])
print("poc-p2 goals:", sorted(set(goals(poc)) - set(goals(p2))))
print("p2-poc goals:", sorted(set(goals(p2)) - set(goals(poc))))
print("poc-vanilla gnl:", [n for n in gnl(poc) if n not in set(gnl(van))])
