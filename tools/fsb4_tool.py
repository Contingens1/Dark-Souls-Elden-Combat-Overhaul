"""FSB4 (FMOD Ex) sound bank tool for Dark Souls Remastered banks (sound/*.fsb).

DSR banks store every sample as CBR MP3 (MPEG-1/2 Layer III), each MPEG frame
zero-padded to 4 bytes (bank flag 0x40, MPEG_PADDED4) and each sample's data
zero-padded to 32 bytes. See tools/README_fsb4_tool.md.

Commands:
  list    <fsb>                                   table of samples
  extract <fsb> <name|index> <out.mp3|out.wav>    .mp3 = raw frames (no ffmpeg), other = decode via ffmpeg
  dump    <fsb> <dir> [--wav]                     extract every sample
  replace <fsb> <name|index> <in> [<name|index> <in> ...] --out <new.fsb>
          <in> is any audio ffmpeg reads (wav, flac, ogg, mp3...). A CBR Layer III .mp3
          with a supported rate is packed as is (no re-encode) unless --reencode.
          Options: --rate, --channels, --bitrate, --af (ffmpeg audio filter).
  diff    <a.fsb> <b.fsb>                         per-sample differences
  events  <file.fev|sound dir> [--grep regex]     which samples each game sound event plays
          (event names = sound IDs from TAE/params, e.g. c000000056; heuristic .fev reader)
  anim-sounds <anibnd> [--anim 3000,3001] [--grep regex]
          sound events (TAE type 128) of animations, resolved to FMOD events and samples
          (needs SoulsFormats via tools/sfbridge.py)

Needs only the standard library; ffmpeg (with libmp3lame) is used for encoding and
for WAV output. Set FFMPEG or --ffmpeg if it is not on PATH.
"""

from __future__ import annotations

import argparse
import bisect
import glob
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HDR_SIZE = 0x30
BASIC_SHDR = 0x50
BANK_MPEG_PADDED = 0x20
BANK_MPEG_PADDED4 = 0x40

M_MONO = 0x20
M_STEREO = 0x40
M_PCM_OR_MPEG = 0x200  # FSOUND_MPEG
M_IMAADPCM = 0x400000
M_XMA = 0x1000000
M_GCADPCM = 0x2000000
M_OGG_CELT = 0x8000000
M_MULTICHANNEL = 0x4000000
M_MPEG_L3 = 0x10000000
M_MPEG_L2 = 0x40000

MP3_BITRATES = {1: [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320],
                2: [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]}
MP3_RATES = {1: [44100, 48000, 32000], 2: [22050, 24000, 16000]}


# ---------------------------------------------------------------- bank model

class Sample:
    """One FSB4 sample: raw header bytes plus the data blob (padding included)."""

    def __init__(self, hdr: bytes, data: bytes):
        self.hdr = bytearray(hdr)
        self.data = data

    @property
    def name(self) -> str:
        return bytes(self.hdr[2:32]).split(b"\0")[0].decode("latin-1")

    def _u32(self, off: int) -> int:
        return struct.unpack_from("<I", self.hdr, off)[0]

    length = property(lambda s: s._u32(32))
    csize = property(lambda s: s._u32(36))
    loop_start = property(lambda s: s._u32(40))
    loop_end = property(lambda s: s._u32(44))
    mode = property(lambda s: s._u32(48))
    freq = property(lambda s: s._u32(52))
    channels = property(lambda s: struct.unpack_from("<H", s.hdr, 62)[0])

    @property
    def codec(self) -> str:
        m = self.mode
        if m & M_MULTICHANNEL:
            return "mp3-multi"  # interleaved multi-stream MP3 (frpg_xm*.fsb music); not handled
        if m & M_MPEG_L3 or m & M_PCM_OR_MPEG:
            return "mp3"
        for bit, name in ((M_IMAADPCM, "imaadpcm"), (M_XMA, "xma"), (M_GCADPCM, "gcadpcm"),
                          (M_OGG_CELT, "ogg/celt")):
            if m & bit:
                return name
        return "pcm"

    def seconds(self) -> float:
        return self.length / self.freq if self.freq else 0.0


