"""Builds the boss module of a release: every accepted pack merged into one folder (dist/mods/bossy_nightreign/files_release), which
build_release.ps1 copies to files\\bosses.  Run after the packs are built:

  python tools/porty/merge_release.py [--data ROOT] [--out DIR]        ROOT = the folder that has dist\\ and work\\ (default: this repository)
      --out: a try-out; files_release, files_release_options and the source list go to DIR and the release's own stay as they are

Order = Mod Engine 2's rule in the combined test pack: the first layer that has a file wins. Steps before the merge: m10_01 is built again from
the ports without the try-out bonfire next to Andre's (arena of the Capra Demon -> local step -> Kaiden), and the Demon Prince's map script
without TEST_REPEAT (after the victory the fight stays won). The optional bonfire before Bed of Chaos goes to files_release_options.
Step after the merge: the Axe of Gwynfrey (tools/axe_godfrey), a weapon that stays in the save. Its rows, texts, icon and reward are added to the
merged files, so it follows whatever layer they came from; the model comes from its pack. verify_pack.py checks the result, a failure stops the merge.
After it: the Centipede Demon's floor and jump (tools/centipede_lava.py, tools/centipede_jump.py) and the stomps whose spikes hit once (stomp_once.py)."""
import argparse, hashlib, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--data", type=Path, default=HERE.parents[1]); ap.add_argument("--kaiden", default="burg", choices=("burg", "parish"))
ap.add_argument("--out", type=Path)
a = ap.parse_args(); R = a.data.resolve(); M = R / "dist/mods"; B = M / "bossy_nightreign"; D = a.out.resolve() if a.out else B
OUT = D / "files_release"; OPT = D / "files_release_options"; TMP = D / "release_layers" if a.out else R / "work/porty/release_layers"
MSB, EV, GP = "map/MapStudio/{}.msb", "event/{}.emevd.dcx", "param/GameParam/GameParam.parambnd.dcx"
GAME = Path(r"F:/SteamLibrary/steamapps/common/DARK SOULS REMASTERED")


def run(*c):
    r = subprocess.run([sys.executable, *map(str, c)], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"{c}\n{r.stdout[-1500:]}\n{r.stderr[-2500:]}")
    print("ok ", Path(str(c[0])).name, *[str(x) for x in c[1:3]])


def m10_01(porty, ar, ka):
    """arena of the Capra Demon -> local step -> Kaiden"""
    run(HERE.parent / "arena_capra/buduj.py", "--base", porty, "--out", ar)
    own = R / "work/porty/local_steps/m10_01.py"; e = ar / EV.format("m10_01_00_00"); run(own, e, e)   # local step, kept outside the repository
    m = "m10_01_00_00"; P = HERE / "move_kaiden.py"
    for f in (MSB, EV):
        (ka / f.format(m)).parent.mkdir(parents=True, exist_ok=True)
    run(P, "msb", "--in", ar / MSB.format(m), "--out", ka / MSB.format(m), "--spot", a.kaiden)
    run(P, "event", "--in", ar / EV.format(m), "--out", ka / EV.format(m))


def axe(pool, src):
    """Axe of Gwynfrey on top of the merged files; returns the files it changed or added"""
    H = HERE.parent / "axe_godfrey"; S = H / "apply_axe.py"; pack = M / "topor_proba/files"; old = TMP / "before_axe"; icon = R / "work/topor_godfreya/icon/icon.png"
    steps = {GP: ("gameparam",), "menu/menu_0.tpf.dcx": ("atlas", "--icon", icon), "menu/menu.drb.dcx": ("menu",), EV.format("m15_01_00_00"): ("event",)}
    steps |= {k: ("msg", "--lang", k.split("/")[1]) for k in src if k.startswith("msg/") and k.endswith("/item.msgbnd.dcx")}
    model = "parts/wp_a_0755.partsbnd.dcx"; assert model not in src and len(steps) == 17 and set(steps) <= set(src), "axe: unexpected files in the merged module"
    for k in steps:   # the untouched files stay in TMP: the check compares with them
        (old / k).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(OUT / k, old / k)
    for j in [pool.submit(run, S, c[0], "--in", old / k, "--out", OUT / k, *c[1:]) for k, c in steps.items()]:
        j.result()
    (OUT / model).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(pack / model, OUT / model); src[model] = pack / model
    run(H / "verify_pack.py", "--release", "--base", old, "--files", OUT, "--icon", icon)
    return set(steps)


