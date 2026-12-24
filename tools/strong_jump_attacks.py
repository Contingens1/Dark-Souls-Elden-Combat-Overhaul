"""Strong jump attack = one blow, always stronger than the light one, as in Elden Ring.

Source: ER TAE a0GG 31230 / 31270 / 33230 / 33270 have one AttackBehavior in every weapon group, and ER's strong / light jump
motion values differ by x1.13-1.23. The clips made by add_jump_attacks.py inherit the events of DSR's ground attack instead:
groups 28 and 38 (two hands) had its second blow in the recovery, where the ER animation has no swing, and several weapon types
used a ground row meant for two thrusts, two cuts or a wave, so the strong jump attack was weaker than the light one.

  clips   the strong jump clips get their own judge ids (340-342), so ground attacks and light jump attacks do not change;
          groups 28 and 38 keep only the first blow, cut to the length of ER's; its swing sound, knockback event and blade trail
          follow.
  param   rows for these judge ids: a weapon keeps the damage row of its own ground attack if that is one blow, the others take
          a one-blow row of their type that DS1 already has (SOURCE). No new damage values.

Every GameParam that is loaded together with the clips needs the rows (without them the strong jump attack has no damage row):
the main mod's one, and those built from it (boss_gameparam.py -> porty\\build_porty_all.py -> build_release.ps1).

Order: param  after port_er_lockcam.py, before boss_gameparam.py;
       clips  after add_jump_attacks.py, extend_jump_swing.py and jump_foot_ik.py, before jump_hit_parts.py.
Both steps can be repeated on their own output.

  python -B tools\\strong_jump_attacks.py param [GameParam.parambnd.dcx ...]     default: the main mod's file, written in place
  python -B tools\\strong_jump_attacks.py clips [--anibnd <c0000.anibnd.dcx>]
  python -B tools\\strong_jump_attacks.py check [GameParam.parambnd.dcx ...]     clips and rows match; writes nothing
"""
from __future__ import annotations

import argparse
import ntpath
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/porty"))
from porty_common import load_soulsformats, open_param, read_binder, to_memory  # noqa: E402
from sfbridge import net_bytes, read_file  # noqa: E402

FILES = ROOT / "dist/mods/c0000_er_engine/files"
ANIBND = FILES / "chr/c0000.anibnd.dcx"
PARAM = FILES / "param/GameParam/GameParam.parambnd.dcx"

JUDGE = {100: 340, 300: 341, 301: 342}  # one hand; two hands; two hands, second part (0 % rows of great hammers and axes stay)
GROUPS = (20, 23, 25, 26, 27, 28, 30, 32, 36, 38)
CLIPS = (3710, 3711, 4710, 4711)
# end of ER's blow in seconds, for the clips that had two blows
ONE_BLOW = {(28, 3710): .60, (28, 3711): .60, (28, 4710): .60, (28, 4711): .60, (38, 4710): .70, (38, 4711): .67}
# judge id: {behavior variation of the weapon: variation of the same weapon type whose row is one blow}
SOURCE = {
    100: {2002: 2000, 2003: 2000, 2703: 2700, 2704: 2700, 3602: 3600, 2504: 2500, 3002: 3000, 3603: 3600,
          2800: 2801, 2802: 2801, 2803: 2801},
    300: {2003: 2000, 2703: 2700, 2704: 2700, 2305: 2300, 2504: 2500, 2601: 2600, 3201: 3200,
          2800: 2801, 2802: 2801, 2803: 2801, 3800: 5000, 3801: 5000, 3802: 5000},
}
PLAYER = 100000000  # BehaviorParam_PC id = PLAYER + variation * 1000 + judge id
BLOW, SOUND, TRAIL, KNOCKBACK = 1, 128, 118, 226  # TAE event types


def row_cells(row) -> tuple:
    return tuple(str(c.Value) for c in row.Cells)


def wanted_rows(rows: dict) -> dict:
    """new row id -> the existing row it copies"""
    out = {}
    for rid, row in rows.items():
        variation, judge = (rid - PLAYER) // 1000, rid % 1000
        if rid < PLAYER or judge not in JUDGE:
            continue
        source = SOURCE.get(judge, {}).get(variation)
        out[rid - judge + JUDGE[judge]] = rows[PLAYER + source * 1000 + judge] if source else row
    return out


