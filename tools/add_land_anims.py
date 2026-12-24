"""
add_land_anims.py - Elden Ring landings after a jump as new DSR animations, and the ER flight loop as the fall pose.

  904 <- a000_202115 Jump_Land_To_Run          (landing into a run)
  905 <- a000_202125 Jump_Land_To_Dash_Light   (landing into a sprint)
  909 <- a000_202100 Jump_Land_N_NormalHeight  (standing landing, since 2026-12-19)
  910 <- a000_202110 Jump_Land_F_NormalHeight  (run jump, stick let go or walking, since 2026-12-22)
  a00_1550.hkx <- a000_202040 Jump_Loop       (--fall-loop, OFF since 2026-12-19: tools/split_fall_loop.py puts the
                                                loop under 1551 and the DLL plays it only after its own jump; old note:
                                                the game's "fall after a jump" pose, shown
                                                after the DLL ends the jump clip; DSR's own pose made the arms and
                                                legs jump at longer falls, player test 2026-11-15)

TAE events of 904/905: a clone of 1790 (DSR landing after a jump) without roll invincibility (JT8) and turn lock
(JT7); the cancel windows are moved to the ER times. er_engine.dll plays them on layer 7 after a touchdown from a run
or sprint jump ([Jump] LandToRun), while the game's state machine is already in the move state, so the windows only
matter for the engine-side jump tables. 1790 itself is not changed (the 2026-11-1x version of this tool rewrote it).

Landing effects (player test 2026-11-16: "a dust effect with a sound, since 0.5.3"): the clone also carried 1790's
landing dust (foot effect 40 / 34) and landing sounds (floor 3001, SFX 7701, armour 6256), which fired right at the
touchdown (904 starts at 0.15 s, 905 at 0.30 s); they are dropped, ordinary run steps stay. The jump clips 900-902 keep
the DS1 landing events from ~0.65 s (foot dust and the landing sound at 0.67 s, dust 40 at 0.87 s); since 0.5.3 the DLL
plays the ER jump clip to its end (0.74-0.84 s) instead of cutting it at 0.66 s, so those fired at the touchdown too.
They are dropped from the jump clips (the ER clip has no landing; 904/905 or the game's landing follow).

Start trim (2026-12-10, Gemini patch review topic 4 + work/analizy/ladowanie/root_motion.py): the DLL used to start
904 / 905 at 0.35 s of the clip (layer record +0x5C, [Jump] LandRunStart / LandDashStart). Both ER clips start in a deep
crouch at low speed (905: 1.8 m/s rising to 6.4 at 0.37 s; 904: 5.2 -> 3.3 -> 4.8); the skipped 1.2 / 1.5 m of root
motion came out in the first ~80 ms of the blend (log 15.11: 905 up to 51 m/s, ~1 m slide), which [Jump]
LandRunRootHold has been covering. The clips are now cut at the first frame at or after LAND_TRIM_S (0.367 s), the root
motion rebased to 0 there, and the TAE events shifted by the same time (start clamped to 0, events over before it
dropped), so with LandRunStart / LandDashStart = 0 the landing looks and times as before without the skipped start.
Re-encoding goes through soulstruct-havok's spline compressor (as the boss ports): median bone rotation change 0.06
deg, worst 4.6 deg on skirt / dummy bones. --no-trim keeps the whole clips.

Run tools/extend_land_anims.py afterwards (and after add_jump_dirs.py): it lengthens 904 / 916-918 (W-143).

Works on mod files only. Default target: the main mod's files (dist/mods/c0000_er_engine/files/chr); a
file missing there (c0000_a00_lo) is taken from the main mod (dist/mods/c0000_er_engine/files/chr). Re-running
replaces the entries it added.

Usage (CMD, from ds1-elden-port):
    python tools\\add_land_anims.py [--chr <dir>] [--no-fall-loop] [--no-trim]
"""
from __future__ import annotations

import argparse
import math
import ntpath
import struct
import sys
import tempfile
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfbridge import load_soulsformats, read_binder, read_file, to_memory  # noqa: E402
from havokbridge import load_havok  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MAIN_CHR = ROOT / "dist/mods/c0000_er_engine/files/chr"
NIGHT_CHR = ROOT / "dist/mods/c0000_er_engine/files/chr"
REPO = Path(r"C:\Users\nemos\workspace\toolsy\Player Animations Repository"
            r"\(ER) c0000 Tarnished_c0000 Chosen Undead-748-ER-1-001-1723291686"
            r"\Base Game\2016 (DSR)\a000 - Base Movement")
