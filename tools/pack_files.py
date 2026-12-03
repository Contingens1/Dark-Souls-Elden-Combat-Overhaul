"""Join whole text files into one review file: header first, then each file in a fenced block named by its path.
Usage: python pack_files.py <out> <header.md> <lang> <file> [<file> ...]   (lang = fence language, e.g. c, lua)"""
import sys
from pathlib import Path


def main():
    out, header, lang = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    parts = [header.read_text(encoding="utf-8").rstrip(), ""]
    for f in map(Path, sys.argv[4:]):
        parts += [f"### {f.name}", f"```{lang}", f.read_text(encoding="utf-8", errors="replace").rstrip(), "```", ""]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"{out}: {len(sys.argv) - 4} files, {out.stat().st_size} bytes")


if __name__ == "__main__":
    main()
