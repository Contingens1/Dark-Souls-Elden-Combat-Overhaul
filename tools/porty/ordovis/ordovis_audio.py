"""Build standalone frpg_c5810.{fev,fsb,itl} sound bank and wire ER -> DSR TAE 128 events for Ordovis."""
from __future__ import annotations

import collections
import json
import math
import ntpath
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

from ordovis_spec import HERE, TARGET_CHR

MANIFEST_PATH = HERE / "c5810_bank_manifest.json"
SOUND_FILES = (
    Path(f"sound/frpg_{TARGET_CHR}.fev"),
    Path(f"sound/frpg_{TARGET_CHR}.fsb"),
    Path(f"sound/frpg_{TARGET_CHR}.itl"),
)


def _ensure_wavs(root: Path, er: Path, wav_out_base: Path) -> Path:
    """Extract cs_c2500.bnk WEMs to WAVs if not already cached."""
    wav_dir = wav_out_base / "wav"
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    needed = {s["wav"] for s in manifest["slots"]}
    if wav_dir.is_dir() and all((wav_dir / w).is_file() for w in needed):
        return wav_dir

    bnk = er / "sd" / "cs_c2500.bnk"
    if not bnk.is_file():
        raise FileNotFoundError(f"Missing ER Ordovis sound bank: {bnk}")
    extractor = root / "gemini" / "pi" / "scripts" / "er_bnk_to_wav.py"
    vgmstream = root.parent / "toolsy" / "DSAS_4.9.9_HOTFIX_b" / "Res" / "vgmstream" / "vgmstream_cmd.exe"
    if not extractor.is_file() or not vgmstream.is_file():
        raise FileNotFoundError(f"Missing audio extraction tools: {extractor}; {vgmstream}")
    wav_out_base.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        [sys.executable, "-B", str(extractor), str(bnk), str(wav_out_base), "--vgmstream", str(vgmstream)],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"er_bnk_to_wav failed ({res.returncode}):\n{res.stdout}\n{res.stderr}")
    missing = [w for w in sorted(needed) if not (wav_dir / w).is_file()]
    if missing:
        raise FileNotFoundError(f"Extracted cs_c2500.bnk is missing required WAVs: {missing}")
    return wav_dir


def build_sound_bank(root: Path, er: Path, wav_cache_dir: Path, out_sound_dir: Path) -> dict:
    """Build deterministic frpg_c5810.{fev,fsb,itl} from c5810_bank_manifest.json and audit loudness."""
    snd_scripts = root / "gemini" / "c5800_snd_poc" / "scripts"
    fsb4_tool = root / "tools" / "fsb4_tool.py"
    if str(snd_scripts) not in sys.path:
        sys.path.insert(0, str(snd_scripts))
    if str(root / "tools") not in sys.path:
        sys.path.insert(0, str(root / "tools"))

    import clone_fev  # noqa: E402
    import fsb4_tool as ft  # noqa: E402

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    wav_dir = _ensure_wavs(root, er, wav_cache_dir)

    src_fev = root / manifest["src_fev"]
    src_fsb = root / manifest["src_fsb"]
    src_itl = root / manifest["src_itl"]
    for p in (src_fev, src_fsb, src_itl):
        if not p.is_file():
            raise FileNotFoundError(f"Missing donor sound file: {p}")

    out_sound_dir.mkdir(parents=True, exist_ok=True)
    dst_bank = manifest["dst_bank"]
    dst_fev = out_sound_dir / f"{dst_bank}.fev"
    dst_fsb = out_sound_dir / f"{dst_bank}.fsb"
    dst_itl = out_sound_dir / f"{dst_bank}.itl"

    clone_fev.patch_fev(
        str(src_fev), str(dst_fev),
        manifest["src_bank"], dst_bank,
        manifest["src_chr"], manifest["dst_chr"],
    )
    clone_fev.patch_itl(str(src_itl), str(dst_itl), int(manifest["dst_chr_num"]))

    slots = manifest["slots"]
    groups: dict[tuple[str, int, int, int], list[dict]] = collections.defaultdict(list)
    for slot in slots:
        key = (
            slot.get("af") or "",
            int(slot.get("channels", 1)),
            int(slot.get("rate", 44100)),
            int(slot.get("bitrate", 160)),
        )
        groups[key].append(slot)

    with tempfile.TemporaryDirectory(prefix="c5810-fsb-") as tmp:
        cur_fsb = str(src_fsb)
        for step_i, ((af, ch, rate, kbps), grp) in enumerate(groups.items(), 1):
            next_fsb = str(dst_fsb) if step_i == len(groups) else str(Path(tmp) / f"pass_{step_i}.fsb")
            cmd = [sys.executable, "-B", str(fsb4_tool), "replace", cur_fsb]
            for s in grp:
                cmd.extend([str(s["index"]), str(wav_dir / s["wav"])])
            cmd.extend(["--channels", str(ch), "--rate", str(rate), "--bitrate", str(kbps)])
            if af:
                cmd.extend(["--af", af])
            cmd.extend(["--out", next_fsb])
            r = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if r.returncode != 0:
                raise RuntimeError(f"fsb4_tool replace failed (pass {step_i}):\n{r.stdout}\n{r.stderr}")
            cur_fsb = next_fsb
        if Path(cur_fsb) != dst_fsb:
            shutil.copyfile(cur_fsb, dst_fsb)

    # Loudness audit on decoded FSB4 samples
    bank = ft.Bank(str(dst_fsb))
    exe = ft.ffmpeg_path(None)
    loudness = []
    with tempfile.TemporaryDirectory(prefix="c5810-audit-") as tmp:
        for slot in sorted(slots, key=lambda s: int(s["index"])):
            idx = int(slot["index"])
            out_wav = str(Path(tmp) / f"slot_{idx}.wav")
            ft.write_sample(bank, idx, out_wav, exe)
            with wave.open(out_wav, "rb") as w:
                ch = w.getnchannels()
                rate = w.getframerate()
                nf = w.getnframes()
                raw = w.readframes(nf)
            smp = struct.unpack(f"<{nf * ch}h", raw)
            pk = max((abs(x) for x in smp), default=0) / 32768.0
            rms = math.sqrt(sum(x * x for x in smp) / max(len(smp), 1)) / 32768.0
            pk_db = round(20 * math.log10(max(pk, 1e-9)), 2)
            rms_db = round(20 * math.log10(max(rms, 1e-9)), 2)
            if pk_db > -0.2:
                raise ValueError(f"Slot {idx} ({slot['wav']}) clips at {pk_db} dBFS")
            loudness.append({
                "index": idx, "wav": slot["wav"], "dur_s": round(nf / rate, 2) if rate else 0.0,
                "ch": ch, "rate": rate, "peak_db": pk_db, "rms_db": rms_db, "role": slot["role"],
            })

    return {
        "bank": dst_bank,
        "replaced_slots": len(slots),
        "loudness": loudness,
    }