class Bank:
    def __init__(self, path: str):
        d = open(path, "rb").read()
        if d[:4] != b"FSB4":
            sys.exit(f"{path}: not an FSB4 bank (magic {d[:4]!r})")
        n, shdr_total, data_total, self.version, self.flags = struct.unpack_from("<IIIII", d, 4)
        self.head = d[:HDR_SIZE]
        self.samples: list[Sample] = []
        off, doff = HDR_SIZE, HDR_SIZE + shdr_total
        for _ in range(n):
            hsize = struct.unpack_from("<H", d, off)[0]
            if hsize < BASIC_SHDR:
                sys.exit(f"{path}: basic/short sample headers ({hsize} bytes) are not supported")
            csize = struct.unpack_from("<I", d, off + 36)[0]
            self.samples.append(Sample(d[off:off + hsize], d[doff:doff + csize]))
            off += hsize
            doff += self._padded(csize)
        # Many banks zero-pad the header table so sample data starts on a 32-byte file offset.
        gap = d[off:HDR_SIZE + shdr_total]
        if off > HDR_SIZE + shdr_total or gap.strip(b"\0") or len(gap) >= 32:
            sys.exit(f"{path}: sample header table size mismatch ({off - HDR_SIZE} vs {shdr_total})")
        if doff != len(d):
            print(f"warning: {path}: data ends at {doff}, file is {len(d)} bytes", file=sys.stderr)

    def _padded(self, csize: int) -> int:
        # DSR banks: every csize is already a multiple of 32; keep the alignment rule anyway.
        return (csize + 31) & ~31 if self.flags & BANK_MPEG_PADDED4 else csize

    def find(self, key: str) -> int:
        if key.isdigit():
            i = int(key)
            if 0 <= i < len(self.samples):
                return i
            sys.exit(f"index {i} out of range 0..{len(self.samples) - 1}")
        names = [s.name.lower() for s in self.samples]
        for cand in (key.lower(), key.lower() + ".wav"):
            if cand in names:
                return names.index(cand)
        sys.exit(f"no sample named {key!r} (use `list`)")

    def build(self) -> bytes:
        headers = b"".join(bytes(s.hdr) for s in self.samples)
        headers += b"\0" * (-(HDR_SIZE + len(headers)) % 32)
        blobs = []
        for s in self.samples:
            blobs.append(s.data + b"\0" * (self._padded(len(s.data)) - len(s.data)))
        data = b"".join(blobs)
        head = bytearray(self.head)
        struct.pack_into("<III", head, 4, len(self.samples), len(headers), len(data))
        return bytes(head) + headers + data


# ---------------------------------------------------------------- MP3 frames

def parse_frame_header(h: int):
    """Return (mpeg_version, bitrate_kbps, rate, padding, channels, frame_len, spf) or None."""
    if h >> 21 != 0x7FF:
        return None
    vbits = (h >> 19) & 3
    if vbits not in (2, 3) or (h >> 17) & 3 != 1:  # MPEG-1/2 only, Layer III only
        return None
    ver = 1 if vbits == 3 else 2
    bri, sri, pad = (h >> 12) & 15, (h >> 10) & 3, (h >> 9) & 1
    if bri in (0, 15) or sri == 3:
        return None
    br, rate = MP3_BITRATES[ver][bri], MP3_RATES[ver][sri]
    ch = 1 if (h >> 6) & 3 == 3 else 2
    flen = (144 if ver == 1 else 72) * br * 1000 // rate + pad
    return ver, br, rate, pad, ch, flen, 1152 if ver == 1 else 576


def is_info_frame(frame: bytes) -> bool:
    return b"Xing" in frame[:64] or b"Info" in frame[:64] or b"VBRI" in frame[:64]


