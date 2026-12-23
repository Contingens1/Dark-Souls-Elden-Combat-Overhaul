"""DS1 parry, riposte and backstab for the Kaiden port (c4050), as in Elden Ring. Same method as ordovis\\ordovis_parry.py.

ER c4050: every attack the port uses has a parry window; ThrowParam has a riposte (13405000, victim 11010) and a backstab
(11405000, victim 11000). The DS1 victim slots keep the Black Knight TAE (its throw-death moments 3.33 s / 4.67 s equal ER's);
only the moment the victim gets control back is taken from ER.

Used by build_kaiden_stage.py (anibnd) and apply_kaiden_gameparam.py (ThrowParam); no command line of its own.
"""
from __future__ import annotations

import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ER_CHR = Path(r"C:\Users\nemos\workspace\nuxe\chr")  # unpacked ER, as NUXE_CHR of build_c4050_binders.py
sys.path[:0] = [str(REPO / "tools"), str(REPO / "tools/porty"), str(REPO / "tools/porty/ordovis")]

# DS1 slot -> ER c4050 clip: parried stagger, backstab victim / death, riposte victim / death (ER TAE 8500, 11000, 11001, 11010, 11011).
PARRY_CLIPS = {2100: "a000_008500", 2500: "a000_011000", 2501: "a000_011001", 2510: "a000_011010", 2511: "a000_011011"}

# Starts (s) of ER flag 5 "Get-Parried Window" (work\insepulti\out\c4050_tae.json); each one is a hit start in the port TAE.
PARRY_WINDOWS = {
    3000: (0.7333,), 3001: (0.6,), 3002: (0.9,), 3003: (0.8,), 3004: (1.2667,), 3005: (1.0333,), 3006: (1.2, 1.9, 2.6333),
    3008: (1.2667,), 3010: (0.5, 1.2), 3013: (0.3667,), 3015: (1.3,),
}

# The victim's AI may act again (JT 23 / 78 / 79) and its throw invincibility (JT 67) ends: ER TAE 11000 / 11010.
VICTIM_RELEASE = {2500: 4.8333, 2510: 5.6667}

# Vanilla Black Knight rows -> c4050: backstab, riposte, and both again for the Hornet Ring.
THROW_COPIES = {12790: 14050, 22790: 24050, 112790: 114050, 122790: 124050}
THROW_CHR = 4050

BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")


def parry_clip_dir(anibnd: Path, blender: Path = BLENDER) -> Path:
    """Converted parry clips, cached under work\\porty\\cache\\kaiden_parry\\<key>; Blender runs only on a cache miss."""
    from ordovis_parry import _key

    key = _key([*(ER_CHR / f"c4050{s}.anibnd.dcx" for s in ("", "_div00", "_div01")), anibnd, HERE / "kaiden_parry_clips.py", Path(__file__)])
    out = REPO / "work" / "porty" / "cache" / "kaiden_parry" / key
    if (out / "manifest.json").is_file():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    log, tmp = out.with_name(key + ".log"), out.with_name(key + ".tmp")
    cmd = [str(blender), "--background", "--python-exit-code", "1", "--python", str(HERE / "kaiden_parry_clips.py"), "--",
           "--anibnd", str(anibnd), "--out", str(tmp)]
    with log.open("wb") as stream:
        r = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT)
    if r.returncode or not (tmp / "manifest.json").is_file():
        raise RuntimeError(f"Blender clip conversion failed ({r.returncode}): {log}")
    tmp.replace(out)
    return out


def apply_victim_release(anibnd: Path) -> dict:
    """Move the end of the victim's throw state in 2500 / 2510 to the ER times."""
    from sfbridge import load_soulsformats, read_binder, read_file, to_memory

    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(anibnd))
    report = {}
    try:
        tf = next(f for f in bnd.Files if str(f.Name).lower().endswith(".tae"))
        tae = read_file(sf.TAE, tf.Bytes)
        for a in tae.Animations:
            release = VICTIM_RELEASE.get(int(a.ID))
            if release is None:
                continue
            done = {}
            for e in a.Events:
                p = bytes(e.GetParameterBytes(False))
                jt = struct.unpack_from("<i", p)[0] if int(e.Type) == 0 and len(p) >= 4 else None
                if jt in (23, 78, 79):
                    done[jt] = round(float(e.StartTime), 3)
                    e.StartTime = release
                elif jt == 67:
                    done[jt] = round(float(e.EndTime), 3)
                    e.EndTime = release
            if set(done) != {23, 67, 78, 79}:
                raise ValueError(f"{int(a.ID)}: expected JT 23/67/78/79, found {done}")
            report[int(a.ID)] = {"release": release, "before": done}
        if set(report) != set(VICTIM_RELEASE):
            raise ValueError(f"Victim slots missing: {report}")
        tf.Bytes = to_memory(tae.Write())
        tmp = anibnd.with_suffix(".tmp")
        bnd.Write(str(tmp))
        tmp.replace(anibnd)
    finally:
        bnd.Dispose()
    return report


def apply_parry_anibnd(anibnd: Path) -> dict:
    """Clips, parry windows and victim release on a c4050.anibnd.dcx without them (build_kaiden_stage.py)."""
    from ordovis_parry import apply_parry_clips, apply_parry_tae

    clip_dir = parry_clip_dir(anibnd)
    return {"clips": apply_parry_clips(anibnd, clip_dir, PARRY_CLIPS), "windows": apply_parry_tae(anibnd, PARRY_WINDOWS),
            "victim": apply_victim_release(anibnd)}


def apply_throw_rows(gameparam: Path) -> dict:
    """Riposte and backstab rows on a GameParam without them (apply_kaiden_gameparam.py)."""
    from ordovis_parry import apply_parry_gameparam

    return apply_parry_gameparam(gameparam, THROW_COPIES, THROW_CHR)
