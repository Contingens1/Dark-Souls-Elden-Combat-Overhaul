"""Copy line ranges of a source file into one review file, each block headed with its line numbers.
Usage: python pack_cpp_ranges.py <source> <out> <header.md> <from-to> [<from-to> ...]
The header file (context + task for the reviewer) goes first; code blocks follow in the given order."""
import sys
from pathlib import Path


def main():
    src, out, header = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
    parts = [header.read_text(encoding="utf-8").rstrip(), ""]
    total = 0
    for rng in sys.argv[4:]:
        a, b = (int(x) for x in rng.split("-"))
        parts.append(f"### {src.name} lines {a}-{b}")
        parts.append("```cpp")
        for n in range(a, b + 1):
            parts.append(f"{n:5d}  {lines[n - 1]}")
        parts.append("```")
        parts.append("")
        total += b - a + 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"{out}: {total} code lines, {out.stat().st_size} bytes")


if __name__ == "__main__":
    main()