def frames_from_mp3_file(blob: bytes) -> list[bytes]:
    """Split a plain .mp3 file into Layer III frames; skips ID3v2/ID3v1 and Xing/Info frames."""
    p, end = 0, len(blob)
    if blob[:3] == b"ID3" and len(blob) >= 10:
        sz = blob[6] << 21 | blob[7] << 14 | blob[8] << 7 | blob[9]
        p = 10 + sz + (10 if blob[5] & 0x10 else 0)
    if end >= 128 and blob[end - 128:end - 125] == b"TAG":
        end -= 128
    frames = []
    while p + 4 <= end:
        info = parse_frame_header(struct.unpack_from(">I", blob, p)[0])
        if info is None:
            p += 1  # resync
            continue
        flen = info[5]
        if p + flen > end:
            break
        frames.append(blob[p:p + flen])
        p += flen
    if frames and is_info_frame(frames[0]):
        frames = frames[1:]
    return frames


def frames_from_sample(data: bytes, padded4: bool) -> list[bytes]:
    """Split FSB sample data into frames (frames start on 4-byte boundaries when padded4)."""
    frames, p = [], 0
    while p + 4 <= len(data):
        info = parse_frame_header(struct.unpack_from(">I", data, p)[0])
        if info is None:
            break  # trailing zero padding
        frames.append(data[p:p + info[5]])
        p += info[5]
        if padded4:
            p = (p + 3) & ~3
    return frames


def frames_info(frames: list[bytes]):
    """Return (rate, channels, spf, set of bitrates) and check the stream is uniform."""
    infos = [parse_frame_header(struct.unpack_from(">I", f, 0)[0]) for f in frames]
    rates = {i[2] for i in infos}
    chans = {i[4] for i in infos}
    if len(rates) != 1 or len(chans) != 1:
        sys.exit(f"MP3 mixes sample rates {rates} or channel counts {chans}")
    return rates.pop(), chans.pop(), infos[0][6], {i[1] for i in infos}


def pack_frames(frames: list[bytes], padded4: bool) -> bytes:
    out = bytearray()
    for f in frames:
        out += f
        if padded4:
            out += b"\0" * (-len(out) % 4)
    out += b"\0" * (-len(out) % 32)
    return bytes(out)


# ---------------------------------------------------------------- ffmpeg

def ffmpeg_path(explicit: str | None) -> str:
    exe = explicit or os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not exe:
        sys.exit("ffmpeg not found: install it, put it on PATH, or pass --ffmpeg / set FFMPEG")
    return exe


def run_ffmpeg(exe: str, args: list[str]) -> None:
    cmd = [exe, "-hide_banner", "-loglevel", "error", "-y"] + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"ffmpeg failed ({r.returncode}): {r.stderr.strip()}\ncmd: {' '.join(cmd)}")


def encode_mp3(exe: str, src: str, rate: int, channels: int, kbps: int, af: str | None) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "enc.mp3")
        args = ["-i", src, "-vn", "-map_metadata", "-1"]
        if af:
            args += ["-af", af]
        args += ["-ar", str(rate), "-ac", str(channels), "-c:a", "libmp3lame", "-b:a", f"{kbps}k",
                 "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", out]
        run_ffmpeg(exe, args)
        return open(out, "rb").read()


# ---------------------------------------------------------------- commands

def cmd_list(a):
    bank = Bank(a.fsb)
    print(f"{a.fsb}: {len(bank.samples)} samples, version {bank.version:#x}, flags {bank.flags:#x}")
    print(f"{'idx':>4}  {'name':<34} {'samples':>8} {'sec':>6} {'ch':>2} {'rate':>6} {'codec':<6} {'bytes':>7} mode")
    for i, s in enumerate(bank.samples):
        print(f"{i:>4}  {s.name:<34} {s.length:>8} {s.seconds():>6.2f} {s.channels:>2} {s.freq:>6} "
              f"{s.codec:<6} {s.csize:>7} {s.mode:#010x}")


