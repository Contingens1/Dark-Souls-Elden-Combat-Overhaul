"""
gameparam_vanilla_cam.py - a GameParam with the game's lock-on camera (launcher switch "Oryginalna kamera",
[Original] Camera, release 0.5.8+).

The mod changes only LockCamParam in the main GameParam (tools/port_er_lockcam.py: ER distance 3.8, FOV 48, height
1.45); the boss GameParam = main + boss rows (tools/boss_gameparam.py). This copies --src with lockcamparam.param
taken from the game's GameParam (read only) and checks that the result differs from --src only there and equals the
game in it. With the preset Easy no GameParam is loaded at all for the original camera.

Usage: python tools\\gameparam_vanilla_cam.py --src <boss GameParam.parambnd.dcx> --out <GameParam.parambnd.dcx>
"""
from __future__ import annotations

import argparse
import ntpath
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfbridge import load_soulsformats, read_binder  # noqa: E402

VANILLA = Path("F:/SteamLibrary/steamapps/common/DARK SOULS REMASTERED/param/GameParam/GameParam.parambnd.dcx")
CAM = "lockcamparam.param"


def files_of(sf, path: Path) -> dict:
    bnd = read_binder(sf.BND3, str(path))
    out = {ntpath.basename(str(f.Name)).lower(): bytes(f.Bytes.ToArray()) for f in bnd.Files}
    bnd.Dispose()
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--vanilla", type=Path, default=VANILLA)
    args = ap.parse_args(argv)
    src, out, van = args.src.resolve(), args.out.resolve(), args.vanilla.resolve()
    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(src))
    vbnd = read_binder(sf.BND3, str(van))
    vcam = next(f for f in vbnd.Files if ntpath.basename(str(f.Name)).lower() == CAM)
    f = next(f for f in bnd.Files if ntpath.basename(str(f.Name)).lower() == CAM)
    f.Bytes = vcam.Bytes
    out.parent.mkdir(parents=True, exist_ok=True)
    bnd.Write(str(out))
    bnd.Dispose()
    vbnd.Dispose()
    s, v, o = files_of(sf, src), files_of(sf, van), files_of(sf, out)
    if set(o) != set(s) or o[CAM] != v[CAM] or any(o[k] != s[k] for k in o if k != CAM):
        raise SystemExit("check failed: the result is not --src with the game's LockCamParam")
    print(f"OK: {out} (LockCamParam from the game, {len(o) - 1} other params from {src.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
