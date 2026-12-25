"""klatki_podglad.py THEME ... - frames for the player's page GRACZ/PODGLAD/index.html (built by the main thread): klatki/<theme>/<variant>/000.jpg ... every 40 ms, 640 wide, all variants from the same moment of the attack, and klatki/<theme>.json
(tytul, ms, od = seconds after the start of the clip, rani = when the attack hurts, from the TAE events). Cut from the 60 fps films of laser_film.py / efekty_film.py. The page draws the frames, no video file."""
import json, shutil, subprocess, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); import laser_film as F, plansza_warstw as B
H = Path(__file__).resolve().parents[1]; P = H.parents[2] / "GRACZ/PODGLAD/klatki"; LAS = ["now", "D", *"EHIJ"]; vid = lambda n: "teraz" if n == "now" else n   # F, G, K, L rejected by the player on 12-25: out of the JSON, their frames stay in the folders
def panels(*rows):
    """rows = lists of (film view, crop box in the film, width, height) side by side, rows on top of each other -> inputs, filter"""
    views = list(dict.fromkeys(v for r in rows for v, *_ in r)); used = {v: 0 for v in views}; cnt = {v: sum(v == q for r in rows for q, *_ in r) for v in views}; fc = [f"[{i}:v]fps=25,split={cnt[v]}" + "".join(f"[{v}{k}]" for k in range(cnt[v])) for i, v in enumerate(views)]; R = []
    for j, r in enumerate(rows):
        C = []
        for i, (v, (x, y, x2, y2), w, h) in enumerate(r): fc.append(f"[{v}{used[v]}]crop={x2 - x}:{y2 - y}:{x}:{y},scale={w}:{h}:flags=lanczos[c{j}{i}]"); used[v] += 1; C.append(f"[c{j}{i}]")
        fc.append("".join(C) + (f"hstack=inputs={len(C)}" if len(C) > 1 else "null") + f"[r{j}]"); R.append(f"[r{j}]")
    fc.append("".join(R) + (f"vstack=inputs={len(R)}" if len(R) > 1 else "null") + "[o]"); return views, ";".join(fc)
THEMES = dict(   # title, note, films, start s, length s, hurts, layout, variants (film name, id, name, description, ds3)
    laser=("Demon Prince: laser z boku", "U góry wiązka, na dole pysk i miejsce trafienia.", 1.6, 2.6, [[2.1, 3.33]], panels([("p", (20, 310, 843, 670), 640, 280)], [("p", (1090, 260, 1567, 680), 320, 280), ("i", (90, 270, 567, 690), 320, 280)]), LAS),
    laser_gracz=("Demon Prince: długi laser z oczu gracza", "Omiatanie na boki, gracz stoi 26 m przed demonem.", 1.6, 8.4, [[2.6, 9.07]], panels([("f", (200, 60, 1520, 802), 640, 360)]), [n for n in LAS if n != "D"]))
DS3 = dict(laser=("laser_hd1.jpg", 2, [(0, 1)]), laser_gracz=("laser_hd2.jpg", 2, [(0, 0)]), meteor=("meteory_651.4_0.25s.jpg", 3, [(2, 0), (0, 1)]), salwa=("kule_640.6_0.4s.jpg", 3, [(1, 2)]), odskok=("fala_skoku_178.4_0.2s.jpg", 3, [(0, 1), (0, 2)]), przemiana=("przemiana_152_1.5s.jpg", 4, [(1, 3), (2, 3)]),
           pazury=("ds102.jpg", 3, [(1, 2), (2, 2)]), trucizna=("ds76.jpg", 3, [(1, 3), (2, 3)]), trucizna_linia=("ds76.jpg", 3, [(2, 2)]), trucizna_oddech=("ds76.jpg", 3, [(0, 3)]))   # still pictures from the recording of DS3: sheet, columns, tiles (column, row); there is no frame sequence of it
def ds3(theme):
    from PIL import Image; f, cols, tiles = DS3[theme]; im = Image.open(H / "ref" / f); w = (im.width if im.width == 1344 else 1211) / cols; h = w * 9 / 16; o = Image.new("RGB", (640, 360 * len(tiles)))
    for k, (c, r) in enumerate(tiles): o.paste(im.crop((int(c * w) + 2, int(r * h) + 2, int((c + 1) * w) - 12, int((r + 1) * h) - 6)).resize((640, 360), Image.LANCZOS), (0, 360 * k))
    o.save(P / theme / "ds3.jpg", quality=88)