def sample_mp3(bank: Bank, i: int) -> bytes:
    s = bank.samples[i]
    if s.codec != "mp3":
        sys.exit(f"[{i}] {s.name}: codec {s.codec} is not supported for extraction")
    return b"".join(frames_from_sample(s.data, bool(bank.flags & BANK_MPEG_PADDED4)))


def write_sample(bank: Bank, i: int, out: str, exe: str | None) -> None:
    mp3 = sample_mp3(bank, i)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    if out.lower().endswith(".mp3"):
        open(out, "wb").write(mp3)
        return
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "src.mp3")
        open(src, "wb").write(mp3)
        run_ffmpeg(exe, ["-i", src, out])


def cmd_extract(a):
    bank = Bank(a.fsb)
    i = bank.find(a.sample)
    exe = None if a.out.lower().endswith(".mp3") else ffmpeg_path(a.ffmpeg)
    write_sample(bank, i, a.out, exe)
    print(f"[{i}] {bank.samples[i].name} -> {a.out}")


def cmd_dump(a):
    bank = Bank(a.fsb)
    exe = ffmpeg_path(a.ffmpeg) if a.wav else None
    ext = ".wav" if a.wav else ".mp3"
    for i, s in enumerate(bank.samples):
        stem = os.path.splitext(s.name)[0] or f"sample{i}"
        out = os.path.join(a.dir, f"{i:03d}_{stem}{ext}")
        if s.codec != "mp3":
            print(f"[{i}] {s.name}: skipped ({s.codec})")
            continue
        write_sample(bank, i, out, exe)
    print(f"{len(bank.samples)} samples -> {a.dir}")


def replacement_frames(a, s: Sample, src: str, exe_holder: list) -> list[bytes]:
    rate = a.rate or s.freq
    chans = a.channels or s.channels
    if src.lower().endswith(".mp3") and not a.reencode and not a.af:
        frames = frames_from_mp3_file(open(src, "rb").read())
        if frames:
            r, c, _, brs = frames_info(frames)
            ok_rate = a.rate is None or r == a.rate
            ok_ch = a.channels is None or c == a.channels
            if len(brs) == 1 and ok_rate and ok_ch:
                return frames
            print(f"  {src}: {r} Hz, {c} ch, bitrates {sorted(brs)} -> re-encoding")
    if not exe_holder:
        exe_holder.append(ffmpeg_path(a.ffmpeg))
    return frames_from_mp3_file(encode_mp3(exe_holder[0], src, rate, chans, a.bitrate, a.af))


def cmd_replace(a):
    pairs = a.pairs
    if len(pairs) % 2:
        sys.exit("replace needs <name|index> <file> pairs")
    if os.path.abspath(a.out) == os.path.abspath(a.fsb):
        sys.exit("--out must differ from the input bank")
    bank = Bank(a.fsb)
    padded4 = bool(bank.flags & BANK_MPEG_PADDED4)
    exe_holder: list = []
    for key, src in zip(pairs[0::2], pairs[1::2]):
        i = bank.find(key)
        s = bank.samples[i]
        if s.codec != "mp3":
            sys.exit(f"[{i}] {s.name}: only MP3 samples can be replaced (codec {s.codec})")
        frames = replacement_frames(a, s, src, exe_holder)
        if not frames:
            sys.exit(f"{src}: no MPEG Layer III frames found")
        rate, chans, spf, brs = frames_info(frames)
        n = len(frames) * spf
        if frames == frames_from_sample(s.data, padded4) and (n, rate, chans) == (s.length, s.freq, s.channels):
            # Same audio: keep the original blob (its frame padding may hold encoder garbage bytes).
            print(f"[{i}] {s.name}: same MPEG frames as the bank, kept unchanged ({src})")
            continue
        old = f"{s.length} smp {s.seconds():.2f}s {s.channels}ch {s.freq}Hz"
        s.data = pack_frames(frames, padded4)
        mode = s.mode if a.keep_mode else s.mode & ~(M_MONO | M_STEREO) | (M_STEREO if chans == 2 else M_MONO)
        struct.pack_into("<IIIIII", s.hdr, 32, n, len(s.data), 0, n - 1, mode, rate)
        struct.pack_into("<H", s.hdr, 62, chans)
        print(f"[{i}] {s.name}: {old} -> {n} smp {n / rate:.2f}s {chans}ch {rate}Hz "
              f"{'/'.join(map(str, sorted(brs)))}kbps ({src})")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, "wb").write(bank.build())
    print(f"wrote {a.out}")


