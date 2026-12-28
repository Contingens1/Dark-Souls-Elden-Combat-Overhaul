# Testy: co masz zrobić

Stan: 2026-12-27, wersja 0.7.4. **Jedyna lista testów.** Tu jest tylko to, czego potrzeba od Ciebie.
Tło i wpisy logu (dla Claude): [TESTY_TECH.md](TESTY_TECH.md). Zaliczone i dawne: [TESTY_HISTORIA.md](TESTY_HISTORIA.md).

| Nr | Co | Czas | Kiedy |
|---|---|---|---|
| **50** | **Przejście gry we dwoje na 0.7.4** (instalacja, co-op, bossowie) | ile chcecie | teraz, najważniejsze |
| 32 | **Własne ognisko** | 5 min | teraz |
| 33 | **Bossowie: uczciwe fale, szybsze tempo** | 20 min | teraz |
| 34 | **Bicze w ataku z wyskoku** | 5 min | teraz |
| 36 | **Skok w bok przy namierzeniu** | 3 min | teraz |
| 37 | **Capra Demon: komplet ruchów Omenkillera i nowe AI** | 10 min | teraz |
| 38 | **Gaping Dragon: spójne ruchy i fala w chwili lądowania** | 10 min | teraz |
| 40 | **Nowa arena Capra Demona** | razem z 37 | teraz |
| 39 | **Stray Demon i Asylum Demon bez przeskoków** (propozycja) | 8 min | gdy będzie czas |
| 41 | **Kaiden w Undead Burg** | 10 min | teraz |
| 42 | **Devonia: mgła nad ogniskiem** | 5 min | teraz |
| 43 | **Ognisko przed Bed of Chaos** | 3 min | teraz |
| 44 | **Trudniejszy Pinwheel** | 10 min | teraz |
| 45 | **Axe of Gwynfrey jako Twoja broń** | 15 min | teraz |
| 22 | **Demon Prince: druga faza i efekty (laser i meteory)** | 20 min | teraz |
| 1k | **Kamera: nagrać próby w obu grach** | 25 min | później, gdy będzie czas |
| – | **Linux: nowe okno moda (0.7.3)** | 10 min | teraz, gdy będziesz na Linuksie |
| 1e | Gdy pad znowu przestanie działać: sprawdzenie przed restartem | 2 min | kiedy się zdarzy |

Od 19.12 skoki, lądowania i przeskok stóp (dawne 1zk, 1zh, 25) Claude sprawdza sam w grze. Teleport z panelu (24) odpada: to tylko menu debugowania.
Jeśli po 19.12 skoki albo ataki z wyskoku wyglądają gorzej: zamknij grę, uruchom `GRACZ\uruchom\przelacz_skoki.bat`, wybierz `1` (stara wersja), porównaj; `2` wraca do nowej. Napisz, która lepsza.

## TERAZ

### 50. Przejście gry we dwoje na 0.7.4 (najważniejsze)
Gracie normalnie, od początku, bez panelu i bez teleportów. Wszystkie testy niżej (22, 32-45) sprawdzacie wtedy po drodze; osobno robisz je tylko, gdy chcesz.