def one(theme, box): return panels([(theme, box, 640, 360)])
OLD, WAS, IN = "Przed 24 grudnia", "Do 25 grudnia", " (w paczce)"; SAME = "Bez zmian: jest w nim dość warstw."
TEXT = dict(   # the other effects: version of efekty_film.py -> name, description
    pazury=dict(przed=(OLD, "szeroka żółta wstęga"), teraz=(WAS, "jedna cienka smuga"), **{"1": ("Trzy cięcia" + IN, "warstwy: trzy osobne ogniste cięcia, ciemny dym za nimi, krople ognia, światło na ziemi. Dodatek.")}),
    meteor=dict(teraz=(WAS, "gładki ogon, mały wybuch"), **{"1": ("Skała w ogniu", "warstwy: podarty ogon z płomieni, czarny dym zostaje na niebie, spadają iskry, przy wybuchu krąg ognia, roztopiony krater i słup dymu. Ogon z pasm ognia i błysk jak w DS3, dym i krater to dodatek."), "2": ("Pęk smug", "warstwy: cztery osobne płonące smugi, biała głowa z gwiazdą, światło na ziemi. Pęk smug jak w DS3. Wybuch bez zmian. Zachowany na wszelki wypadek."), "3": ("Skała ze smugami" + IN, "coś pomiędzy: czytelna skała z żarzącymi się pęknięciami, podarty ogień za nią, dwie cienkie smugi, lżejszy dym, krąg ognia i krater przy wybuchu. Skała i krater to dodatek.")}),
    salwa=dict(teraz=("W paczce", "gładkie smugi"), **{"1": ("Płonące pociski", "warstwy: podarty ogon z płomieni, dym, jasna głowa, spadające iskry. Dodatek.")}),
    trucizna=dict(przed=(OLD, "białe kłęby"), teraz=(WAS, "przygaszony fiolet i iskry"), **{"1": ("Mocniejszy fiolet", "te same warstwy, ale dym kryje tło i trzyma kolor. Kolor dobrany na oko do DS3. Zachowany na wszelki wypadek."), "2": ("Złamany delikatnie" + IN, "to samo co „Mocniejszy fiolet”, ale fiolet jest bledszy, w środku jaśniejszy, i dochodzi trochę szarobiałego dymu. Kolor na oko."), "3": ("Złamany wyraźniej", "jeszcze więcej jasnego dymu i prawie biały środek, najbliżej zdjęcia z DS3. Kolor na oko.")}), odskok=dict(teraz=("W paczce", SAME)), przemiana=dict(teraz=("W paczce", SAME)))
TEXT["trucizna_linia"] = TEXT["trucizna_oddech"] = TEXT["trucizna"]
for k, title, note, od, sec, hurts, box in (("pazury", "Demon Prince: cios pazurami", "Gracz stoi z boku, 9 m od demona.", .5, 1.6, [[.87, 1.03]], (440, 250, 1400, 790)), ("trucizna", "Demon Prince: plucie trucizną", "Pierwsza faza. Chmury zostają na ziemi.", 1.0, 4.0, [], (0, 90, 1400, 878)),
    ("trucizna_linia", "Demon Prince: linia wybuchów trucizny", "Pierwsza faza.", 1.6, 3.0, [], (0, 130, 1300, 862)), ("trucizna_oddech", "Demon Prince: oddech trucizną", "Pierwsza faza.", 2.2, 4.2, [], (330, 120, 1430, 738)), ("przemiana", "Demon Prince: przemiana", "Końcówka: tlenie się i wybuch, w którym wstaje.", 14.5, 7.0, [], (200, 20, 1720, 876)),
    ("meteor", "Demon Prince: meteor i wybuch", "Meteor spada obok gracza, demon jest poza kadrem.", 7.0, 4.0, [[7.8, 8.05]], (500, 0, 1810, 736)), ("salwa", "Demon Prince: kule przy łapach i salwa", "", 2.4, 6.4, [], (0, 0, 1674, 942)), ("odskok", "Demon Prince: odskok w tył z ogniem", "", 1.2, 3.6, [], (100, 0, 1774, 942))): THEMES[k] = (title, note, od, sec, hurts, one(k, box), list(TEXT[k]))
def export(theme):
    title, note, od, sec, hurts, (views, fc), names = THEMES[theme]; out = []; n = round(sec / .04)
    for name in names:
        if not all((F.O / f"{v}_{name}.txt").exists() for v in views): print("   no film:", theme, name); continue
        d = P / theme / vid(name); shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True); a = []
        for v in views: a += ["-ss", f"{F.start(v, name) + od:.3f}", "-t", f"{sec + .2:.3f}", "-i", str(F.O / f"{v}_{name}.mkv")]
        q = subprocess.run([F.FF, "-y", "-loglevel", "error", *a, "-filter_complex", fc, "-map", "[o]", "-frames:v", str(n), "-start_number", "0", "-q:v", "4", str(d / "%03d.jpg")], capture_output=True, text=True); k = len(list(d.glob("*.jpg"))); assert k == n, (theme, name, k, n, q.stderr[-300:])
        if theme in TEXT: out.append(dict(id=vid(name), nazwa=TEXT[theme][name][0], opis=TEXT[theme][name][1], ds3=False, n=k, rani=hurts)); continue
        _, b, layers, src = B.LOOK[name]; out.append(dict(id=vid(name), nazwa="Do 25 grudnia" if name == "now" else "D: Stara plansza (druga wersja)" if name == "D" else f"{name}: {b}" + (" (w paczce)" if name == "E" else ""), opis="warstwy: " + ", ".join(layers) + ". " + src, ds3=False, n=k, rani=hurts))
    (P / f"{theme}.json").write_text(json.dumps(dict(tytul=title, uwaga=note, ms=40, od=od, warianty=out), ensure_ascii=False, indent=1), encoding="utf-8"); ds3(theme); print(theme, [(o["id"], o["n"]) for o in out], sum(f.stat().st_size for f in (P / theme).rglob("*.jpg")) // 2 ** 20, "MB")
if __name__ == "__main__":
    for t in sys.argv[1:]: export(t)
