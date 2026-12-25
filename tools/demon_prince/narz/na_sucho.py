"""na_sucho.py - dry run of laser_na_zywo.py without the game (stand-ins for the memory, the window and the camera): the caption window opens for 4 s, every look and both shots are used once. Run it after every change, before asking for the game."""
import os, sys, threading, traceback; from pathlib import Path; H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parents[3] / "work/log_tools")]
import mem
class G:
    def __getattr__(self, n): return lambda *a, **k: (100, 100) if n == "hp" else 1
mem.Game = G; import lab, podmien, dsr_drive as d; lab.boss = lambda g: 1; podmien.packed = lambda b: (b"\0" * 16, b"\1" * 12); podmien.rows_many = lambda g, p: {k: [4096] for k in p}; d.window = lambda: 0; d.rect = lambda h: (100, 100, 1900, 1000); d.main = lambda s: None
import laser_plansza as P; P.camera = lambda *a: None; P.tae = {s: [] for s in P.CUES}; P.bul = {s: [] for s in P.BUL}; P.find = lambda: None; ok = []
threading.Timer(4, lambda: (print("dry run ok, looks:", NS.get("NAMES"), flush=True), os._exit(0))).start(); NS = {"__file__": str(H / "laser_na_zywo.py"), "__name__": "__main__"}; sys.argv = ["laser_na_zywo.py"]
try: exec(compile((H / "laser_na_zywo.py").read_text(encoding="utf-8") .replace("show(); tick(); w.mainloop()", "show(); tick(); w.mainloop()"), "laser_na_zywo.py", "exec"), NS)
except BaseException: traceback.print_exc(); os._exit(1)
