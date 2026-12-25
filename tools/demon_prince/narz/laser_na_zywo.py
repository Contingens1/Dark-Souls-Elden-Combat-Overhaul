"""laser_na_zywo.py - lets the player walk through all laser looks in the running lab game (GRACZ/uruchom/laser_na_zywo.bat starts it): a small caption on the screen names the look, keys switch it and fire it.
  Ctrl+Right / Ctrl+Left  next / previous look     Ctrl+Up  one long shot     Ctrl+Down  the sweep     Ctrl+Backspace  end
The Prince stands still (no AI); the player's HP is refilled all the time. Only reads keys and writes the running game's memory; nothing is saved."""
import ctypes, struct, sys, time, tkinter as tk; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import laser_plansza as P, laser_warstwy as L, plansza_warstw as B, dsr_drive as d
NAMES = sys.argv[1:] or ["E", "D", *(n for n in L.LOOKS if n != "E")]   # E is in the pack, D the second choice, the rest the player has not judged yet
g = P.g; u = ctypes.windll.user32; down = lambda k: u.GetAsyncKeyState(k) & 0x8000; i = 0
def use(n):
    ids = P.now if n == "now" else L.lab_ids(n)
    for s in P.CUES: [g.wr(a, struct.pack("<i", ids[s])) for a in P.tae[s]]
    for s in P.BUL: [g.wr(a + 4, struct.pack("<i", ids[s])) for a in P.bul[s]]
(P.O.parents[1] / "work/laser/na_zywo.txt").unlink(missing_ok=True); print("Szukam laserów w pamięci gry, to trwa do 40 sekund...", flush=True); P.find(); d.main("focus"); P.camera(P.at(16, 9), P.at(9, 0));   # camera behind the player, the beam runs across the picture
x, y, *_ = d.rect(d.window())
w = tk.Tk(); w.overrideredirect(True); w.attributes("-topmost", True, "-alpha", .85); w.configure(bg="black"); t = tk.Label(w, font=("Arial", 20, "bold"), fg="#ffc45a", bg="black", padx=14, pady=6); t.pack(); s = tk.Label(w, font=("Arial", 12), fg="white", bg="black", text="Ctrl + → / ←  zmiana lasera     Ctrl + ↑  strzał     Ctrl + ↓  omiatanie     Ctrl + Backspace  koniec"); s.pack(); w.geometry(f"+{x + 420}+{y + 6}")
def show(): n = NAMES[i]; use(n); a, b, *_ = B.LOOK[n]; t.config(text=f"{a}   {b}   ({i + 1} z {len(NAMES)})")
held = {}
def tick():
    global i
    try:
        if not g.player(): raise OSError
        g.set_hp(g.player(), g.hp(g.player())[1])
    except (OSError, TypeError): w.destroy(); return
    for k, f in ((0x27, 1), (0x25, -1), (0x26, "s"), (0x28, "f"), (0x08, "q")):
        on = bool(down(0x11) and down(k))
        if on and not held.get(k):
            if f == "q": use("now"); w.destroy(); return
            if f in (1, -1): i = (i + f) % len(NAMES); show()
            else: g.set_flag(P.clip(3015 if f == "s" else 3014))
        held[k] = on
    w.after(30, tick)
w.update_idletasks(); hw = u.GetParent(w.winfo_id()) or w.winfo_id(); u.SetWindowLongW(hw, -20, u.GetWindowLongW(hw, -20) | 0x08000000 | 0x80 | 0x20)   # never takes the keyboard from the game, clicks go through
show(); print("gotowe", flush=True); (P.O.parents[1] / "work/laser/na_zywo.txt").write_text("gotowe"); w.after(300, lambda: d.main("focus")); tick(); w.mainloop()
