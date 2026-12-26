"""laser_film.py VIEWS NAME ... - lab: films the laser of each look at 60 frames per second (ffmpeg, screen grab) from close places, so that the beam fills the picture. NAME = now, A-L or t660 (one test effect as the beam).
  p  muzzle: the last shot 3015 from the side, close to the mouth      b  the same shot, middle of the beam      i  the same shot, place where it meets the floor      f  the sweep 3014 seen by a player 27 m in front
Films obrazy/film/<view>_<name>.mkv + .txt (seconds from the first frame to the start of the clip). klatka(view, name, ms) gives one frame; the boards and the video are cut from these files."""
import subprocess, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); H = Path(__file__).resolve().parents[1]; O = H / "obrazy/film"; FF = __import__("shutil").which("ffmpeg") or __import__("os").environ.get("FFMPEG", "ffmpeg")
def start(view, name): return float((O / f"{view}_{name}.txt").read_text())
def frames(view, name, times, box=None):
    """PIL pictures at the given ms after the start of the clip"""
    from PIL import Image; import io; out = []
    for ms in times:
        q = subprocess.run([FF, "-loglevel", "error", "-ss", f"{start(view, name) + ms / 1000:.3f}", "-i", str(O / f"{view}_{name}.mkv"), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout; im = Image.open(io.BytesIO(q)).convert("RGB"); out.append(im.crop(box) if box else im)
    return out
class Film:
    def __init__(self, rect, path): self.path = path; x, y, x2, y2 = rect; w, h = (x2 - x) // 2 * 2, (y2 - y) // 2 * 2; self.err = open(path.with_suffix(".log"), "w"); self.p = subprocess.Popen([FF, "-y", "-f", "gdigrab", "-framerate", "60", "-draw_mouse", "0", "-offset_x", str(x), "-offset_y", str(y), "-video_size", f"{w}x{h}", "-i", "desktop", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "15", "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE, stderr=self.err)
    def stop(self, t0):
        import re; self.p.stdin.write(b"q"); self.p.stdin.flush(); self.p.wait(20); self.err.close(); t = self.path.with_suffix(".log").read_text(errors="replace"); s = float(re.search(r"start: ([\d.]+)", t).group(1)); self.path.with_suffix(".txt").write_text(f"{t0 - s:.4f}"); self.path.with_suffix(".log").unlink(); return t0 - s
if __name__ == "__main__":
    import laser_plansza as P, laser_warstwy as L, dsr_drive as d, struct
    g, p = P.g, P.p; views, names = sys.argv[1], sys.argv[2:]; O.mkdir(parents=True, exist_ok=True); d.main("focus"); P.find(); r = d.rect(d.window()); r = (r[0], r[1], min(r[2], 1920), min(r[3], 1080))
    PLACE = dict(p=((9.2, 7.0), (9.2, 0)), b=((12.5, 6.5), (12.5, 0)), i=((18.5, 6.5), (18.5, 0)), f=((26, 5), (0, 5)))   # (player ahead, side), (point he looks at)
    def use(n):
        ids = P.now if n == "now" else {**P.now, "lance": 200000000 + int(n[1:])} if n[0] == "t" else L.lab_ids(n)
        for s in P.CUES: [g.wr(a, struct.pack("<i", ids[s])) for a in P.tae[s]]
        for s in P.BUL: [g.wr(a + 4, struct.pack("<i", ids[s])) for a in P.bul[s]]
    for v in views:
        P.camera(P.at(*PLACE[v][0]), P.at(*PLACE[v][1])); flag, sec = (P.clip(3014), 11.3) if v == "f" else (P.clip(3015), 5.0)
        for n in names:
            use(n); g.set_hp(p, g.hp(p)[1]); g.warp(P.b, *P.B, P.YB); time.sleep(.25); F = Film(r, O / f"{v}_{n}.mkv"); time.sleep(.9); g.set_flag(flag); t = time.time()
            while g.flag(flag)[flag] and time.time() - t < 3: time.sleep(.002)
            t0 = time.time()
            while time.time() - t0 < sec: g.set_hp(p, g.hp(p)[1]); time.sleep(.05)
            print(f"   {v}_{n}: clip starts {F.stop(t0):.2f} s into the film", flush=True); time.sleep(.6)
    use("now")