def apply_audio_tae(anibnd_path: Path, spec) -> dict:
    """Strip legacy DSR TAE 128 placeholders and wire ER -> DSR frpg_c5810 events across all ported clips."""
    from sfbridge import load_soulsformats, net_bytes, read_binder, read_file, to_memory

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    er_to_dsr = manifest["er_to_dsr_event"]
    tae_dump = json.loads((spec.work_dir / f"er_{TARGET_CHR}_tae_dump.json").read_text(encoding="utf-8"))
    er_anims = {int(a["id"]): a for a in tae_dump["animations"]}

    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(anibnd_path))
    try:
        tentry = next(f for f in bnd.Files if ntpath.basename(str(f.Name)).lower() == f"{TARGET_CHR}.tae")
        tae = read_file(sf.TAE, tentry.Bytes)
        by_id = {int(a.ID): a for a in tae.Animations}

        def count_non_128():
            c = collections.Counter()
            for a in tae.Animations:
                for ev in a.Events:
                    if int(ev.Type) != 128:
                        c[int(ev.Type)] += 1
            return dict(c)

        before_other = count_non_128()

        anims_patched = 0
        stripped = 0
        added = 0
        throttled = 0
        unmapped = collections.Counter()
        event_dist = collections.Counter()

        # Also clean any stale template Event 128 on unported 3000..3999 slots (already cleared in finish_tae)
        for dsr_suf, target in sorted(spec.suffix_to_er.items()):
            dsr_id = int(dsr_suf)
            if dsr_id not in by_id:
                continue
            anim = by_id[dsr_id]
            old_128 = [ev for ev in anim.Events if int(ev.Type) == 128]
            for ev in old_128:
                anim.Events.Remove(ev)
            stripped += len(old_128)
            anims_patched += 1

            if target.startswith("__LAST_FRAME__:"):
                continue

            er_anim_id = int(target.split("_")[-1])
            if er_anim_id not in er_anims:
                raise ValueError(f"ER animation {er_anim_id} (for DSR {dsr_id}) missing in dump")

            evs = sorted(
                [e for e in er_anims[er_anim_id]["events"] if e["type"] in (129, 134)],
                key=lambda e: (float(e["start"]), int(e["params"]["SoundID"])),
            )
            last_time: dict[tuple[int, int], float] = {}
            for ev in evs:
                sid_str = str(int(ev["params"]["SoundID"]))
                m = er_to_dsr.get(sid_str)
                if m is None:
                    unmapped[sid_str] += 1
                    continue
                dsr_type = int(m["type"])
                dsr_sid = int(m["id"])
                min_iv = float(m.get("min_interval", 0.0))
                start_s = max(0.0, float(ev["start"]))
                key = (dsr_type, dsr_sid)
                if key in last_time and (start_s - last_time[key]) < min_iv - 1e-6:
                    throttled += 1
                    continue
                last_time[key] = start_s
                payload = struct.pack("<ii", dsr_type, dsr_sid)
                anim.Events.Add(sf.TAE.Event(start_s, round(start_s + 0.067, 4), 128, 0, net_bytes(payload), False))
                added += 1
                event_dist[f"({dsr_type},{dsr_sid})"] += 1

            ordered = sorted(anim.Events, key=lambda e: (float(e.StartTime), int(e.Type)))
            anim.Events.Clear()
            for ev in ordered:
                anim.Events.Add(ev)

        after_other = count_non_128()
        if after_other != before_other:
            raise ValueError(f"Non-128 TAE events changed during audio pass: {before_other} vs {after_other}")

        # Canonicalize TAE event-group serialization so pass1 == pass2 bit-for-bit
        canonical = read_file(sf.TAE, to_memory(tae.Write()))
        tentry.Bytes = to_memory(canonical.Write())
        staged = anibnd_path.with_suffix(".tmp")
        bnd.Write(str(staged))
    finally:
        bnd.Dispose()
    staged.replace(anibnd_path)

    return {
        "anims_patched": anims_patched,
        "stripped_old_128": stripped,
        "added_er_128": added,
        "throttled": throttled,
        "omitted_external_or_silence": dict(unmapped),
        "event_distribution": dict(sorted(event_dist.items())),
    }
