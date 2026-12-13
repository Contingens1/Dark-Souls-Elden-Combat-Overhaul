"""
gen_jump_clip_table.py - the vertical profile of the ER jumps 900 / 901 / 902 and 906-908 for the DLL (jump_clip_table.h).

In Elden Ring the jump's height over time is the clip's root motion (checked against the ER movement recording,
work/analizy/opadanie_er/er_jump_fall_2026-12-04.txt: a short hang at the apex, then 6-7 m/s down). The DLL drives
the character's vertical speed by this table from the take-off to the end of the clip's fall (see JumpProfileVy in
er_engine.cpp); past the table a ballistic tail goes on.

- 906 stands for the locked-on run jumps back / left / right (906-908, tools/add_jump_dirs.py): same height curve.
- Reads the root motion (reference frame samples) of a00_0900-0902 and 0906 from c0000_a00_lo.anibnd.dcx through
  soulstruct-havok, at the clip's own sample rate (30 Hz).
- Finds the sample where the DLL's jump clock starts by matching the first 16 values of the table the DLL was tested
  with (kJumpClipY, 06.12; tolerance 1 mm) and refuses to write when they do not match.
- Ends each table at the last sample of the fall, before the clip brakes for its landing pose (the step where the
  downward speed drops by more than half).
- Writes y (m) and the monotone cubic (Fritsch-Carlson) slopes (m per frame), so the DLL and the offline simulation
  evaluate the same smooth curve: no overshoot at the apex and a continuous speed (the 30 Hz steps of the clip's
  per-frame speed looked jerky in the test of 30.11).

  python tools/gen_jump_clip_table.py            (writes native/er_engine/jump_clip_table.h)
  python tools/gen_jump_clip_table.py --dry-run  (prints the tables only)
"""
from __future__ import annotations

import argparse
import importlib
import ntpath
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from havokbridge import HAVOK_SRC, load_havok  # noqa: E402
from sfbridge import load_soulsformats, read_binder  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LO = ROOT / "dist" / "mods" / "c0000_er_engine" / "files" / "chr" / "c0000_a00_lo.anibnd.dcx"
OUT = ROOT / "native" / "er_engine" / "jump_clip_table.h"
ANIMS = (900, 901, 902, 906)
NAMES = {900: "sprint", 901: "standing", 902: "run", 906: "run back / left / right (906-908)"}
# kJumpClipY as tested in the game (06.12, d6c764b): the DLL clock's frame 0 is the jump start
EXPECT = {
    900: [0.000, -0.113, -0.223, -0.279, -0.294, -0.216, -0.010, 0.221, 0.456, 0.678, 0.877, 1.018, 1.099, 1.146,
          1.164, 1.164],
    901: [0.000, -0.128, -0.282, -0.338, -0.362, -0.319, -0.095, 0.230, 0.548, 0.784, 0.948, 1.033, 1.084, 1.115,
          1.129, 1.133],
    902: [0.000, -0.150, -0.286, -0.321, -0.308, -0.224, -0.012, 0.294, 0.575, 0.801, 0.967, 1.065, 1.115, 1.148,
          1.164, 1.162],
    906: [0.000, -0.150, -0.286, -0.321, -0.308, -0.224, -0.012, 0.294, 0.577, 0.808, 0.972, 1.065, 1.110, 1.132,
          1.143, 1.145],  # 2026-12-13, from the clip
}
MATCH_TOL = 0.001  # m


def fix_hk2016_hkx() -> None:
    """soulstruct-havok's types/hk2016/_hkx has no __init__.py (same workaround as tools/jump_crouch_master.py)."""
    hk2016 = importlib.import_module("soulstruct.havok.types.hk2016")
    for path in sorted((HAVOK_SRC / "soulstruct" / "havok" / "types" / "hk2016" / "_hkx").glob("*.py")):
        mod = importlib.import_module(f"{hk2016.__name__}._hkx.{path.stem}")
        if hasattr(mod, path.stem):
            setattr(hk2016, path.stem, getattr(mod, path.stem))


def root_y(anibnd: Path) -> dict[int, tuple[np.ndarray, float]]:
    """anim -> (root y per sample, sample rate in Hz)."""
    load_havok()
    fix_hk2016_hkx()
    from soulstruct.havok.fromsoft import darksouls1r as d
    load_soulsformats()  # changes the working directory: every path here is absolute
    from SoulsFormats import BND3

    work = Path(tempfile.mkdtemp(prefix="jump_table_"))
    out = {}
    for f in read_binder(BND3, str(anibnd)).Files:
        name = ntpath.basename(str(f.Name)).lower()
        anim = next((a for a in ANIMS if name == f"a00_{a:04d}.hkx"), None)
        if anim is None:
            continue
        src = work / name
        src.write_bytes(bytes(f.Bytes.ToArray()))
        c = d.AnimationHKX.from_path(src).animation_container
        rm = np.array(c.get_reference_frame_samples(), dtype=np.float64)
        dur = float(c.hkx_animation.duration)
        rate = (len(rm) - 1) / dur if dur > 0 else 30.0
        out[anim] = (rm[:, 1], rate)
    missing = [a for a in ANIMS if a not in out]
    if missing:
        raise SystemExit(f"clips not found in {anibnd}: {missing}")
    return out


