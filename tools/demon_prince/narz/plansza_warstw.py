"""plansza_warstw.py board|film [OUT] NAME ... - round 2 of the laser: preview board and video from the 60 fps films of laser_film.py.
board: one row per look, three tight crops (mouth, beam, impact; same moment, same angle) and the list of its layers.   film: the looks side by side with a caption, first in normal speed, then four times slower (mp4)."""
import subprocess, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from PIL import Image, ImageDraw, ImageFont; import laser_film as F
H = Path(__file__).resolve().parents[1]; O = H / "obrazy"; font = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf" if b else "C:/Windows/Fonts/arial.ttf", s)
CROP = dict(m=(1010, 285, 1650, 645), b=(20, 290, 740, 695), i=(60, 330, 700, 690)); TW, TH = 640, 360; HEAD = (("pysk", "m", "p", 2650), ("wiązka", "b", "p", 2650), ("trafienie w ziemię", "i", "i", 2650))   # name, box, film, ms after the start of the clip
LOOK = {"now": ("Teraz", "Laser z paczki", ["biały rdzeń", "żółta otulina", "mały błysk w pysku"], "Odrzucony."), "D": ("D", "Stara plansza", ["biała rura", "poświata", "ogień i skała na ziemi"], "Dla porównania."),
 "E": ("E", "Smoczy ogień", ["cienki biały rdzeń", "postrzępione płomienie wzdłuż wiązki", "języki ognia odrywają się w górę", "rzadki ciemny dym nad wiązką"], "Kolory i błysk z DS3, płomienie na wiązce to dodatek."),
 "F": ("F", "Zaćmienie", ["ciemna rura z krwistym brzegiem", "biała nić w środku", "kłęby czarnego dymu", "czerwony pierścień wokół pyska"], "Dodatek."),
 "G": ("G", "Dwie spirale", ["złota i czerwona wstęga oplatają nić", "ciemne przerwy między nimi", "wirujący pysk", "wir na ziemi"], "Dodatek."),
 "H": ("H", "Krwista błyskawica", ["ciemnoczerwona rura", "różowobiałe wyładowania", "migotanie pyska", "pęknięcia z błyskawic na ziemi"], "Dodatek."),
 "I": ("I", "Pulsy", ["cienka linia", "osobne krople ognia pędzą po niej", "pierścienie", "pysk bije w tym samym rytmie"], "Kolory z DS3, reszta to dodatek."),
 "J": ("J", "Płynna lawa", ["popękana ciemna skorupa", "żółty płyn w szczelinach", "krople spadają z wiązki", "bruzda i ściana ognia"], "Ściana ognia z DS3, reszta to dodatek."),
 "K": ("K", "Zaraza", ["fioletowy strumień", "kłęby fioletowego dymu", "blady rdzeń", "krople i parująca kałuża"], "Dodatek, nawiązuje do trucizny z pierwszej fazy."),
 "L": ("L", "Błękitny palnik", ["gładka niebieska rura", "rząd białych rombów w środku", "gaśnie tuż przed strzałem", "rozpada się na odłamki"], "Dodatek.")}
def best(v, n, ms, box):
    """the beam is a row of shots and dims between them: the brightest of five frames within 0.07 s, the same rule for every look"""
    from PIL import ImageStat; return max(F.frames(v, n, [ms - 67, ms - 33, ms, ms + 33, ms + 67], box), key=lambda im: sum(ImageStat.Stat(im).mean))
def wrap(d, t, f, w):
    o = [""]
    for x in t.split():
        if d.textlength(o[-1] + " " + x, f) > w and o[-1]: o.append(x)
        else: o[-1] = (o[-1] + " " + x).strip()
    return o
def board(out, names):
    L, T, G = 420, 54, 8; o = Image.new("RGB", (L + 3 * (TW + 6), T + len(names) * (TH + G)), (20, 20, 22)); d = ImageDraw.Draw(o)
    for c, (t, *_) in enumerate(HEAD): d.text((L + c * (TW + 6) + 10, 10), t, font=font(30, True), fill="white")
    for r, n in enumerate(names):
        y = T + r * (TH + G); a, b, layers, src = LOOK[n]; big = len(a) == 1; d.text((14, y + 2), a, font=font(76 if big else 40, True), fill="#ffc45a"); d.text((80 if big else 140, y + (30 if big else 8)), b, font=font(32, True), fill="white"); yy = y + 92
        for t in layers:
            for k, q in enumerate(wrap(d, t, font(23), L - 50)): d.text((40, yy), q, font=font(23), fill="white"); k or d.ellipse((18, yy + 9, 27, yy + 18), fill="#ffc45a"); yy += 28
            yy += 5
        for q in wrap(d, src, font(20), L - 30): d.text((16, yy + 4), q, font=font(20), fill="#a8a8b0"); yy += 24
        for c, (_, b, v, ms) in enumerate(HEAD): o.paste(best(v, n, ms, CROP[b]).resize((TW, TH), Image.LANCZOS), (L + c * (TW + 6), y))
    o.save(out, quality=91); print(out, o.size)
def film(out, names, view="p", cols=2, box=(0, 210, 1810, 690), span=(1.5, 3.6), slow=4):
    """grid of synchronised films; box = crop in the recording"""
    w, h = 960, 960 * (box[3] - box[1]) // (box[2] - box[0]) // 2 * 2; a, fc = [], []
    for i, n in enumerate(names): a += ["-ss", f"{F.start(view, n) + span[0]:.3f}", "-t", f"{span[1] - span[0]:.3f}", "-i", str(F.O / f"{view}_{n}.mkv")]; t = LOOK[n]; fc.append(f"[{i}:v]crop={box[2] - box[0]}:{box[3] - box[1]}:{box[0]}:{box[1]},scale={w}:{h},drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='{t[0]}  {t[1]}':x=16:y=12:fontsize=40:fontcolor=white:borderw=4:bordercolor=black,setpts=PTS-STARTPTS[v{i}]")
    lay = "|".join(f"{(i % cols) * w}_{(i // cols) * h}" for i in range(len(names))); grid = "".join(f"[v{i}]" for i in range(len(names))) + (f"xstack=inputs={len(names)}:layout={lay}:fill=black" if len(names) > 1 else "null")
    fc.append(grid + "[g]"); fc.append(f"[g]split[g1][g2];[g2]setpts={slow}*PTS,drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':text='zwolnione {slow}x':x=w-tw-20:y=h-th-16:fontsize=34:fontcolor=yellow:borderw=4:bordercolor=black[s];[g1][s]concat=n=2:v=1[o]")
    q = subprocess.run([F.FF, "-y", "-loglevel", "error", *a, "-filter_complex", ";".join(fc), "-map", "[o]", "-r", "60", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], capture_output=True, text=True); print(out, q.stderr[-600:] or f"{Path(out).stat().st_size // 1024} KB")
if __name__ == "__main__": m, out, *n = sys.argv[1:]; board(O / out, n) if m == "board" else film(O / out, n)
