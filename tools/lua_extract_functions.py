"""Cut named functions out of decompiled Lua / Havok Script text (e.g. ER c0000.hks after decompiling).
A function = a line starting with `function <name>(` up to the next top-level `function` line (decompiler output
puts top-level functions at column 0). Names are regexes; a function whose body calls one of the picked ones is
not added automatically - list it too.
Usage: python lua_extract_functions.py <decompiled.lua> <out.txt> <name_regex> [<name_regex> ...]"""
import re
import sys
from pathlib import Path


def main():
    text = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace").splitlines()
    pats = [re.compile(p) for p in sys.argv[3:]]
    starts = [i for i, l in enumerate(text) if re.match(r"(local\s+)?function\s+[\w.:]+\s*\(", l)]
    starts.append(len(text))
    picked, chunks = [], []
    for a, b in zip(starts, starts[1:]):
        name = re.match(r"(?:local\s+)?function\s+([\w.:]+)", text[a]).group(1)
        if any(p.fullmatch(name) for p in pats):
            picked.append(name)
            chunks.append("\n".join(text[a:b]).rstrip())
    Path(sys.argv[2]).write_text("\n\n".join(chunks) + "\n", encoding="utf-8")
    print(f"{len(picked)} functions: {', '.join(picked)}")


if __name__ == "__main__":
    main()
