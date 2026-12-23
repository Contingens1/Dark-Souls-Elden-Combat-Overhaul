"""DS1 parry, riposte and backstab for the Kaiden port (c4050), as in Elden Ring. Same method as ordovis\\ordovis_parry.py.

ER c4050: every attack the port uses has a parry window; ThrowParam has a riposte (13405000, victim 11010) and a backstab
(11405000, victim 11000). The DS1 victim slots keep the Black Knight TAE (its throw-death moments 3.33 s / 4.67 s equal ER's);
only the moment the victim gets control back is taken from ER.

  python -B tools\\porty\\kaiden\\kaiden_parry.py     builds the test pack dist\\mods\\pary_kaiden (files_porty is only read)
"""
from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]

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


def convert_clips(anibnd: Path, out: Path, log: Path, blender: Path = BLENDER) -> Path:
    log.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(blender), "--background", "--python-exit-code", "1", "--python", str(HERE / "kaiden_parry_clips.py"), "--",
           "--anibnd", str(anibnd), "--out", str(out)]
    with log.open("wb") as stream:
        r = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT)
    if r.returncode or not (out / "manifest.json").is_file():
        raise RuntimeError(f"Blender clip conversion failed ({r.returncode}): {log}")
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


def apply_all(anibnd: Path, gameparam: Path, clip_dir: Path) -> dict:
    from ordovis_parry import apply_parry_clips, apply_parry_gameparam, apply_parry_tae

    return {"clips": apply_parry_clips(anibnd, clip_dir, PARRY_CLIPS), "windows": apply_parry_tae(anibnd, PARRY_WINDOWS),
            "victim": apply_victim_release(anibnd), "gameparam": apply_parry_gameparam(gameparam, THROW_COPIES, THROW_CHR)}


def main() -> int:
    sys.path[:0] = [str(REPO / "tools"), str(REPO / "tools/porty"), str(REPO / "tools/porty/ordovis")]
    src = REPO / "dist/mods/bossy_nightreign/files_porty"
    pack = REPO / "dist/mods/pary_kaiden"
    ani, gp = pack / "files/chr/c4050.anibnd.dcx", pack / "files/param/GameParam/GameParam.parambnd.dcx"
    for dst in (ani, gp):
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / dst.relative_to(pack / "files"), dst)
    clips = convert_clips(ani, REPO / "work/porty/cache/kaiden_parry", REPO / "work/porty/cache/kaiden_parry.log")
    print(json.dumps(apply_all(ani, gp, clips), indent=1))
    # The pack first (Mod Engine 2 takes a file from the first folder that has it), then everything normal.bat loads.
    base = (REPO / "dist/mods/bossy_nightreign/config_test_all.toml").read_text(encoding="utf-8")
    base = base[base.index("[modengine]"):].replace('path = "files', 'path = "../bossy_nightreign/files')
    first = '    { enabled = true, name = "porty_er"'
    if base.count(first) != 1:
        raise SystemExit("config_test_all.toml: porty_er line not found")
    base = base.replace(first, '    { enabled = true, name = "pary_kaiden", path = "files" },\n' + first)
    (pack / "config.toml").write_text("# Kaiden: parry, riposte, backstab (test pack) + everything from config_test_all.toml\n" + base, encoding="utf-8")
    print("wrote", pack)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
