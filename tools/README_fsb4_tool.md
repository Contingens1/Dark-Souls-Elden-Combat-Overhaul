# fsb4_tool.py — DSR sound banks (FMOD Ex FSB4 / FEV)

Find which samples a game sound uses and replace them with any audio. Python stdlib only; `ffmpeg` (with
`libmp3lame`) for encoding / WAV output; `anim-sounds` also needs SoulsFormats through `tools\sfbridge.py`.

Never write into the game folder. Build banks into `work\` or a `dist\mods\<mod>\files*\sound\` folder; Mod Engine 2
loads `sound\<bank>.fsb` from a mod folder like any other game file.

## Typical workflow

```powershell
$S = "F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED"

# 1. Which sounds does an animation play? (boss attack, player action...)
python tools\fsb4_tool.py anim-sounds "$S\chr\c2230.anibnd.dcx" --anim 3000
#   c2230.tae anim 3000 1.27s sound (1, 223005200) -> c223005200: c2230_v_kougeki1 = frpg_c2230[11] ..., frpg_c2230[10] ...

# 2. Or search events / samples by name or id (also shows every other event that uses the same sample)
python tools\fsb4_tool.py events "$S\sound" --grep "c223005200|frpg_c2230\[10\]"

# 3. Look at / listen to the bank
python tools\fsb4_tool.py list "$S\sound\frpg_c2230.fsb"
python tools\fsb4_tool.py extract "$S\sound\frpg_c2230.fsb" 10 work\snd\roar.wav

# 4. Replace (any number of name|index + file pairs; input: wav, flac, ogg, opus, mp3, m4a...)
python tools\fsb4_tool.py replace "$S\sound\frpg_c2230.fsb" 10 my_roar.flac 11 my_roar2.wav --af "loudnorm" --out dist\mods\<mod>\files_sound\sound\frpg_c2230.fsb

# 5. Check that only the intended samples changed
python tools\fsb4_tool.py diff "$S\sound\frpg_c2230.fsb" dist\mods\<mod>\files_sound\sound\frpg_c2230.fsb
```

## Commands

| Command | What it does |
|---|---|
| `list <fsb>` | index, name, samples, seconds, channels, rate, codec, bytes, mode bits |
| `extract <fsb> <name\|index> <out>` | `.mp3` = raw frames (no ffmpeg, lossless); other extensions are decoded by ffmpeg |
| `dump <fsb> <dir> [--wav]` | every sample to `NNN_name.mp3` (or `.wav`) |
| `replace <fsb> <name\|index> <file> ... --out <fsb>` | rebuilds the bank; other samples byte-identical; sizes, lengths, loop, rate, channels fixed |
| `diff <a.fsb> <b.fsb>` | samples whose header or data differ |
| `events <fev\|sound dir> [--grep re]` | FMOD event → sound definitions → `bank[index] file` |
| `anim-sounds <anibnd> [--anim ids] [--grep re]` | TAE sound events (type 128) per animation → FMOD events → samples |

`replace` options: `--channels 1|2`, `--rate` (default: those of the replaced sample), `--bitrate` (default 160,
as the game), `--af "<ffmpeg filter>"` (e.g. `volume=6dB`, `loudnorm`, `atrim=0:2`, `afade=t=out:st=1.5:d=0.5`),
`--reencode`, `--keep-mode` (keep the original mono flag for stereo input). A CBR Layer III `.mp3` with a supported
rate is packed without re-encoding; one with the same frames as the bank keeps the original bytes.

## What to know (tested 2026-11-23)

- **Codec:** every DSR sample is CBR 160 kbps MP3 (44.1 / 22.05 / 48 kHz); frames padded to 4 bytes, sample data
  to 32 bytes. Not handled: 9 multichannel music streams (`frpg_xm10..18.fsb`) and 4 PCM16 samples
  (`fdlc_p120110.fsb`). All 283 banks (7539 samples) parse and rebuild byte-identically.
- **In game (frpg_main, Estus and item pickup replaced):** new sounds play in full (4.5 s instead of 2.5 / 1.5 s),
  stable; both mono/stereo flags work.
- **Stereo is heard only on 2D samples** (mode bit `0x2000`, e.g. GAMESTART, telop, gate-point). Almost all samples
  are 3D (`0x100000`): positioned in the world and heard as mono. Encode boss / combat sounds mono.
- **Loudness:** a TAE sound event has no volume and the FMOD event volume is not read by this tool; make the source
  loud (normalise to about -1 dBFS, `--af loudnorm` or `volume=`).
- **Encoder delay:** re-encoding adds one MP3 frame (~26 ms) of silence at the start.
- **One sample, many events:** e.g. `body-armor-1..6` (frpg_main 23..28) are used by at least 8 events. Check with
  `events --grep "frpg_main\[23\]"` before replacing a shared sample.
- **Sound types in TAE 128 `(type, id)`** → FMOD event name `prefix + id (9 digits)`:
  0 `a`, 1 `c` (character, bank loaded with that character), 2 `f`, 3 `o`, 4 `p`, 5 `s` (SFX, always loaded from
  frpg_main / fdlc_main), 6 `m`, 7 `v` (voice), 8 `c` floor material, 9 `c` armour material, 10 `g`.
  Types 8 / 9 pick a variant from the same block of 100 ids at run time (e.g. `(9, 6256)` → `c000006256..58` for
  armour / chain mail / robe); `anim-sounds` lists all variants.
- **Player animations:** `c0000.anibnd.dcx` has many TAE files (`aXX.tae`); `--anim` takes the full id
  (`10000 * XX + id`) or the short id. Examples: 7412 item pickup (armour rustle + footsteps), 7586 Estus
  (`c999999988` → `frpg_main[0] EST-drink`).
- **`.fev` reader is heuristic** (layout found by inspection, checked on all 289 `.fev` files: definition count
  matches, no unmatched layers). It reads only event → sound definition → samples; not volume, pitch, effects or
  layer parameters. If a new `.fev` prints `warning: ... not matched`, the layout differs there.
- **Elden Ring sounds** are Wwise `.wem`; ffmpeg cannot read them. Convert with `vgmstream-cli` first (not installed;
  download only with the user's consent), then `replace` the WAV.