def start_sample(y: np.ndarray, expect: list[float]) -> int:
    for k in range(len(y) - len(expect) + 1):
        if np.abs(y[k:k + len(expect)] - np.array(expect)).max() <= MATCH_TOL:
            return k
    raise SystemExit("the clip no longer matches the tested table kJumpClipY (1 mm): check the clip before going on")


def fall_end(y: np.ndarray) -> int:
    """Index of the last sample of the fall (before the landing brake)."""
    apex = int(np.argmax(y))
    d = np.diff(y)
    for i in range(apex + 1, len(d)):
        if d[i - 1] < -2.0 / 30.0 and d[i] > 0.5 * d[i - 1]:  # falling > 2 m/s, then the speed drops by half
            return i
    return len(y) - 1


def slopes(y: np.ndarray) -> np.ndarray:
    """Fritsch-Carlson monotone cubic slopes for unit spacing."""
    n = len(y)
    d = np.diff(y)
    m = np.zeros(n)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        m[i] = 0.0 if d[i - 1] * d[i] <= 0.0 else (d[i - 1] + d[i]) / 2.0
    for k in range(n - 1):
        if d[k] == 0.0:
            m[k] = m[k + 1] = 0.0
            continue
        a, b = m[k] / d[k], m[k + 1] / d[k]
        s = a * a + b * b
        if s > 9.0:
            t = 3.0 / np.sqrt(s)
            m[k], m[k + 1] = t * a * d[k], t * b * d[k]
    return m


def build(anibnd: Path) -> dict[int, dict]:
    tables = {}
    for anim, (y, rate) in root_y(anibnd).items():
        if abs(rate - 30.0) > 0.5:
            raise SystemExit(f"{anim}: sample rate {rate:.2f} Hz, the DLL table assumes 30 Hz")
        k = start_sample(y, EXPECT[anim])
        e = fall_end(y)
        t = y[k:e + 1]
        tables[anim] = {
            "y": t, "m": slopes(t), "start": k, "apex": int(np.argmax(t)),
            "end_vy": (t[-1] - t[-2]) * 30.0, "clip_samples": len(y),
        }
    return tables


def fmt(vals) -> str:
    out, line = [], "    "
    for v in vals:
        s = f"{v:.4f}f, "
        if len(line) + len(s) > 118:
            out.append(line.rstrip())
            line = "    "
        line += s
    out.append(line.rstrip())
    return "\n".join(out)


def write_header(tables: dict[int, dict], src: Path) -> str:
    n = max(len(t["y"]) for t in tables.values())
    lines = [
        "// Generated by tools/gen_jump_clip_table.py - do not edit by hand.",
        f"// Source: {src.name} (a00_0900-0902, 0906 root motion y, 30 Hz). Frame i = i/30 s after the jump start.",
        "// Each table runs from the jump start to the last frame of the clip's fall (before its landing brake);",
        "// kJumpProfM are the monotone cubic slopes in m per frame (evaluate with JumpProfAt in er_engine.cpp).",
        "#pragma once",
        "",
        f"constexpr int kJumpProfCount = {len(ANIMS)};",
        f"constexpr int kJumpProfMaxFrames = {n};",
    ]
    for key, label in (("y", "kJumpProfY"), ("m", "kJumpProfM")):
        lines.append(f"static const float {label}[kJumpProfCount][kJumpProfMaxFrames] = {{")
        for a in ANIMS:
            t = tables[a][key]
            vals = list(t) + [float(t[-1]) if key == "y" else 0.0] * (n - len(t))
            lines.append(f"  {{  // {a} {NAMES[a]}")
            lines.append(fmt(vals))
            lines.append("  },")
        lines.append("};")
    frames = ", ".join(str(len(tables[a]["y"])) for a in ANIMS)
    apex = ", ".join(str(tables[a]["apex"]) for a in ANIMS)
    endv = ", ".join(f"{tables[a]['end_vy']:.3f}f" for a in ANIMS)
    lines += [
        f"static const int kJumpProfFrames[kJumpProfCount] = {{{frames}}};      // frames in each table",
        f"static const int kJumpProfApexFrame[kJumpProfCount] = {{{apex}}};   // highest frame",
        f"static const float kJumpProfEndVy[kJumpProfCount] = {{{endv}}};  // m/s over the last frame",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Generate jump_clip_table.h from the ER jump clips.")
    ap.add_argument("--anibnd", type=Path, default=LO)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    anibnd, out = args.anibnd.resolve(), args.out.resolve()
    tables = build(anibnd)
    for a in ANIMS:
        t = tables[a]
        print(f"{a}: clip sample {t['start']} = jump start, {len(t['y'])} frames ({(len(t['y']) - 1) / 30:.3f} s), "
              f"apex frame {t['apex']} ({t['y'][t['apex']]:.3f} m), end y {t['y'][-1]:.3f} m, end vy {t['end_vy']:.2f} m/s "
              f"(clip {t['clip_samples']} samples)")
    text = write_header(tables, anibnd)
    if args.dry_run:
        print(text)
        return 0
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"written {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
