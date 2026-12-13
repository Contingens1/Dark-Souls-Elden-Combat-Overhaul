"""Shared file names, map ownership and input checks for the local Firesage overlay."""
from pathlib import Path
import hashlib
from math import tau

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
ENGINE = ROOT / "dist/mods/c0000_er_engine"
WORK = ROOT / "codex/firesage-remo"
MAP = "m14_01_00_00"
MSB = Path(f"map/MapStudio/{MAP}.msb")
EVENT = Path(f"event/{MAP}.emevd.dcx")
ANI = Path("chr/c3910.anibnd.dcx")
CHR = Path("chr/c3910.chrbnd.dcx")
COMMON = Path("sfx/FRPG_SfxBnd_CommonEffects.ffxbnd.dcx")
SCENE = 140199
REMO = Path(f"remo/scn{SCENE}.remobnd.dcx")
FLAG = 11410099
SEAL = 312
# REMO-only motion on zero-weight leaves, kept out of the gameplay HKX.
FILL = 315
FRONT = 313
RING_RADIUS = 19.8
RING_FRAMES = 37
VARIANTS=("umiarkowany","bogaty")
PACK=WORK/"poc_mod_v5"
EXTRA={1382+i:f"f{200000312+i}.ffx" for i in range(7)}
EXTRA[200096]="s30046.flver"
FIRE = {320+i:tau*i/20 for i in range(20)}
BREAKS={
    340:(6, ("o4360_0014","o4840_3028","o4360_0013")),
    341:(29,("o4840_3002","o4611_1001")),
    342:(30,("o4840_3001","o4840_3007")),
    343:(31,("o4840_3003","o4840_3008")),
}
GROUND = {FRONT:"Whip_A_01", **{idx:f"Whip_B_{i:02}" for i,idx in enumerate(FIRE,1)},
          **{idx:f"Whip_A_{i:02}" for i,idx in enumerate(BREAKS,2)}}
BOSS = "c3910_0000"
OBJECTS = {f"o{model}_{index:04}": 1411420+i for i,(model,index) in enumerate(
    [(4360,n) for n in range(12,15)] + [(4362,13)] +
    [(4840,n) for n in range(3000,3037)] + [(4611,n) for n in range(1000,1011)])}
OUTPUTS = (MSB, EVENT, CHR, ANI, COMMON, REMO)

def require(condition, detail):
    if not condition:
        raise ValueError(detail)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def active(base, rel):
    return next((d/rel for d in (base, ENGINE/"files", GAME) if (d/rel).is_file()), None)