def centipede(pool, src):
    """Centipede Demon: no lava damage on his floor during the fight, and the jump stays under the ceiling"""
    T = HERE.parent; m = "m14_01_00_00"; o = TMP / "centipede"; bank = [f"map/{m}/{k}14_01_00_00.hkx{e}" for k in "hl" for e in ("bhd", "bdt")]; ani = "chr/c5200.anibnd.dcx"; assert set(bank) <= set(src), "the map's collision archives are missing"
    jobs = [("collision", OUT / f"map/{m}", o / f"map/{m}"), ("msb", OUT / MSB.format(m), o / MSB.format(m)), ("event", OUT / EV.format(m), o / EV.format(m))]
    for j in [pool.submit(run, T / "centipede_lava.py", c, "--in", i, "--out", q) for c, i, q in jobs] + [pool.submit(run, T / "centipede_jump.py", "--in", OUT / ani, "--out", o / ani)]:
        j.result()
    for k in (*bank, MSB.format(m), EV.format(m), ani):
        shutil.copy2(o / k, OUT / k)


def main():
    for d in (OUT, OPT, TMP):
        if d.exists():
            shutil.rmtree(d)
    porty, ar, ka, dp = B / "files_porty", TMP / "m10_01", TMP / "kaiden", TMP / "prince"
    pool = ThreadPoolExecutor(4); jobs = []
    jobs.append(pool.submit(m10_01, porty, ar, ka))
    # Demon Prince: the same step as in the pack, with the victory kept
    H = R / "work/demon_prince/noc_2026-12-24"; o = dp / EV.format("m14_01_00_00"); o.parent.mkdir(parents=True)
    jobs.append(pool.submit(run, "-c", f"import sys; from pathlib import Path; sys.path[:0] = {[str(H / 'scripts'), str(R / 'tools')]!r}\n"
        f"import step8_apply_c5020_emevd as s; s.TEST_REPEAT = False; s.apply_emevd(Path({str(porty / EV.format('m14_01_00_00'))!r}), Path({str(o)!r}))"))
    m = "m14_01_00_00"; bon = lambda name, msb, ev: pool.submit(run, HERE / "add_bonfire.py", "--spot", "izalith", "--msb", msb, "--emevd", ev, "--out", OPT / "bed_of_chaos_bonfire" / name)
    jobs.append(bon("easy", GAME / MSB.format(m), GAME / EV.format(m)))
    for j in jobs:
        j.result()
    layers = [ka, dp, ar, M / "ciosy_proba/files", M / "taurus_proba/files", M / "pinwheel_proba/files", M / "kaiden_proba/files", M / "wszystko_proba/files", M / "capra_proba/files", M / "gaping_proba/files", M / "bossy_proba/files", M / "grafika_proba/files", M / "grafika_proba/files_izalith_A", porty,
              B / "files_c4100_v2", B / "files_c2240_omen", B / "files_c5260_ai", B / "files_c5200_night", B / "files_c5370_p2"]
    skip = {MSB.format("m14_01_00_00"), EV.format("m14_01_00_00"), "script/talk/m14_01_00_00.talkesdbnd.dcx"}   # kaiden_proba holds them with the optional bonfire
    src = {}
    for L in layers:
        assert L.is_dir(), L
        for f in sorted(x for x in L.rglob("*") if x.is_file() and not x.name.endswith((".bak", ".txt"))):
            k = f.relative_to(L).as_posix()
            if L == M / "kaiden_proba/files" and k in skip:
                continue
            src.setdefault(k, f)
    for k, f in src.items():
        d = OUT / k; d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, d)
    axed = axe(pool, src)
    e = OUT / EV.format("m15_01_00_00"); t = TMP / "os_event.emevd.dcx"; run(HERE.parent / "fix_cutscene_hit.py", e, t); shutil.copy2(t, e)   # Ornstein and Smough: no hit stays after the cutscene
    centipede(pool, src)
    t = TMP / "stomp.dcx"; run(HERE / "stomp_once.py", "--in", OUT / GP, "--out", t); shutil.copy2(t, OUT / GP)   # stomps with earth spikes: the foot once and the spikes once
    # optional bonfire before Bed of Chaos, for both presets (with the bosses' map and with the game's own map)
    bon("bosses", OUT / MSB.format(m), OUT / EV.format(m)).result()   # needs the merged map
    lines = [f"{hashlib.sha256((OUT / k).read_bytes()).hexdigest()[:16]}\t{k}\t{f.relative_to(R).as_posix()}{' + tools/axe_godfrey' if k in axed else ''}" for k, f in sorted(src.items())]
    (D / "files_release_sources.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n"); print(len(src), "files ->", OUT)


main()