**Instalacja (oboje, ok. 10 min)**
1. Pobierzcie 0.7.4 z GitHuba i rozpakujcie do nowego folderu. Uruchomcie `Setup.bat`, wybierzcie **Normal**, nic nie zmieniajcie, „Zapisz”.
2. Pobierzcie Seamless Co-op (<https://www.nexusmods.com/darksoulsremastered/mods/899>), oboje tę samą wersję, i rozpakujcie do osobnego folderu. W `SeamlessCoop\ds1sc_settings.ini` to samo hasło, `allow_invaders = 0`, `serverless_features = 0`.
3. **Uruchamiajcie oboje** `setup\Launch_SeamlessCoop_with_logs.bat` w folderze moda (to samo co „Uruchom co-op” w oknie, tylko z zapisem błędów). Za pierwszym razem wklejcie w czarnym oknie ścieżkę do folderu SC.
4. **Skok:** na padzie L3. Na klawiaturze klawisz „Skok” z ustawień gry (spacja), o ile przewrót ma tam inny klawisz. Kto ma przewrót pod spacją (tak jest domyślnie), skacze `J` albo jednym kliknięciem zmienia klawisz przewrotu w oknie moda (strona „Gra”, pod wyborem trybu; gra musi być wyłączona).
5. Na pierwszą sesję bez modów graficznych. Dołóżcie je później na stronie „Mody graficzne” w oknie moda, najlepiej po jednym.

**Gdy coś jest nie tak:** od razu `F8`, zapiszcie miejsce i godzinę. Potem skopiujcie `bin\er_engine.log` od obu osób, zanim ktoś uruchomi grę ponownie.

**Na co patrzeć**

| Gdzie | Co |
|---|---|
| wszędzie | czy ktoś zawisa w powietrzu po skoku ze schodów albo z drabiny (dawniej Anor Londo); czy skoki i uniki drugiej osoby wyglądają normalnie; czy gra się nie zacina |
| każdy boss | czy gość widzi ten sam pasek życia i tę samą drugą fazę; czy walka nie jest za łatwa we dwoje; czy po wygranej oboje mają bossa zaliczonego |
| Undead Asylum | Asylum Demon: fala w chwili lądowania, jeden przewrót wystarcza |
| Undead Burg | Taurus Demon: krótka fala topora; Kaiden na placu z psami (41); Capra Demon i jego arena (37, 40) |
| Undead Parish, Depths | Dragonslayer Armour na moście; Gaping Dragon (38) |
| Quelaag's Domain | wybuch jako fala ognia (33) |
| Sen's Fortress | Devonia na dachu i mgła nad ogniskiem (42) |
| Anor Londo | Ornstein i Smough (33); Gwynfrey i jego topór: czy dostaje go też gość (45) |
| Catacombs, Tomb of the Giants | Pinwheel (44); Nito (33) |
| Demon Ruins, Lost Izalith | Demon Prince (22), Firesage, Centipede Demon: lawa nie rani w walce (51), nowe ognisko (43), łagodniejsze światło |
| Crystal Cave, The Abyss | Seath i Four Kings (33) |

**Oddajesz:** przy każdym bossie jedno słowo (za łatwy / dobry / za trudny), a poza tym tylko to, co było źle: gdzie, kto był hostem, log. Z tego układam 1.0.

### 51. Centipede Demon i tupnięcia (poprawki z nocy 27.12)
- **Uruchom:** `GRACZ\uruchom\poprawki_27_12.bat`. To wersja 0.7.4 z panelem do testów (`M` teleport, `9` bossowie wracają, `3` nieśmiertelność).
- **Centipede Demon** (`M`, Demon Ruins: Bonfire 3):
  1. W czasie walki stań w lawie na arenie: nie powinna zabierać życia. Po wczytaniu gry po zwycięstwie lawa pali jak dawniej.
  2. Skok w górę: jest niższy. Zostawić, czy ma być jeszcze niższy albo taki jak przedtem?
- **Tupnięcie Ordovisa, Devonii i Gwynfrey:** stań tuż przy nodze i daj się trafić. Jedno tupnięcie ma zabrać życie najwyżej dwa razy: raz stopa, raz kolce. Z dalsza trafiają tylko kolce, raz. Kolce mają lecieć tak samo jak przedtem: przewrót w dobrą stronę omija, w złą nie.
- **Oddajesz:** lawa dobrze / źle; skok: zostaje / niżej / jak dawniej; tupnięcie: za słabe / dobre / za mocne.

### 52. Old Demon King przed Bed of Chaos (pierwszy rzut oka, port w budowie)
- **Uruchom:** `GRACZ\uruchom\old_demon_king.bat`, `M`, Lost Izalith: Bonfire 3 (nasze ognisko w małej wieży, ok. 45 m przed mgłą bossa).
- **Co powinno się stać:** na środku areny stoi Old Demon King. Drzewo nie atakuje. Dopóki płoną obie kule, on jest mocniejszy; każda rozbita kula go osłabia. Po jego śmierci drzewo się otwiera i dobijasz robaka jak w zwykłej grze.
- **Popatrz na:** wygląd i kolor, ruchy i dźwięki, czy trafia wtedy, gdy młot Cię dotyka, przemianę przy ok. 70 % życia (zapala się) i wielki wybuch przy ok. 15 % (potem ledwo stoi), czy nie spada i nie utyka.
- **Jeszcze nie ma:** własnej muzyki (gra motyw Bed of Chaos) i ciemnego, wypalonego ciała pod koniec walki. Obrażenia i życie są na razie zgadywane.
- **Oddajesz:** czy taki boss w tym miejscu Ci się podoba (tak / nie / co zmienić) i co wygląda źle.

### Najpierw obejrzyj (10 min, bez gry)
**Otwórz:** `GRACZ\PODGLAD\index.html` (dwuklik). Lasery, wybuchy i ruchy bossów grają tam obok siebie, ze zwolnieniem i klatka po klatce. Jest też arena przed i po oraz lista zmian u bossów. Część odpowiedzi możesz dać już stąd, bez grania. Laser, meteor, pazury i truciznę już wybrałeś.
**Nowe od 25.12, 15:00:** truciznę złamaną bielą i meteor pośredni masz obok starych wersji; doszły ruchy Capra Demona, Gaping Dragona i Stray Demona przed i po.
**Fale (sekcja z falami):** wybrane 25.12. Quelaag, Stray Demon i Four Kings mają falę z żarem, Smough i wielki Ornstein spokojniejszą falę piorunów. Na stronie to wersja „Nowa fala”. Oceniasz ją w grze, test 33.

### Zamiast grania: wszystkie próby za jednym razem, samemu (ok. 100 min)
**Uruchom:** `GRACZ\uruchom\poprawki_27_12.bat`. To wersja 0.7.4 z panelem do testów; `normal.bat` bez zmian. `M` = teleport do ogniska.
Wersje 0.6.0-0.7.4 są na GitHubie jako prerelease. Te testy decydują, co poprawić przed 1.0.
Przy numerach 22, 32–34, 36–38 i 40–43 niżej możesz zamiast podanego pliku użyć tego jednego. Wyjątek: drugie ognisko przy Andre z testu 32 jest tylko w `wszystko_proba.bat`. Pokonani bossowie, także Demon Prince i Kaiden, wracają po klawiszu `9`.
Możesz iść po kolei albo wybrać, co chcesz. Szczegóły każdego punktu są niżej, pod numerem testu.

| Gdzie (`M`) | Co sprawdzić | Test |
|---|---|---|
| Undead Burg, w dół na plac z psami | Kaiden w nowym miejscu; namierz go, biegnij w bok i skocz; potem Whip albo Notched Whip: lekki i silny atak z wyskoku | 41, 36, 34 |
| Catacombs, na sam dół | Pinwheel: trudniejszy | 44 |
| Undead Parish | drugie ognisko przy schodach, tylko w `wszystko_proba.bat` | 32 |
| Undead Burg, arena Capra Demona | nowa, szersza arena, schody i kamera; jego ruchy i kombinacje | 40, 37 |
| Depths, Gaping Dragon | ruchy, skok i fala przy lądowaniu, upadek na brzuch z szarżą | 38 |
| Quelaag's Domain | wybuch Quelaag jako fala ognia | 33 |
| Demon Ruins: Bonfire 1 | Ceaseless Discharge: ramię po uderzeniu już nie rani | 33 |
| Demon Ruins: Bonfire 1, za Ceaseless Discharge (najpierw go pokonaj) | Demon Prince: raz wersja z laserem, raz z meteorami; drugi wygląd lasera w `wszystko_proba_laser_D.bat` | 22 |
| Sen's Fortress, dach | mgła w wyrwie nad ogniskiem u Devonii | 42 |
| Lost Izalith: Bonfire 2 | nowe ognisko w małej wieży przed Bed of Chaos | 43 |
| Anor Londo: Interior | Ornstein i Smough, druga faza (najważniejsze z testu 33); potem Gwynfrey i jego topór jako nagroda | 33, 45 |
| Tomb of the Giants: Nito | krzyk Nito jako fala | 33 |
| Crystal Cave: Seath | kryształy Seatha jako fala | 33 |

- Klawisze pomocnicze: `9` przywraca pokonanych bossów, `3` nieśmiertelność, `4` zabijanie jednym ciosem, `F8` zapis logu, gdy coś jest nie tak.
- **Oddajesz:** przy każdym numerze „wchodzi do gry”, „popraw: co” albo „nie”.
- Osobny skrót tylko do porównania: drugi laser Demon Prince (`wszystko_proba_laser_D.bat`).


### 32. Własne ognisko (próba, do decyzji)
- **Uruchom:** `GRACZ\uruchom\ognisko_proba.bat` (zwykła gra z jednym dodanym ogniskiem; `normal.bat` bez zmian).
- **Zrób:** `M`, Undead Parish. Drugie ognisko stoi 4 m dalej, przy schodach w górę. Rozpal je, odpocznij, zgiń gdzieś w pobliżu.
- **Oddajesz:** czy zachowuje się jak zwykłe ognisko i przy których bossach chcesz takie mieć.

### 33. Bossowie z podstawki: uczciwe fale, szybsze tempo (próba, do decyzji)
- **Uruchom:** `GRACZ\uruchom\bossy_proba.bat` (zwykła gra ze zmienionymi bossami; `normal.bat` bez zmian). Zwykła postać, szybki albo średni przewrót.
- **Zasada fal (Twoja, z 25.12):** przewrót **w stronę bossa**, w chwili gdy fala do Ciebie dochodzi, omija ją. Przewrót od bossa, za wczesny albo spóźniony obrywa. W bok bywa czysto, jeśli nie oddala od bossa. Wyjątek: stojąc na skraju zasięgu, możesz się wyturlać poza falę. Tak samo działa to u Quelaag, Stray Demona, Four Kings, Smougha, wielkiego Ornsteina, Nito i Seatha.
- **Ornstein i Smough, druga faza (najważniejsze):** gdy zostaje sam Smough albo sam wielki Ornstein, czekaj na wyskok i siad. Zamiast stojącej kuli rozchodzi się po ziemi fala piorunów. Spróbuj kilka razy przewrotu do bossa i kilka razy od niego.
- **Tempo** jest już włączone domyślnie (Twoja decyzja z 25.12); w Easy bossowie zostają oryginalni. Tu oceniasz tylko, czy nie jest za szybko albo za wolno. Obaj są w drugiej fazie o 15% szybsi, częściej łączą ciosy i mniej spacerują. Wielki Ornstein nie powtarza w kółko tego samego siadu.
- **Quelaag (`M`, Quelaag's Domain):** gdy szykuje wybuch, spróbuj obu przewrotów, z ok. 5 m i tuż przy niej. Przy samym jej ciele przewrót nie ma dokąd polecieć, więc okienko jest krótsze: sprawdź, czy nie za trudne.
- **Ceaseless Discharge (`M`, Demon Ruins: Bonfire 1):** gdy wali ramieniem w półkę, przeturlaj się w chwili uderzenia. Leżące ramię nie powinno już ranić po przewrocie.
- **Gravelord Nito (`M`, Tomb of the Giants) i Seath w Crystal Cave:** krzyk Nito i uderzenie kryształami Seatha to teraz fala idąca od bossa zamiast długo stojącej kuli. Przeturlaj się w stronę bossa, gdy fala do Ciebie dochodzi. Po fali Seatha kryształy stoją jeszcze kilka sekund i ranią, tak jak w zwykłej grze. Po udanym przewrocie do niego lądujesz w ich środku (w próbie 80-115 punktów życia), więc od razu wybiegnij.
- **Przy okazji, jeśli trafisz:** Stray Demon i Four Kings mają tę samą falę co Quelaag; wychodzi teraz spod bossa albo tuż przed nim, a nie kilka metrów dalej. Przy wybuchu Stray Demona dookoła siebie przewrót do niego zacznij tuż przed uderzeniem broni: omija wtedy i broń, i falę. Moonlight Butterfly i Centipede Demon mają krótki wybuch; u Moonlight Butterfly zwróć uwagę, czy obrażenia wchodzą razem z błyskiem (tego jednego nie udało się obejrzeć). Artorias zostaje taki, jak go przerobiłeś.
- **Oddajesz:** czy przewrót do bossa omija falę, a od bossa nie; czy okienko jest za krótkie, dobre czy za długie (osobno z bliska i z kilku metrów); czy obraz zgrywa się z obrażeniami; czy tempo jest za duże, dobre czy za małe (osobno Smough, Ornstein, Quelaag).

### 37. Capra Demon: komplet ruchów Omenkillera
- **Uruchom:** `GRACZ\uruchom\wszystko_proba.bat` (albo tylko Capra i Gaping: `capra_proba.bat`). `M`, Undead Burg, potem na arenę.
- **Co się zmieniło:** wcześniej miał z Omenkillera tylko sześć ciosów, teraz także postawę, chód, bieg, obroty i odskoki. Ciosy łączy w takie pary jak w Elden Ring, z bliska nie przelatuje obok Ciebie, stopy stoją na ziemi. Każdy cios rani oboma tasakami; siła ciosów i jego życie bez zmian.
- **Sprawdź:** czy ruch jest płynny między ciosami; czy cios trafia wtedy, gdy dotyka Cię tasak; czy z daleka skacze, a z bliska tnie.
- **Oddajesz:** „wchodzi do gry”, „popraw: co” albo „nie”; osobno, czy jest za łatwy, dobry czy za trudny.

### 40. Nowa arena Capra Demona
- **Uruchom:** `GRACZ\uruchom\wszystko_proba.bat` (albo tylko arena z Caprą: `arena_proba.bat`). `M`, Undead Burg, potem na arenę. Zdjęcia przed i po są na stronie `GRACZ\PODGLAD\index.html`.
- **Co się zmieniło:** podwórko jest dużo większe, a środek pusty, więc kamera ma miejsce. Schody z podestem stoją tam, gdzie zawsze. Doszły bruk, arkada, brama i pochodnie. Boss i psy czekają na końcu areny i ruszają dopiero, gdy wejdziesz.
- **Sprawdź:**
  1. Czy arena wygląda, jakby zawsze taka była? Zajrzyj w rogi, pod arkadę i na mur przy mgle.
  2. Wejdź na podest i spadnij na bossa z atakiem. Czy trafia tak, jak pamiętasz?
  3. Poczekaj na górze: czy boss i psy wchodzą za Tobą, a po Twoim zejściu wracają? Boss może stanąć za psem na schodach, w oryginale też tak jest.
  4. Zawalcz normalnie 2-3 razy. Czy kamera gubi się gdzieś poza ścianą i podestem?
  5. Czy jest za ciemno, za jasno, czy w sam raz?
- **Oddajesz:** „wchodzi do gry”, „popraw: co” albo „nie”; przy usterce wyglądu zrzut ekranu.

### 41. Kaiden w Undead Burg
- **Uruchom:** `GRACZ\uruchom\kaiden_proba.bat` (wszystkie próby naraz plus Kaiden, Devonia i nowe ognisko). `M`, Undead Burg, potem w dół na plac z psami, przed areną Capra Demona.
- **Co się zmieniło:** nie ma go już w Kiln. Bije tak mocno jak Black Knight z tej okolicy i ma podobne życie. Nie odradza się, zostawia Murakumo i 2000 dusz.
- **Sprawdź:** czy miejsce pasuje; czy psy w tej walce przeszkadzają za bardzo; czy jest za łatwy, dobry czy za trudny postacią z początku gry.
- **Oddajesz:** „zostaje w Undead Burg” albo „przenieś na plac przed kościołem w Undead Parish” (tamta wersja jest gotowa); czy Murakumo i 2000 dusz pasują (Black Knight daje tu 800).

### 42. Devonia: mgła nad ogniskiem
- **Uruchom:** to samo co 41. `M`, Sen's Fortress, na dach.
- **Sprawdź:** na czas walki wyrwę w murze nad ogniskiem zamyka mgła. Spróbuj zwabić Devonię na krawędź tak jak dawniej. Po zwycięstwie mgła znika.
- **Oddajesz:** czy spada jeszcze gdzieś indziej; czy mgła wygląda dobrze (składa się z dwóch części, na środku widać lekki szew).

### 43. Ognisko przed Bed of Chaos
- **Uruchom:** to samo co 41. Nowe ognisko stoi w małej wieży w Lost Izalith, ok. 45 m przed mgłą bossa. Najprościej dojść od `M`, Lost Izalith: Bonfire 2.
- **Sprawdź:** rozpal, odpocznij, zgiń u bossa. W wydaniu wyłącza się je w `Setup.bat`, zakładka „Rozgrywka”.
- **Oddajesz:** czy miejsce jest dobre i czy ma być domyślnie włączone (teraz jest).

### 44. Trudniejszy Pinwheel
- **Uruchom:** `GRACZ\uruchom\wersja_07_test.bat`. `M`, Catacombs, na sam dół.
- **Co się zmieniło:** ataki szybsze o 35%, krótsze przerwy, rzadziej ucieka po ataku, więcej życia (ok. 12 ciosów zamiast 7). W próbie boss atakował ok. dwa razy częściej. Animacje te same.
- **Oddajesz:** za łatwy, dobry czy za trudny; czy z kopiami robi się chaos.

### 45. Axe of Gwynfrey: topór dla gracza
- **Uruchom:** `GRACZ\uruchom\topor_proba_wyglad.bat` i naciśnij `1`. Topór i 20 Twinkling Titanite przychodzą same kilka sekund po wczytaniu, w dowolnym miejscu. Dusze: `F3`. Oburącz (`F`) wystarczy 28 siły, w jednej ręce 42 siły, do tego 14 zręczności.
- **Co to jest:** ten sam topór, którym walczy Gwynfrey, z oboma ostrzami, pomniejszony do 2,25 m (u bossa ma 5,2 m). Po polsku „Topór Gwynfreya”. Walczy jak zwykły wielki topór.
- **Sprawdź:**
  1. Wygląd: w ręce, na ramieniu i w biegu, w jasnym i w ciemnym miejscu. Do porównania ten sam plik i `2` (o 10 % mniejszy) albo `3` (o 20 % mniejszy).
  2. Walka: kilku zwykłych wrogów i jeden boss, R1, R2, atak z biegu, z przewrotu, z wyskoku. Czy trafia wtedy, gdy głowica dotyka wroga?
  3. Siła: ulepsz go do +5 przy ognisku i porównaj z Black Knight Greataxe +5. Za słaby, dobry czy za mocny?
  4. Nagroda (osobno): `GRACZ\uruchom\wersja_07_test.bat`, `M`, Anor Londo: Interior, pokonaj Gwynfreya. Topór ma przyjść raz, zaraz po walce. Na zapisie, na którym Gwynfrey już nie żyje, przyjdzie po wejściu do Anor Londo.
- **Oddajesz:** rozmiar 1, 2 czy 3 (bez odpowiedzi zostaje 1); siła: za słaby / dobra / za mocny; inne uwagi.
- **Uwaga:** po próbie zapis z toporem można wczytać w zwykłej grze. Topór jest wtedy pustym miejscem bez nazwy, postać bije pięściami, a po powrocie do próby topór wraca.


### 38. Gaping Dragon: spójne ruchy
- **Uruchom:** to samo, `M`, Depths.
- **Co się zmieniło:** skrzydła i tylne ramiona nie przeskakują już na początku i końcu każdego ciosu. Kurz, wstrząs i obrażenia przy skoku są w chwili lądowania (wcześniej 0,2 s za późno), fala trwa krótko, więc wystarcza jeden przewrót. Po upadku na brzuch nie rani już nic, co się nie rusza.
- **Sprawdź:** skok w miejscu i skok na odległość (przewrót w chwili lądowania), upadek na brzuch i szarżę po nim.
- **Oddajesz:** jak wyżej.

### 39. Stray Demon i Asylum Demon bez przeskoków (propozycja, domyślnie nic nie zmieniam)
- **Uruchom:** `GRACZ\uruchom\demony_proba.bat` (to samo co `wszystko_proba.bat` plus te dwa demony). Do porównania: `wszystko_proba.bat`.
- **Co się zmieniło:** ich ciosy z Elden Ring zaczynają się i kończą w innej postawie niż ich własna, więc przeskakują o ok. 50–70 cm. W tej wersji przechodzą płynnie. Obrażenia, czasy i AI bez zmian.
- **Oddajesz:** „wchodzi do gry” albo „nie”.

### 36. Skok w bok przy namierzeniu (próba, do decyzji)
- **Uruchom:** `GRACZ\uruchom\wszystko_proba.bat`.
- **Zrób:** namierz przeciwnika, biegnij wokół niego w lewo i skocz, potem to samo w prawo i po skosie. Postać ma cały czas patrzeć na przeciwnika. Dotąd przy skoku w bok odwracała się od niego i grała skok w tył (zdjęcia: `work\analizy\bicze\obrazy\bok_przed_A.jpg`, `bok_po_A.jpg`).
- Skok do przodu, do tyłu i ze sprintu ma być taki jak dotąd.
- **Oddajesz:** czy wygląda dobrze i czy może wejść do głównej gry.

### 34. Bicze w ataku z wyskoku (próba, do decyzji)
- **Uruchom:** `GRACZ\uruchom\bicze_proba.bat` (zwykła gra, zmienione tylko bicze; ma własną DLL, `normal.bat` bez zmian).
- **Zrób:** weź Whip albo Notched Whip, dobiegnij do zwykłego przeciwnika i zaatakuj z wyskoku: lekko, a potem mocno. Bicz ma się rozwinąć w powietrzu, a mocny cios uderzyć o ziemię przed Tobą i trafić także z ok. 2 metrów.
- Potem to samo inną bronią, np. mieczem: ma być jak dotąd.
- **Oddajesz:** czy wygląda dobrze i czy może wejść do głównej gry.


### 22. Demon Prince: druga faza i efekty
- **Uruchom:** `GRACZ\uruchom\kaiden_proba.bat` albo `wszystko_proba.bat` (sam Demon Prince: `demon_prince_noc.bat`). `M`, Demon Ruins: Bonfire 1. Lawa musi być wyschnięta, czyli Ceaseless Discharge pokonany. Pierwszą fazę skróci zabijanie jednym ciosem (klawisz **4**, potem wyłącz tym samym).
- **Laser:** zabij najpierw czarnego Demon in Pain, potem Demon from Below. **Meteory:** odwrotnie. Walka wraca po każdym wczytaniu gry.
- **Przemiana (ok. 22 s):** potem pełny pasek i od razu atak (odskok w tył z ogniem).
- **Oceń walkę:** czy da się uniknąć każdego ataku jednym przewrotem i czy obrażenia nie są za duże?
- **Meteory:** przewrót w chwili, gdy meteor już prawie uderza (0,1–0,3 s przed), omija go. Zwróć uwagę na dwa spadające tuż po sobie: tego jeden przewrót może nie pokryć, a każdy zabiera 580–815 z 1500 punktów życia.
- **Oceń wygląd.** Wbudowane są Twoje wybory z podglądu: laser „Smoczy ogień”, meteor pośredni między „Skałą w ogniu” a „Pękiem smug”, pazury „Trzy cięcia” i fiolet trucizny złamany bielszym dymem. Patrz też na ogień przy odskoku i płonące ciało.
- **Drugi laser do porównania:** `GRACZ\uruchom\wszystko_proba_laser_D.bat` to ta sama paczka z laserem „Stara plansza”.
- **Laser** sięga zwykle do ok. 20 m (tak jak w DS3), więc żeby go sprawdzić, podbiegnij po odskoku.
- **Koniec:** napis zwycięstwa, 40 000 dusz, znika mgła. Zgiń też raz w drugiej fazie: mają wrócić dwa demony z pełnymi paskami.
- **Oddajesz:** który laser zostaje; czy fiolet jest już dobry, czy ma być bielszy; co działa, a co nie, osobno dla lasera i meteorów; które efekty wyglądają źle.
- **Kule przy łapach strzelają teraz w gracza:** 6 salw po 4 komety, prosto w Ciebie. Sam bieg nie wystarcza, przewrót omija je łatwo. Jedna salwa zabiera ok. 130 punktów życia. Oceń, czy nie jest za łatwo albo za trudno.



### 1k. Kamera: nagrania
Pliki są w `GRACZ\modele\porownanie_ruchu`. Gra ma być włączona z wczytaną postacią, na płaskim, otwartym miejscu.
- **Najpierw:** w obu grach zrób zrzut ekranu ustawień kamery (prędkość, automatyczny obrót i podobne). Nic nie zmieniaj.
- **Dark Souls:** `GRACZ\uruchom\normal.bat`, potem `6_kamera_dsr.bat`. Najpierw 15 s kontroli (stój i kręć kamerą
  prawą gałką), potem próby; co robić, pokazuje okno. `PageDown` następna próba, `Delete` ostatnia zła, `End` koniec.
- **Elden Ring:** uruchom grę offline bez Easy Anti-Cheat, jak przy poprzednich nagraniach, potem `7_kamera_er.bat`.
  Te same próby.
- **Jeśli kontrola napisze „NIEPEWNE”:** nie nagrywaj dalej, napisz Claude.
- **Dodatkowo, jeśli chce Ci się (3 min):** Dark Souls ze Steama bez moda, w trybie offline, i
  `6b_kamera_dsr_bez_moda.bat` (jedna próba).
- **Oddajesz:** `kamera nagrana`, zrzuty ustawień i w dwóch zdaniach, w której próbie różnicę czuć najbardziej.

### 1e. Pad przestał działać
- **Zanim zrestartujesz Windows:** `GRACZ\modele\porownanie_ruchu\0_sprawdz_pada.bat`, wpisz co działa (np. „tylko
  skok”), naciskaj to, o co prosi. Gra może być włączona albo nie.
- **Oddajesz:** „pad padł, sprawdzony”.

## Później (bez pośpiechu)

### Panel debugowy i hitboxy: skróty
Skróty domyślne (zmiana w `er_panel.ini`): **same cyfry**, okno gry ma mieć fokus. Wynik widać w prawym górnym rogu ekranu (`Hud=0` wyłącza napisy).
Od 28.12 gra z panelem działa w oknie bez ramki na cały ekran. Wcześniej pełny ekran zasłaniał napisy i menu, choć klawisze działały.
**Home** (na laptopie `Ctrl+M`) otwiera menu, w którym zmienisz każdy klawisz. Dźwięki są domyślnie wyłączone (`Sounds=1` włącza): wysoki = włączone / zrobione, niski = wyłączone,
długi bardzo niski = nie udało się.

| Skrót | Co robi |
|---|---|
| 1 | noclip; `PageUp` w górę, `PageDown` w dół, `End` szybciej, `Delete` wolniej (x1, x2, x4, x8, x16) |
| 3 / 4 | gracz nie umiera / każdy cios zabija |
| 5 / 6 | AI wrogów zamrożone / wrogowie nie atakują |
| 7 / 8 | zapisz pozycję / teleport na zapisaną pozycję (ta sama mapa) |
| 9 | reset areny: **wszyscy** bossowie wracają, warp do ostatniego ogniska |
| 0 | zapisz stan panelu w logu |
| M | menu ognisk: strzałki (boki co 10), `Enter` teleport. Ognisko zostaje ostatnim; żywy boss pojawia się po wejściu w trigger |
| F3 / F4 | +1 000 000 dusz / +15 każdego materiału do ulepszeń |
| F2 / Num9 / Num5 | wszystkie bronie, tarcze i katalizatory / broń w prawej ręce +1 / −1 |
| F10 / F11 / Insert | zatrzymaj czas / jedna klatka / zwolnienie (animacje postaci; w zwolnieniu nasz skok może wyglądać dziwnie) |

Hitboxy działają tylko w kopii gry z modem 266 (`GRACZ\uruchom\debug.bat`, `firesage_mag.bat`): 2 kapsuły postaci,
H bryły ataków. W zwykłej grze te skróty pokazują czerwony napis.
Dowolny inny config testowy z hitboxami: przeciągnij jego plik `.toml` na `GRACZ\uruchom\debug.bat` (bez pliku = normalny
zestaw). Ten zestaw jest starszy: nie ma w nim zmian z 0.7.4, Old Demon Kinga ani naszego ogniska przed Bed of Chaos.
Gdy `debug.bat` pokaże szare menu z listą, wybierz `10:Title (Boot)` i `Enter`.

### Linux
Nowe okno moda na Linuksa (0.7.3). Sprawdzone na Ubuntu, ale bez prawdziwego Steama i gry. Ok. 10 minut.
1. Pobierz 0.7.4 z [GitHuba](https://github.com/Contingens1/Dark-Souls-Elden-Combat-Overhaul/releases/tag/v0.7.4) i rozpakuj poza folderem gry, np. do `~/Games/`.
2. Kliknij dwa razy `Setup_Linux`. Na dole powinny być dwie zielone kropki (Mod Engine 2 i wersja gry).
3. Okno pokaże jedną linię. Skopiuj ją, wklej w Steamie (Właściwości → Ogólne → Opcje uruchamiania) i kliknij „Już wkleiłem”.
4. Kliknij **GRAJ**. W grze: skok (klawisz z okna, na padzie L3), przewrót w każdą stronę przy namierzeniu, jedna walka z bossem.
5. Zamknij grę, w oknie wybierz preset **Easy**, zapisz i sprawdź, czy boss walczy jak w oryginale.

**Napisz:** czy okno się otworzyło po dwukliku, czy samo znalazło Steama i Mod Engine 2, czy gra wstała z modem i jaki to Proton. Jeśli coś nie działa: `./Setup_Linux` w terminalu i skopiuj, co wypisze.

## Przy zwykłej grze
- Gwyn (Kiln): przy wbiciu miecza ostrze idzie teraz łukiem do pionu (przed wbiciem lekko do przodu). Jeśli wygląda źle, napisz.
- Postać stoi mimo wciśniętego kierunku (zdarzało się rzadko, głównie na bossach przy namierzeniu): **przytrzymaj gałkę jeszcze ok. 2 s, potem F8**, dopiero potem unik
  (przy trzymanej gałce log sam zapisuje stan postaci).
- Coś innego jest nie tak: F8 i napisz mniej więcej godzinę.
- F8 działa w `normal.bat` / `easy.bat` i w paczce wydania po „Uruchom z logiem” (Ustawienia okna).

## Nie zgłaszaj (znane)
- Zawieszenia w arenie Stray Demona.
- Centipede: wyciągniętej macki nie da się trafić (w grze bez moda też nie).
- Przeskok pozy przy lądowaniu po ataku z wyskoku (poza R2 młota).
- Broń wchodzi w teren przy R2 ze sprintu i z wyskoku.
- Przedmiot, którego masz już 99, zostaje na ziemi bez komunikatu (tak działa gra).

## Decyzje bez gry (odpowiedz, kiedy chcesz; bez odpowiedzi obowiązuje domyślna)

| Pytanie | Domyślnie |
|---|---|
| Gwyn faza 2: kolor piorunów? | złoty |
| Gwyn faza 2: rozmiar wybuchów? | dopasowany do efektu |
| Gwyn faza 2: burza 12 czy 24 pioruny? | 12 |
| Gwyn faza 2: dodatki (doskok, ciosy z opóźnieniem, buff po chwycie)? | później |
| Postura i cios krytyczny jak w ER, najpierw na Black Knighcie? | później |