def describe(s: Sample) -> str:
    return (f"{s.length} smp {s.seconds():.2f}s {s.channels}ch {s.freq}Hz {s.codec} "
            f"{s.csize}B mode={s.mode:#x} loop={s.loop_start}-{s.loop_end} "
            f"md5={hashlib.md5(s.data).hexdigest()[:8]}")


def cmd_diff(a):
    x, y = Bank(a.a), Bank(a.b)
    if x.head[0x18:] != y.head[0x18:] or x.version != y.version or x.flags != y.flags:
        print("bank header differs (version/flags/hash)")
    if len(x.samples) != len(y.samples):
        print(f"sample count: {len(x.samples)} vs {len(y.samples)}")
    changed = 0
    for i, (p, q) in enumerate(zip(x.samples, y.samples)):
        if p.hdr == q.hdr and p.data == q.data:
            continue
        changed += 1
        what = [k for k, same in (("header", p.hdr == q.hdr), ("data", p.data == q.data)) if not same]
        print(f"[{i}] {p.name}{'' if p.name == q.name else ' -> ' + q.name} ({', '.join(what)})")
        print(f"    A: {describe(p)}\n    B: {describe(q)}")
    print(f"{changed} of {min(len(x.samples), len(y.samples))} samples differ")


# ---------------------------------------------------------------- FEV (FMOD Designer events)
# Heuristic reader, reverse-engineered on DSR files (docs/nieoficjalne/FSB4_DSR.md):
#   sound definition table: u32 count, then per definition: str name, u32 prop_index, u32 n_waves,
#     per wave (type 0 = wavetable): u32 type, u32 weight, str file, str bank, u32 index_in_bank, u32 length_ms
#   event: u32 8 + str name + 16-byte GUID; each event layer holds at most one sound instance:
#     02 00 ff ff 00 00 01 00 xx 00 <u16 sounddef index>
#   str = u32 length (incl. NUL) + bytes

FEV_DEF_TABLE = re.compile(rb"(....)(..\x00\x00/[^\x00]+\x00.{4}[\x01-\xff]\x00\x00\x00\x00\x00\x00\x00.{4}..\x00\x00bank/)",
                           re.S)
FEV_EVENT = re.compile(rb"\x08\x00\x00\x00[\x01-\x3f]\x00\x00\x00([\w\-. ]{2,62})\x00", re.S)
FEV_LAYER = re.compile(rb"\x02\x00\xff\xff\x00\x00\x01\x00.\x00", re.S)


