"""DS1 parry and riposte for the Ordovis port (c5810), as in Elden Ring: parryable attacks, ER reaction clips, no backstab.

Player-tested 2026-12-19 (docs\\TESTY_HISTORIA.md, test 23) from the sandbox built by work\\analizy\\parowanie\\paczka\\.
DS1 needs three things (docs\\baza_wiedzy\\porty.md, "Parowanie i riposta wroga w DS1"):
  1. TAE: JumpTable 5 "Parry Possible" in the attack, one frame long and ending at the hit start (vanilla BK / Silver Knight).
  2. Victim slots: 2100 parried stagger, 2510 riposte victim, 2511 riposte death.
  3. ThrowParam "Parry - PC -> X" rows with DefChrId = the character (plain and Hornet Ring).
Called by build_ordovis.py (and, with its own tables, by kaiden\\kaiden_parry.py); every step refuses to run on input that already has its change.
"""
from __future__ import annotations

import hashlib
import json
import ntpath
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent

# DS1 slot -> ER c2500 clip (ER TAE AnimFileName of 8500 / 11010 / 11011: parried stagger, riposte victim, riposte death).
PARRY_CLIPS = {2100: "a000_008500", 2510: "a000_011010", 2511: "a000_011011"}

# Starts (s) of ER flag 5 "Get-Parried Window" in the ER c2500 TAE (er_tae.py json, 2026-12-18). 3003 (shield bash) and
# 3008 (spike stomp) have none: not parryable in ER. Each start must coincide with a hit start in the port TAE.
PARRY_WINDOWS = {
    3000: (0.8,), 3001: (1.3333,), 3002: (1.0667,), 3004: (1.8,), 3005: (1.1333,), 3006: (1.2,), 3007: (0.9333,),
    3025: (2.2,), 3026: (1.2, 1.9667), 3028: (2.5667,),
}
FRAME = 1.0 / 30.0
JT5_DONOR_ANIM = 13000  # unused BK-template anim in the same TAE that carries a vanilla JT5 (parameter bytes donor)

# Vanilla Black Knight riposte rows -> c5810. No backstab rows: ER c2500 has no backstab ThrowParam row.
THROW_COPIES = {22790: 25810, 122790: 125810}
THROW_CHR = 5810


def _key(paths) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(Path(p).name.encode())
        h.update(hashlib.sha256(Path(p).read_bytes()).digest())
    return h.hexdigest()[:16]


def parry_clip_dir(blender: Path, root: Path, er_chr: Path, chrbnd: Path, anibnd: Path, log_dir: Path) -> Path:
    """Converted parry clips, cached under work\\porty\\cache\\ordovis_parry\\<key>; Blender runs only on a cache miss."""
    sources = [er_chr / f"c2500{s}.anibnd.dcx" for s in ("", "_div00", "_div01", "_div02")]
    key = _key([*sources, chrbnd, anibnd, HERE / "ordovis_parry_clips.py", Path(__file__)])
    out = root / "work" / "porty" / "cache" / "ordovis_parry" / key
    if (out / "manifest.json").is_file():
        return out
    log = log_dir / "blender_parry_clips.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(key + ".tmp")
    cmd = [str(blender), "--background", "--python-exit-code", "1", "--python", str(HERE / "ordovis_parry_clips.py"), "--",
           "--root", str(root), "--er-chr", str(er_chr), "--chrbnd", str(chrbnd), "--anibnd", str(anibnd), "--out", str(tmp)]
    with log.open("wb") as stream:
        result = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode or not (tmp / "manifest.json").is_file():
        raise RuntimeError(f"Blender parry clips failed ({result.returncode}): {log}")
    tmp.replace(out)
    return out


def _entries(bnd):
    return {ntpath.basename(str(f.Name)).lower(): f for f in bnd.Files}


def _write(bnd, path: Path):
    tmp = path.with_suffix(".tmp")
    bnd.Write(str(tmp))
    tmp.replace(path)


