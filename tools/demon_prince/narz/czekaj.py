"""czekaj.py [MIN] - waits in the gra.py queue under the name demon-prince, looking every 0.5 s (gra.py take looks every 4 s and kept losing the race); the hold itself is made by gra.take, same rules."""
import sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "work/log_tools")); import gra
m = float(sys.argv[1]) if len(sys.argv) > 1 else 25
while True:
    h = gra.read()
    if not h or h["who"] == "demon-prince" or (h["until"] < time.time() and not gra.running()):
        if gra.take("demon-prince", m) == 0: break
    time.sleep(.5)