def read_fev(path: str):
    """Return (events: list of (event_name, [(sounddef_name, [(bank, index, file)])]), warnings)."""
    d = open(path, "rb").read()
    if d[:4] != b"FEV1":
        return [], [f"{path}: not FEV1"]
    m = FEV_DEF_TABLE.search(d)
    if m is None:
        return [], []  # mixer / stationary-only files: no events with sounds

    def rstr(p):
        n = struct.unpack_from("<I", d, p)[0]
        return d[p + 4:p + 4 + n - 1].decode("latin-1"), p + 4 + n

    table, count = m.start(2), struct.unpack_from("<I", d, m.start(1))[0]
    p, defs = table, []
    for _ in range(count):
        name, p = rstr(p)
        _prop, nw = struct.unpack_from("<II", d, p)
        p += 8
        waves = []
        for _ in range(nw):
            typ, _weight = struct.unpack_from("<II", d, p)
            p += 8
            if typ != 0:
                return [], [f"{path}: unsupported wave type {typ} in {name}"]
            f, p = rstr(p)
            bank, p = rstr(p)
            idx, _ms = struct.unpack_from("<II", d, p)
            p += 8
            waves.append((bank, idx, f.rsplit("/", 1)[-1]))
        defs.append((name.rsplit("/", 1)[-1], waves))
    events = [(mm.start(1), mm.group(1).decode("latin-1")) for mm in FEV_EVENT.finditer(d, 0, table)
              if sum(1 for b in d[mm.end():mm.end() + 16] if b) >= 10]
    starts = [e[0] for e in events]
    out: dict = {}
    warns = []
    for mm in FEV_LAYER.finditer(d, 0, table):
        di = struct.unpack_from("<H", d, mm.end())[0]
        k = bisect.bisect_right(starts, mm.start()) - 1
        if k < 0 or di >= len(defs):
            warns.append(f"{path}: layer at {mm.start():#x} not matched")
            continue
        out.setdefault(events[k][1], []).append(defs[di])
    return list(out.items()), warns


def describe_sdefs(sdefs) -> str:
    return "; ".join(f"{n} = " + ", ".join(f"{b}[{i}] {f}" for b, i, f in waves) for n, waves in sdefs)


def event_index(path: str) -> dict:
    """{event name: (sound definitions, [fev files])} for a .fev file or a folder of them."""
    paths = sorted(glob.glob(os.path.join(path, "*.fev"))) if os.path.isdir(path) else [path]
    index: dict = {}
    for p in paths:
        events, warns = read_fev(p)
        for w in warns:
            print("warning:", w, file=sys.stderr)
        for ev, sdefs in events:
            entry = index.setdefault(ev, (sdefs, []))
            entry[1].append(os.path.basename(p))
    return index


def cmd_events(a):
    pat = re.compile(a.grep, re.I) if a.grep else None
    n = 0
    for ev, (sdefs, files) in event_index(a.path).items():
        text = f"{ev}: {describe_sdefs(sdefs)}"
        if pat is None or pat.search(text):
            n += 1
            print(f"{text}   ({', '.join(files[:3])}{' ...' if len(files) > 3 else ''})")
    print(f"{n} event(s)", file=sys.stderr)


# TAE event type 128 = play sound, params (int sound_type, int sound_id). Prefix of the FMOD event name per
# sound type (DS1). Types 8 (floor material) and 9 (armour material) pick a variant from the same block of 100
# ids at run time, e.g. (9, 6256) -> c000006256 / c000006257 / c000006258 by armour.
TAE_SOUND = 128
SOUND_PREFIX = {0: "a", 1: "c", 2: "f", 3: "o", 4: "p", 5: "s", 6: "m", 7: "v", 8: "c", 9: "c", 10: "g"}
DEFAULT_SOUND_DIR = r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\sound"


def sound_events_for(stype: int, sid: int, index: dict) -> list[str]:
    prefix = SOUND_PREFIX.get(stype)
    if prefix is None:
        return []
    if stype in (8, 9):
        base = sid - sid % 100
        return [f"{prefix}{i:09d}" for i in range(base, base + 100) if f"{prefix}{i:09d}" in index]
    name = f"{prefix}{sid:09d}"
    return [name] if name in index else []