def param(sf, path: Path, write: bool) -> bool:
    bnd = read_binder(sf.BND3, str(path))
    f, p = open_param(sf, bnd, "BehaviorParam_PC", "BehaviorParam")
    rows = {int(r.ID): r for r in p.Rows}
    want = wanted_rows(rows)
    ok = all(i in rows and row_cells(rows[i]) == row_cells(src) for i, src in want.items())
    print(f"{path}: {len(want)} rows " + ("present" if ok else "to write" if write else "MISSING or different"))
    if write and not ok:
        keep = [(i, r, False) for i, r in rows.items() if i not in want]
        p.Rows.Clear()
        for i, r, copy in sorted(keep + [(i, r, True) for i, r in want.items()], key=lambda t: t[0]):
            if copy:
                r = sf.PARAM.Row(r)
                r.ID = i
            p.Rows.Add(r)
        f.Bytes = to_memory(p.Write())
        tmp = path.with_name(path.name + ".tmp")
        bnd.Write(str(tmp))
        bnd.Dispose()
        tmp.replace(path)
        return param(sf, path, False)
    bnd.Dispose()
    return ok


def raw(e) -> bytes:
    return bytes(e.GetParameterBytes(False))


def i32(e, slot: int) -> int:
    return struct.unpack_from("<i", raw(e), 4 * slot)[0]


def one_blow(anim, end: float, label: str) -> None:
    """keeps the first of the two blows of the ground attack"""
    blows = sorted((e for e in anim.Events if int(e.Type) == BLOW), key=lambda e: float(e.StartTime))
    if len(blows) == 1:
        return
    if len(blows) != 2:
        raise SystemExit(f"{label}: {len(blows)} blows, expected 2")
    first, second = blows
    late = float(first.StartTime) + .3
    drop = [second] + [e for e in anim.Events if int(e.Type) == SOUND and i32(e, 0) == 1
                       and float(e.StartTime) > float(first.EndTime) and float(e.StartTime) > late]
    for e in drop:
        anim.Events.Remove(e)
    first.EndTime = min(float(first.EndTime), end)
    for e in anim.Events:
        if int(e.Type) == KNOCKBACK:
            e.StartTime, e.EndTime = float(first.StartTime), float(first.EndTime) + .03
        if int(e.Type) == TRAIL:
            e.EndTime = float(first.EndTime) + .03
    print(f"  {label}: one blow {float(first.StartTime):.2f}-{float(first.EndTime):.2f} s, removed "
          + ", ".join(f"type {int(e.Type)} at {float(e.StartTime):.2f}" for e in drop))


def clips(sf, path: Path, write: bool) -> bool:
    from SoulsFormats import TAE
    bnd = read_binder(sf.BND3, str(path))
    moved = done = 0
    for f in bnd.Files:
        name = ntpath.basename(str(f.Name)).lower()
        if not (name.endswith(".tae") and name[1:-4].isdigit() and int(name[1:-4]) in GROUPS):
            continue
        group, tae, changed = int(name[1:-4]), read_file(TAE, f.Bytes), 0
        for anim in tae.Animations:
            clip = int(anim.ID)
            if clip not in CLIPS:
                continue
            if write and (group, clip) in ONE_BLOW:
                one_blow(anim, ONE_BLOW[group, clip], f"a{group}_{clip}")
            for e in anim.Events:
                if int(e.Type) != BLOW:
                    continue
                judge = i32(e, 2)
                if judge in JUDGE.values():
                    done += 1
                elif judge in JUDGE:
                    data = bytearray(raw(e))
                    struct.pack_into("<i", data, 8, JUDGE[judge])
                    e.SetParameterBytes(False, net_bytes(bytes(data)))
                    changed += 1
        if changed and write:
            f.Bytes = to_memory(tae.Write())
        moved += changed
    print(f"{path}: {done} blows already on judge ids 340-342, {moved} " + ("moved" if write else "still on the ground attack's"))
    if write and moved:
        tmp = path.with_name(path.name + ".tmp")
        bnd.Write(str(tmp))
        bnd.Dispose()
        tmp.replace(path)
        return clips(sf, path, False)
    bnd.Dispose()
    return bool(done) and not moved


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("param", "clips", "check"))
    ap.add_argument("param", nargs="*", type=Path, default=[PARAM])
    ap.add_argument("--anibnd", type=Path, default=ANIBND)
    a = ap.parse_args()
    params, anibnd = [p.resolve() for p in a.param], a.anibnd.resolve()  # loading SoulsFormats changes the working folder
    sf = load_soulsformats(None)
    ok = True
    if a.step != "clips":
        ok &= all([param(sf, p, a.step == "param") for p in params])
    if a.step != "param":
        ok &= clips(sf, anibnd, a.step == "clips")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