def apply_parry_clips(anibnd: Path, clip_dir: Path, clips=PARRY_CLIPS) -> dict:
    from sfbridge import load_soulsformats, read_binder, to_memory

    sf = load_soulsformats()
    manifest = json.loads((clip_dir / "manifest.json").read_text(encoding="utf-8"))
    bnd = read_binder(sf.BND3, str(anibnd))
    report = {}
    try:
        files = _entries(bnd)
        for slot in clips:
            entry = files.get(f"a00_{slot}.hkx")
            if entry is None:
                raise ValueError(f"Missing victim slot a00_{slot}.hkx in {anibnd}")
            data = (clip_dir / f"a00_{slot}.hkx").read_bytes()
            if hashlib.sha256(data).hexdigest() != manifest["slots"][str(slot)]["sha256"]:
                raise ValueError(f"Cached parry clip a00_{slot}.hkx does not match its manifest")
            if bytes(entry.Bytes.ToArray()) == data:
                raise ValueError(f"a00_{slot}.hkx already holds the parry clip (input built twice?)")
            entry.Bytes = to_memory(data)
            report[slot] = manifest["slots"][str(slot)]
        _write(bnd, anibnd)
    finally:
        bnd.Dispose()
    return report


def _jt(event):
    p = bytes(event.GetParameterBytes(False))
    return struct.unpack_from("<i", p)[0] if len(p) >= 4 else None


def apply_parry_tae(anibnd: Path, parry_windows=PARRY_WINDOWS) -> dict:
    from sfbridge import load_soulsformats, read_binder, read_file, to_memory

    sf = load_soulsformats()
    from System import Array, Byte

    bnd = read_binder(sf.BND3, str(anibnd))
    report = {}
    try:
        tf = next(f for f in bnd.Files if str(f.Name).lower().endswith(".tae"))
        tae = read_file(sf.TAE, tf.Bytes)
        anims = {int(a.ID): a for a in tae.Animations}
        donor = next(e for e in anims[JT5_DONOR_ANIM].Events if int(e.Type) == 0 and _jt(e) == 5)
        params = list(bytes(donor.GetParameterBytes(False)))
        for aid, starts in parry_windows.items():
            anim = anims[aid]
            if any(int(e.Type) == 0 and _jt(e) == 5 for e in anim.Events):
                raise ValueError(f"{aid}: already has JumpTable 5")
            hits = [float(e.StartTime) for e in anim.Events if int(e.Type) == 1]
            windows = []
            for s in starts:
                hit = next((h for h in hits if abs(h - s) < 0.005), None)
                if hit is None:
                    raise ValueError(f"{aid}: ER parry window at {s} s has no hit in the port TAE (hits {hits})")
                start = max(0.0, hit - FRAME)
                anim.Events.Add(sf.TAE.Event(start, hit, donor.Type, donor.Unk04, Array[Byte](params), False))
                windows.append([round(start, 3), round(hit, 3)])
            report[aid] = windows
        tf.Bytes = to_memory(tae.Write())
        _write(bnd, anibnd)
    finally:
        bnd.Dispose()
    return report


def apply_parry_gameparam(gp: Path, copies=THROW_COPIES, chr_id: int = THROW_CHR) -> dict:
    """Add the riposte (and backstab) rows; nothing else in the GameParam may change."""
    from porty_common import load_soulsformats, open_param, read_binder, row_cells, to_memory

    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(gp))
    report = {}
    try:
        before = {int(f.ID): bytes(f.Bytes.ToArray()) for f in bnd.Files}
        pf, prm = open_param(sf, bnd, "ThrowParam", "ThrowParam")
        by_id = {int(r.ID): r for r in prm.Rows}
        for src_id, new_id in copies.items():
            if new_id in by_id:
                raise ValueError(f"ThrowParam {new_id} already exists")
            row = sf.PARAM.Row(by_id[src_id])
            row.ID = new_id
            row["DefChrId"].Value = chr_id
            diff = {k: v for k, v in row_cells(row).items() if row_cells(by_id[src_id]).get(k) != v}
            if set(diff) != {"DefChrId"}:
                raise ValueError(f"ThrowParam {new_id}: unexpected changed fields {diff}")
            pos = next((i for i, x in enumerate(prm.Rows) if int(x.ID) > new_id), prm.Rows.Count)
            prm.Rows.Insert(pos, row)
            report[new_id] = f"copy of {src_id}, DefChrId {chr_id}"
        pf.Bytes = to_memory(prm.Write())
        changed = [i for i, f in ((int(f.ID), f) for f in bnd.Files) if bytes(f.Bytes.ToArray()) != before[i]]
        if changed != [int(pf.ID)]:
            raise ValueError(f"Unexpected GameParam entries changed: {changed}")
        _write(bnd, gp)
    finally:
        bnd.Dispose()
    return report
