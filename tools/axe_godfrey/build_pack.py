"""build_pack.py [--scale 1.0] [--shift 0] [--only model,params,...] : builds the test pack dist/mods/topor_proba from the current port files (read only) and the axe.
  files/         model, GameParam, item texts of every language, menu icon, Godfrey's event with the reward
  files_od_razu/ common.emevd that gives the axe and twinkling titanite at once (test launcher only)
Order of the steps for the release chain later: gameparam, msg (each language), atlas, menu, event after the ports' own steps. Independent steps run side by side."""
import argparse, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent; PORTY = R / "dist/mods/bossy_nightreign/files_porty"; OUT = R / "dist/mods/topor_proba"; WORK = R / "work/topor_godfreya"
def run(name, *cmd):
    q = subprocess.run([sys.executable, "-B", *map(str, cmd)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if q.returncode: raise SystemExit(f"{name} FAILED\n{(q.stdout + q.stderr)[-1500:]}")
    return f"{name}: {q.stdout.strip().splitlines()[-1][:230]}"
def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--scale", type=float, default=1.); ap.add_argument("--shift", type=float, default=0.); ap.add_argument("--only", default=""); o = ap.parse_args(); t = time.time(); F = OUT / "files"; only = set(filter(None, o.only.split(",")))
    step = lambda s, rel, *x, out=F: (s, H / "apply_axe.py", s, "--in", PORTY / rel, "--out", out / rel, *x); J = {}
    J["model"] = [("model", H / "build_model.py", "--out", F, "--scale", o.scale, "--shift", o.shift)]
    J["params"] = [step("gameparam", "param/GameParam/GameParam.parambnd.dcx", "--lab")]
    J["msg"] = [("msg " + l.name, *step("msg", f"msg/{l.name}/item.msgbnd.dcx", "--lang", l.name)[1:]) for l in sorted((PORTY / "msg").iterdir())]
    J["menu"] = [step("atlas", "menu/menu_0.tpf.dcx", "--icon", WORK / "icon/icon.png"), step("menu", "menu/menu.drb.dcx")]
    J["event"] = [step("event", "event/m15_01_00_00.emevd.dcx"), step("labevent", "event/common.emevd.dcx", out=OUT / "files_od_razu")]
    with ThreadPoolExecutor(5) as ex:
        for line in ex.map(lambda j: run(*j), [j for k, v in J.items() if not only or k in only for j in v]): print(line)
    print(f"{OUT}: {sum(1 for p in OUT.rglob('*') if p.is_file())} files, {time.time() - t:.0f} s")
if __name__ == "__main__": main()
