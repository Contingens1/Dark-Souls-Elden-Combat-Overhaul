"""laser_na_zywo_test.py - drives laser_na_zywo.py once in the lab: next look twice, a shot, previous look, the end; pictures obrazy/film/zywo_<n>.jpg"""
import subprocess, sys, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); import dsr_drive as d
H = Path(__file__).resolve().parents[1]; O = H / "obrazy/film"; q = subprocess.Popen([sys.executable, str(H / "narz/laser_na_zywo.py")]); time.sleep(9); k = lambda c: d.main(f"down CTRL;sleep 60;tap {c} 90;sleep 60;up CTRL"); shot = lambda n: d.shot(d.window(), O / f"zywo_{n}.jpg", 1280)
shot(0); k("RIGHT"); time.sleep(.4); k("RIGHT"); time.sleep(.4); shot(1); k("UP"); time.sleep(2.45); shot(2); time.sleep(3); k("LEFT"); time.sleep(.5); shot(3); k("DOWN"); time.sleep(4.5); shot(4); time.sleep(7); d.main("down CTRL;sleep 60;sleep 60;up CTRL"); d.VK["BACK"] = 8; k("BACK"); time.sleep(1); print("viewer ended by its key:", q.poll())
q.poll() is None and q.kill()
