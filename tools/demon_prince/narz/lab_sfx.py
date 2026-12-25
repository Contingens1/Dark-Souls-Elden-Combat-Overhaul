"""lab_sfx.py - the lab's CommonEffects: the pack as it is now plus every version under its own lab ID (lasers D, E, H, I, J; meteor, claws, poison 1-3; the v7 effects from before 12-24), so that the lab films and the live viewer can switch them"""
import shutil, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
import pakuj, tekstury_wlasne as T, laser_warianty as W1, laser_warstwy as LW, efekty_warstwy as EW; H = Path(__file__).resolve().parents[1]
shutil.copy2(pakuj.SHIP, pakuj.LAB); T.pack({k: f() for k, f in T.TEX.items()}, pakuj.LAB)
pakuj.pack([e for v in ("D", *LW.LOOKS) for e in (W1 if v == "D" else LW).effects(v, LW.lab_ids(v))] + [f(EW.LAB_ID[k]) for k, f in EW.SET.items()], pakuj.LAB, pakuj.LAB, H / "work/lab_ffx"); pakuj.pack_files(EW.before(H / "work/efekty_warstwy/przed"), pakuj.LAB)
