"""plansza_lasera.py - preview boards for the player from the recordings of laser_plansza.py: obrazy/plansza_lasera.jpg (rows DS3, now, A-D; columns charge, beam from the side, impact)
and obrazy/plansza_lasera_<A-D>.jpg (six moments of one look). MOMENTS = view, ms after the clip start."""
import sys; from pathlib import Path; from PIL import Image, ImageDraw, ImageFont
H = Path(__file__).resolve().parents[1]; O = H / "obrazy"; F = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf" if b else "C:/Windows/Fonts/arial.ttf", s)
W, HH = 640, 332; COLS = (("ładowanie", "s", 1750), ("wiązka z boku", "s", 2500), ("uderzenie w ziemię", "i", 2583))
SIX = (("1. ładowanie", "s", 1750), ("2. wystrzał", "s", 2166), ("3. wiązka z boku", "s", 2500), ("4. uderzenie w ziemię", "i", 2583), ("5. omiatanie, widok gracza", "f", 4500), ("6. koniec omiatania", "f", 8875))
TXT = {"DS3": ("DS3", "Oryginał (z nagrania).\nTo wzór, inne miejsce\ni inna kamera."), "now": ("Teraz", "Laser, który masz\nw paczce. Odrzucony:\nza słaby."),
       "A": ("A", "Jak w DS3: błysk przy\nwystrzale, światło na\nziemi i na demonie, kule\nognia w miejscu trafienia.\nRozmiary i czasy z DS3,\njasność dobrana w grze."),
       "B": ("B", "Małe słońce: najjaśniejszy,\nszeroka poświata, oślepiający\nbłysk w pysku, prawie bez\nognia na ziemi.\nDodatek, tego nie ma w DS3."),
       "C": ("C", "Rozrywa ziemię: słup ognia,\nkamienie, iskry, dym\ni skała, która jeszcze\nchwilę się żarzy.\nOgień jak w DS3, reszta\nto dodatek."),
       "D": ("D", "Wszystko naraz: blask z B\ni ziemia z C, do tego\npierścienie biegnące\npo wiązce. W większości\ndodatek.")}
def near(v, n, ms): return Image.open(min((O / "lw" / f"{v}_{n}").glob("*.jpg"), key=lambda f: abs(int(f.stem) - ms)))
def tile(sheet, c, r): im = Image.open(H / "ref" / sheet); return im.crop((605 * c, 340 * r, 605 * c + 592, 340 * r + 336))
DS3 = [("laser_hd1.jpg", 0, 0), ("laser_hd1.jpg", 0, 1), ("laser_hd2.jpg", 0, 1)]
def text(d, xy, t, size, bold=False, fill="white"): d.multiline_text(xy, t, font=F(size, bold), fill=fill, spacing=6, stroke_width=3, stroke_fill="black")
def overview():
    L, T = 330, 50; rows = ["DS3", "now", "A", "B", "C", "D"]; o = Image.new("RGB", (L + 3 * (W + 4), T + len(rows) * (HH + 6)), (22, 22, 24)); d = ImageDraw.Draw(o)
    for c, (t, _, _) in enumerate(COLS): text(d, (L + c * (W + 4) + 10, 9), t, 28, True)
    for r, n in enumerate(rows):
        y = T + r * (HH + 6); a, b = TXT[n]; text(d, (14, y + 10), a, 64 if len(a) == 1 else 46, True, "#ffc45a"); text(d, (14, y + 100), b, 23)
        for c, (_, v, ms) in enumerate(COLS): o.paste((tile(*DS3[c]) if n == "DS3" else near(v, n, ms)).resize((W, HH), Image.LANCZOS), (L + c * (W + 4), y))
    o.save(O / "plansza_lasera.jpg", quality=90); print(O / "plansza_lasera.jpg", o.size)
def one(n):
    w, h, T = 960, 497, 70; o = Image.new("RGB", (2 * w + 6, T + 3 * (h + 6)), (22, 22, 24)); d = ImageDraw.Draw(o); a, b = TXT[n]; text(d, (14, 2), a, 56, True, "#ffc45a"); text(d, (80, 20), b.replace("\n", " "), 24)
    for i, (t, v, ms) in enumerate(SIX): x, y = (i % 2) * (w + 6), T + (i // 2) * (h + 6); o.paste(near(v, n, ms).resize((w, h), Image.LANCZOS), (x, y)); text(d, (x + 420, y + 8), t, 28, True)
    o.save(O / f"plansza_lasera_{n}.jpg", quality=90); print(O / f"plansza_lasera_{n}.jpg", o.size)
if __name__ == "__main__": overview(); [one(n) for n in "ABCD"]
