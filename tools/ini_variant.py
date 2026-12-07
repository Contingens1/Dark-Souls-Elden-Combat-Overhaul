"""Test variants of er_engine.ini (bisect tests): set keys, keep a backup, restore it.

    python tools/ini_variant.py set <ini> Section.Key=value [...]   backup to <ini>.przed_wariantem (once), set keys
    python tools/ini_variant.py restore <ini>                          put the backup back, remove it

Only existing `Key=` lines of the given section are changed (comments and order stay); a missing key is an error,
except with a leading `+` (`+Debug.JumpOffMask=1`): then it is appended in a new section at the end.
"""
import re
import shutil
import sys
from pathlib import Path


def set_keys(ini: Path, pairs: list[str]) -> None:
    backup = ini.with_name(ini.name + ".przed_wariantem")
    if not backup.exists():
        shutil.copy2(ini, backup)
    raw = backup.read_bytes().decode("utf-8")  # always from the original: variants do not stack
    newline = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(newline)
    for pair in pairs:
        add = pair.startswith("+")  # +Section.Key=value: append the key in a new section at the end if it is missing
        dotted, value = pair.lstrip("+").split("=", 1)
        section, key = dotted.split(".", 1)
        cur, hit = None, False
        for i, line in enumerate(lines):
            m = re.match(r"\s*\[(.+)\]\s*$", line)
            if m:
                cur = m.group(1)
                continue
            if cur == section and re.match(rf"\s*{re.escape(key)}\s*=", line):
                lines[i] = f"{key}={value}"
                hit = True
                break
        if not hit and add:
            lines += ["", f"[{section}]", f"{key}={value}"]
            hit = True
        if not hit:
            sys.exit(f"ini_variant: no {key}= in [{section}] of {ini}")
        print(f"  [{section}] {key}={value}")
    ini.write_bytes(newline.join(lines).encode("utf-8"))


def restore(ini: Path) -> None:
    backup = ini.with_name(ini.name + ".przed_wariantem")
    if not backup.exists():
        print("ini_variant: no backup, the ini is already the original")
        return
    shutil.copy2(backup, ini)
    backup.unlink()
    print(f"ini_variant: {ini.name} restored")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("set", "restore"):
        sys.exit(__doc__)
    path = Path(sys.argv[2])
    if sys.argv[1] == "set":
        set_keys(path, sys.argv[3:])
    else:
        restore(path)
