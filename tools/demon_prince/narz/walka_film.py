"""walka_film.py film NAME SEC            - films the game window at 60 fps beside a running fight script (obrazy/film/w_<NAME>.mkv, .txt = clock time of its first frame)
walka_film.py spis NAME DIR             - what the demons did (animation, time in the film) and every hit of the player, from DIR/stan.csv + trafienia.txt of nagraj.py
walka_film.py klatki NAME DIR ANIM[,ANIM] OUT.jpg [MS,MS,...]  - contact sheet: the first use of each animation at the given ms after its start
walka_film.py plynnosc NAME DIR ANIM... - frames per second while these animations run, against the rest of the fight: repeated pictures in the 60 fps film (a frame the game did not finish shows twice)"""
import csv, subprocess, sys, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); import laser_film as F
H = Path(__file__).resolve().parents[1]; O = H / "obrazy"; WHO = {"502001": "in Pain", "502002": "from Below"}
def anims(name, d):
    """[(film second, who, animation, length)]"""
    s = float((F.O / f"w_{name}.txt").read_text()); t0 = float((O / d / "t0.txt").read_text()); L = {}; out = []
    for r in csv.DictReader(open(O / d / "stan.csv", encoding="utf-8")):
        if r["who"] == "player" or r["anim"] in ("", "-1"): continue
        k = r["who"]; ms = int(r["ms"]); start = ms - int(r["t_anim"])
        if k in L and L[k][2] == r["anim"] and abs(L[k][4] - start) < 60: L[k][3] = ms - start
        else: L[k] = [0, k, r["anim"], 0, start]; L[k][0] = t0 + start / 1000 - s; out.append(L[k])
    return [tuple(x[:4]) for x in out], t0 - s
def grab(name, times, box=None):
    from PIL import Image; import io; out = []
    for t in times: q = subprocess.run([F.FF, "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(F.O / f"w_{name}.mkv"), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout; im = Image.open(io.BytesIO(q)).convert("RGB"); out.append(im.crop(box) if box else im)
    return out
if __name__ == "__main__":
    m, name, *a = sys.argv[1:]
    if m == "film":
        import mem, dsr_drive as d; r = d.rect(d.window()); f = F.Film((r[0], r[1], min(r[2], 1920), min(r[3], 1080)), F.O / f"w_{name}.mkv"); end = time.time() + float(a[0]); stop = F.O / f"w_{name}.STOP"; stop.unlink(missing_ok=True)
        while time.time() < end and not stop.exists(): time.sleep(.2)
        s = -f.stop(0); (F.O / f"w_{name}.txt").write_text(f"{s:.3f}"); print("film", name, "from", time.strftime("%H:%M:%S", time.localtime(s)))
    elif m == "spis":
        A, off = anims(name, a[0]); print(" ".join(f"{t:.1f}:{WHO[w]} {n}({l / 1000:.1f}s)" for t, w, n, l in A if n[0] in "34" and l > 300)); print("hits:"); print("\n".join(l[:120] for l in (O / a[0] / "trafienia.txt").read_text(encoding="utf-8").splitlines()))
    elif m == "klatki":
        from PIL import Image, ImageDraw; A, _ = anims(name, a[0]); want = a[1].split(","); M = [int(x) for x in a[3].split(",")]; W = 450; rows = [next((x for x in A if x[2] == n and x[3] > 500), None) for n in want]; o = Image.new("RGB", (W * len(M), 234 * len(want)))
        for j, x in enumerate(rows):
            if not x: print("not used:", want[j]); continue
            for i, im in enumerate(grab(name, [x[0] + ms / 1000 for ms in M])): im = im.resize((W, 234), Image.LANCZOS); ImageDraw.Draw(im).text((4, 3), f"{x[2]} +{M[i]} ({x[0] + M[i] / 1000:.1f} s)", fill="cyan"); o.paste(im, (i * W, j * 234))
        o.save(a[2], quality=88); print(a[2])
    elif m == "plynnosc":
        import numpy as np; q = subprocess.Popen([F.FF, "-loglevel", "error", "-i", str(F.O / f"w_{name}.mkv"), "-vf", "crop=1400:560:200:130,scale=280:112,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE); n = 280 * 112; prev = None; same = []
        while len(b := q.stdout.read(n)) == n: x = np.frombuffer(b, "u1").astype(int); same.append(prev is not None and abs(x - prev).mean() < .02); prev = x
        same = np.array(same); A, _ = anims(name, a[0]); mask = np.zeros(len(same), bool)
        for t, w, k, l in A:
            if k in a[1:]: i, j = int(t * 60), int((t + l / 1000) * 60); mask[max(i, 0):j] = True; s = same[max(i, 0):j]; print(f"  {k} at {t:.1f} s, {l / 1000:.1f} s long: {60 * (1 - s.mean()):.1f} new pictures a second, longest standstill {max((len(z) for z in ''.join('1' if v else '0' for v in s).split('0')), default=0) + 1} frames") if len(s) > 20 else None
        print(f"during {a[1:]}: {60 * (1 - same[mask].mean()) if mask.any() else 0:.1f} fps, rest of the film: {60 * (1 - same[~mask].mean()):.1f} fps")