NEW = {904: "a000_202115.hkx", 905: "a000_202125.hkx", 909: "a000_202100.hkx", 910: "a000_202110.hkx"}
# 909 = Jump_Land_N_NormalHeight (2026-12-19, W-111): the standing landing after a jump. Without it a standing jump
# (901, or a run jump whose stick was let go) touched down with no landing clip at all - the ER jump clip ends in the
# air, the game plays nothing under its 3.5 m light-landing height, so the legs went from the flight pose to the idle
# stance in two frames (frame-stepped in game). ER's own cancel windows: movement 0.167 s, dodge 0.133 s, RH 0.033 s
# (c0000 TAE 202100, work/insepulti/out/c0000_tae.json) = ER_CANCEL below. Not trimmed: it starts at the touchdown.
# 910 = Jump_Land_F_NormalHeight_Front (2026-12-22, W-125): ER plays it after a run jump when the stick asks for less than
# a run (walking, or let go). Its root motion runs out from 2.0 to 0.5 m/s; with 909 (no root motion) the character
# stopped dead. Movement cancel 0.233 s.
TRIM = {904, 905}
FALL_LOOP = ("a00_1550.hkx", "a000_202040.hkx")
SOURCE = 1790
ER_CANCEL = {4: 0.03, 16: 0.13, 22: 0.13, 26: 0.13, 29: 0.13, 31: 0.13, 11: 0.17, 32: 0.03}
ER_CANCEL_ID = {910: {11: 0.23}}  # differences of a single clip
DROP = {7, 8}  # turn lock, roll invincibility
FOOT_FX, SOUND = 112, 128              # TAE types: floor effect on a foot dummy poly (3000 / 3200), sound (type, id)
LANDING_DUST = {40, 34}                # foot effect variants of a landing (run steps are 5 / 6)
LANDING_SOUNDS = {(8, 3001), (5, 7701), (9, 6256)}
JUMP_ANIMS = (900, 901, 902)
JUMP_FX_FROM = 0.65                    # s: the DS1 landing part of the jump clips (0.5.2 cut the clip at 0.66 s)
# Run steps of the landings into a run (W-125, player test 2026-12-22: "one step is silent"). 904 / 905 / 916-918 carried
# only 1790's foot dust at its own times and no step sound at all, so the step ~0.17 s after the touchdown was mute.
# Each step is the game's own step (floor effect + sound) of the locomotion clip that takes over, at the time where
# the landing's legs are in the same stride phase (foot crossings: work/analizy/poza_kosci/loco_phase.py; same map as
# kLandStride / kLocoStride in er_engine.cpp), up to the hand-over (0.45 / 0.5 s); the next step is the locomotion's.
# {landing: (locomotion clip, [(step sound start in it, time in the landing)])}. ER 202125: steps 0.033 / 0.2 s.
LAND_STEPS = {904: (500, [(0.233, 0.176)]), 905: (510, [(0.167, 0.020), (0.467, 0.285)]),
              916: (501, [(0.233, 0.150)]), 917: (502, [(0.200, 0.109)]), 918: (503, [(0.200, 0.147)])}
STEP_REACH = 0.12                      # s: effects this close to the step sound belong to the step
TOUCH_FX_AT = 0.033                    # s: foot effects of the touchdown, both feet (ER 202115-202118, 202125)
LAND_TRIM_S = 0.35                     # s: the old DLL start time of 904 / 905 (LandRunStart / LandDashStart, 16.11)