def cmd_anim_sounds(a):
    """List the sound events of animations in an anibnd and resolve them to samples."""
    from sfbridge import load_soulsformats, read_binder, read_file  # pythonnet + SoulsFormats, only here
    import ntpath
    sf = load_soulsformats()
    index = event_index(a.sound_dir)
    wanted = {int(x) for x in a.anim.split(",")} if a.anim else None
    bnd = read_binder(sf.BND3, os.path.abspath(a.anibnd))
    taes = [f for f in bnd.Files if str(f.Name).lower().endswith(".tae")]
    rows = 0
    for f in taes:
        tname = ntpath.basename(str(f.Name))
        m = re.match(r"a(\d+)\.tae$", tname, re.I)
        tae_no = int(m.group(1)) if m else 0
        tae = read_file(sf.TAE, f.Bytes)
        for anim in tae.Animations:
            full_id = int(anim.ID) if len(taes) == 1 else tae_no * 10000 + int(anim.ID)
            if wanted and full_id not in wanted and int(anim.ID) not in wanted:
                continue
            for ev in sorted(anim.Events, key=lambda e: float(e.StartTime)):
                if int(ev.Type) != TAE_SOUND:
                    continue
                p = bytes(ev.GetParameterBytes(False))
                if len(p) < 8:
                    continue
                stype, sid = struct.unpack_from("<ii", p)
                names = sound_events_for(stype, sid, index)
                res = " | ".join(f"{n}: {describe_sdefs(index[n][0])}" for n in names) or "(no FMOD event found)"
                text = f"{tname} anim {full_id} {float(ev.StartTime):6.2f}s sound ({stype}, {sid}) -> {res}"
                if a.grep and not re.search(a.grep, text, re.I):
                    continue
                rows += 1
                print(text)
    print(f"{rows} sound event(s) in {len(taes)} TAE file(s)", file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ffmpeg", help="path to ffmpeg (default: FFMPEG env or PATH)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("fsb")
    p.set_defaults(fn=cmd_list)
    p = sub.add_parser("extract")
    p.add_argument("fsb")
    p.add_argument("sample", help="name (with or without .wav) or index")
    p.add_argument("out", help=".mp3 = raw frames, anything else is decoded by ffmpeg (e.g. .wav)")
    p.set_defaults(fn=cmd_extract)
    p = sub.add_parser("dump")
    p.add_argument("fsb")
    p.add_argument("dir")
    p.add_argument("--wav", action="store_true", help="decode to WAV with ffmpeg instead of raw .mp3")
    p.set_defaults(fn=cmd_dump)
    p = sub.add_parser("replace")
    p.add_argument("fsb")
    p.add_argument("pairs", nargs="+", metavar="name|index file")
    p.add_argument("--out", required=True)
    p.add_argument("--rate", type=int, choices=[16000, 22050, 24000, 32000, 44100, 48000],
                   help="output sample rate (default: the replaced sample's rate)")
    p.add_argument("--channels", type=int, choices=[1, 2],
                   help="1 or 2 (default: the replaced sample's channel count)")
    p.add_argument("--bitrate", type=int, default=160, help="CBR kbps when encoding (default 160, as DSR)")
    p.add_argument("--af", help="ffmpeg audio filter for the input, e.g. 'volume=3dB,atrim=0:2'")
    p.add_argument("--reencode", action="store_true", help="always re-encode, even a matching .mp3")
    p.add_argument("--keep-mode", action="store_true",
                   help="keep the original mode bits (mono flag) even for stereo input")
    p.set_defaults(fn=cmd_replace)
    p = sub.add_parser("events", help="which samples each FMOD event plays (reads .fev)")
    p.add_argument("path", help=".fev file or the game's sound folder")
    p.add_argument("--grep", help="regex on event name, sound definition, bank[index] or sample file")
    p.set_defaults(fn=cmd_events)
    p = sub.add_parser("anim-sounds", help="sounds played by animations (TAE in an anibnd) -> samples")
    p.add_argument("anibnd", help="e.g. <game>\\chr\\c2230.anibnd.dcx or a mod's anibnd")
    p.add_argument("--anim", help="animation id(s), comma separated (e.g. 3000,3001; player: 10000*TAE+id)")
    p.add_argument("--grep", help="regex filter on the output line")
    p.add_argument("--sound-dir", default=DEFAULT_SOUND_DIR, help="folder with .fev files (default: game)")
    p.set_defaults(fn=cmd_anim_sounds)
    p = sub.add_parser("diff")
    p.add_argument("a")
    p.add_argument("b")
    p.set_defaults(fn=cmd_diff)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
