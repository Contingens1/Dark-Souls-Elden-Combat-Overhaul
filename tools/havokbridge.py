"""Dostep do soulstruct-havok (toolsy/soulstruct-havok, klon z GitHuba - nie instalowany przez pip).
Dokleja jego katalog src do przestrzeni nazw `soulstruct`, zeby dzialalo `import soulstruct.havok`.
"""
from __future__ import annotations

import sys
from pathlib import Path

HAVOK_SRC = Path(__file__).resolve().parent.parent.parent / "toolsy" / "soulstruct-havok" / "src"


def load_havok():
    import soulstruct
    src = HAVOK_SRC
    if not src.is_dir():
        src = Path.home() / "workspace" / "toolsy" / "soulstruct-havok" / "src"
    extra = str(src / "soulstruct")
    if extra not in list(soulstruct.__path__):
        soulstruct.__path__.append(extra)
    if str(src) not in sys.path:
        sys.path.append(str(src))
    import soulstruct.havok  # noqa: F401
    return soulstruct.havok