def trim_hkx(data: bytes, cut_s: float) -> tuple[bytes, float]:
    """Cut an animation at the first frame at or after cut_s, rebase its root motion there. Returns (bytes, cut time)."""
    import numpy as np
    load_havok()
    import logging
    logging.disable(logging.CRITICAL)
    import soulstruct.havok.types.hk2016 as h16
    for nm in dir(h16):  # hk2016 tagfiles list hkxMesh* types, exposed as submodules instead of the classes
        v = getattr(h16, nm)
        if nm.startswith("hk") and isinstance(v, types.ModuleType) and hasattr(v, nm):
            setattr(h16, nm, getattr(v, nm))
    from soulstruct.havok.fromsoft import darksouls1r as d
    tmp = Path(tempfile.mkdtemp(prefix="land_trim_"))
    src, dst = tmp / "src.hkx", tmp / "dst.hkx"
    src.write_bytes(data)
    ac = d.AnimationHKX.from_path(src).animation_container
    c = ac.to_interleaved_container() if ac.is_spline else ac
    frames = c.interleaved_data
    n = len(frames)
    dt = float(ac.hkx_animation.duration) / (n - 1)
    k = int(math.ceil(cut_s / dt - 1e-6))
    rm = np.array(ac.get_reference_frame_samples(), dtype=np.float64)
    if len(rm) != n or np.abs(rm[:, 3]).max() > 1e-4:
        raise SystemExit("trim: root motion samples do not match the frames or the clip turns; not rebased")
    rm = rm[k:].copy()
    rm[:, :3] -= rm[0, :3]
    tracks = list(ac.hkx_binding.transformTrackToBoneIndices)
    names = [str(t.trackName) for t in ac.hkx_animation.annotationTracks] if ac.hkx_animation.annotationTracks else []
    out = d.AnimationHKX.from_minimal_data_interleaved(
        frames[k:], tracks, root_motion_array=rm.astype(np.float32),
        original_skeleton_name=str(ac.hkx_binding.originalSkeletonName), frame_rate=1.0 / dt,
        track_names=names if len(names) == len(tracks) else ())
    if ac.is_spline:
        out = out.to_spline_hkx()
    out.write(dst)
    return dst.read_bytes(), k * dt


def shifted_events(events, cut: float, TAE):
    """TAE events moved `cut` s earlier: start clamped to 0, events that ended before the cut dropped."""
    out = []
    for e in events:
        end = e.EndTime - cut
        if end <= 0.0:
            continue
        out.append(TAE.Event(max(0.0, e.StartTime - cut), end, e.Type, e.Unk04, e.GetParameterBytes(False), False))
    return out


def jt(e):
    p = bytes(e.GetParameterBytes(False))
    return struct.unpack_from("<i", p)[0] if int(e.Type) == 0 and len(p) >= 4 else None


def ints2(e):
    p = bytes(e.GetParameterBytes(False))
    return struct.unpack_from("<2i", p) if len(p) >= 8 else (None, None)


def landing_fx(e) -> bool:
    t, (a, b) = int(e.Type), ints2(e)
    return (t == FOOT_FX and b in LANDING_DUST) or (t == SOUND and (a, b) in LANDING_SOUNDS)


def set_land_steps(anim, by_id, TAE):
    """Replace the foot effects and sounds of a landing into a run by the touchdown dust and the run's own steps."""
    loco_id, steps = LAND_STEPS[int(anim.ID)]
    fx = [e for e in by_id[loco_id].Events if int(e.Type) in (FOOT_FX, SOUND)]
    for e in [e for e in anim.Events if int(e.Type) in (FOOT_FX, SOUND)]:
        anim.Events.Remove(e)

    def add(e, start, length):
        start = max(0.0, start)
        anim.Events.Add(TAE.Event(start, start + length, e.Type, e.Unk04, e.GetParameterBytes(False), False))

    seen = set()
    for e in fx:  # touchdown: each effect of either foot once
        if int(e.Type) == FOOT_FX and ints2(e) not in seen:
            seen.add(ints2(e))
            add(e, TOUCH_FX_AT, 0.033)
    for at, to in steps:
        group = [e for e in fx if abs(e.StartTime - at) <= STEP_REACH]
        if not any(int(e.Type) == SOUND and ints2(e) == (8, 2001) for e in group):
            raise SystemExit(f"{loco_id}: no step sound at {at} s")
        for e in group:
            add(e, e.StartTime - at + to, e.EndTime - e.StartTime)


def er_events(src, TAE, cancel=ER_CANCEL):
    out = []
    for e in src.Events:
        j = jt(e)
        if j in DROP or landing_fx(e):
            continue
        start = cancel.get(j, e.StartTime)
        out.append(TAE.Event(start, e.EndTime, e.Type, e.Unk04, e.GetParameterBytes(False), False))
    return out


def source_path(chr_dir: Path, name: str) -> Path:
    p = chr_dir / name
    return p if p.exists() else MAIN_CHR / name


def write_binder(binder, path: Path):
    tmp = path.with_suffix(".tmp")
    binder.Write(str(tmp))
    binder.Dispose()
    tmp.replace(path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chr", type=Path, default=NIGHT_CHR, help="target chr folder (mod files)")
    # 2026-12-19 (W-111): the ER loop lives under its own ID 1551 (tools/split_fall_loop.py); 1550 stays the game's.
    ap.add_argument("--fall-loop", action="store_true", help="old behaviour: ER loop into a00_1550 (foot pop at drops)")
    ap.add_argument("--no-fall-loop", action="store_true", help="ignored, the default since 2026-12-19")
    ap.add_argument("--no-trim", action="store_true", help="keep the whole 904 / 905 clips (DLL start 0.35 s)")
    args = ap.parse_args(argv)
    chr_dir: Path = args.chr
    chr_dir.mkdir(parents=True, exist_ok=True)
    load_soulsformats()
    from SoulsFormats import BND3, TAE, BinderFile
    from System import Array, Byte

    # HKX data of 904 / 905 first: the TAE events follow the cut
    hkx_data: dict[int, bytes] = {}
    cut: dict[int, float] = {}
    for new_id, hkx in NEW.items():
        data = (REPO / hkx).read_bytes()
        cut[new_id] = 0.0
        if not args.no_trim and new_id in TRIM:
            data, cut[new_id] = trim_hkx(data, LAND_TRIM_S)
        hkx_data[new_id] = data

    # TAE (c0000.anibnd, a00.tae): 904/905 = clone of 1790 with ER windows
    ani = read_binder(BND3, str(source_path(chr_dir, "c0000.anibnd.dcx")))
    tf = next(f for f in ani.Files if ntpath.basename(f.Name).lower() == "a00.tae")
    tae = read_file(TAE, tf.Bytes)
    src = next(a for a in tae.Animations if int(a.ID) == SOURCE)
    for a in [a for a in tae.Animations if int(a.ID) in NEW]:
        tae.Animations.Remove(a)
    for new_id in NEW:
        clone = TAE.Animation(new_id, src.AnimFileReference, src.Unknown1, src.Unknown2, f"a00_{new_id:04d}.HKXwin")
        events = er_events(src, TAE, {**ER_CANCEL, **ER_CANCEL_ID.get(new_id, {})})
        if cut[new_id] > 0.0:
            events = shifted_events(events, cut[new_id], TAE)
        for e in events:
            clone.Events.Add(e)
        if new_id in LAND_STEPS:
            set_land_steps(clone, {int(a.ID): a for a in tae.Animations}, TAE)
        tae.Animations.Add(clone)
    dropped = 0
    for a in [a for a in tae.Animations if int(a.ID) in JUMP_ANIMS]:
        for e in [e for e in a.Events if int(e.Type) in (FOOT_FX, SOUND) and e.StartTime >= JUMP_FX_FROM - 1e-4]:
            a.Events.Remove(e)
            dropped += 1
    anims = sorted(list(tae.Animations), key=lambda a: a.ID)
    tae.Animations.Clear()
    for a in anims:
        tae.Animations.Add(a)
    tf.Bytes = to_memory(tae.Write())
    write_binder(ani, chr_dir / "c0000.anibnd.dcx")
    print(f"  TAE: {sorted(NEW)} = clone of {SOURCE} without JT{sorted(DROP)} and landing dust / sounds, ER cancel windows"
          + (f", shifted by the cut {cut}" if any(cut.values()) else ""))
    print(f"  TAE: {JUMP_ANIMS} - {dropped} landing effect / sound events from {JUMP_FX_FROM} s removed")

    # HKX (c0000_a00_lo.anibnd)
    lo = read_binder(BND3, str(source_path(chr_dir, "c0000_a00_lo.anibnd.dcx")))
    ref = next(f for f in lo.Files if ntpath.basename(f.Name).lower() == "a00_0900.hkx")
    id_base = int(ref.ID) - 900  # entry ID = animation ID (otherwise T-pose)
    for f in [f for f in lo.Files if int(f.ID) - id_base in NEW]:
        lo.Files.Remove(f)
    for new_id, hkx in NEW.items():
        data = hkx_data[new_id]
        name = ntpath.join(ntpath.dirname(ref.Name), f"a00_{new_id:04d}.hkx")
        lo.Files.Add(BinderFile(ref.Flags, id_base + new_id, name, to_memory(Array[Byte](list(data)))))
        print(f"  {new_id} <- {hkx} ({len(data)} B" + (f", cut at {cut[new_id]:.3f} s)" if cut[new_id] else ")"))
    if args.fall_loop:
        target, hkx = FALL_LOOP
        f = next(f for f in lo.Files if ntpath.basename(f.Name).lower() == target)
        data = (REPO / hkx).read_bytes()
        f.Bytes = to_memory(Array[Byte](list(data)))
        print(f"  {target} <- {hkx} ({len(data)} B)")
    files = sorted(list(lo.Files), key=lambda f: int(f.ID))
    lo.Files.Clear()
    for f in files:
        lo.Files.Add(f)
    write_binder(lo, chr_dir / "c0000_a00_lo.anibnd.dcx")
    print(f"OK -> {chr_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
