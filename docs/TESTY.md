# Testy: co masz zrobić

Stan: 2026-12-11. **Jedyna lista testów.** Tu jest tylko to, czego potrzeba od Ciebie.
Tło i wpisy logu (dla Claude): [TESTY_TECH.md](TESTY_TECH.md). Zaliczone i dawne: [TESTY_HISTORIA.md](TESTY_HISTORIA.md).

| Nr | Co | Czas | Kiedy |
|---|---|---|---|
| 10 | **Devonia: kręcenie młotem (Godfrey zaliczony)** | 5 min | teraz |
| 10b | **Ordovis w Darkroot Garden (poprawiony plik mapy)** | 10 min | teraz |
| 10c | **Pierścień Tygla (nagroda za Ordovisa)** | 10 min | teraz (razem z 10b) |
| 10d | **Wstrząs Tygla: nowy cud za Devonię** | 10 min | teraz (razem z 10) |
| 1zk | **Lądowanie: pomiar startu biegu po przyziemieniu** | 5 min | teraz |
| 1zh | Przeskok stóp: skoki z oryginalną animacją spadania | 5 min | wstrzymany, nic nie rób (1zg do ponownej analizy) |
| 9 | **Paczka 0.5.9: Seamless Co-op we dwoje** | 30 min | teraz |
| 1k | **Kamera: nagrać próby w obu grach** | 25 min | teraz |
| 1e | Gdy pad znowu przestanie działać: sprawdzenie przed restartem | 2 min | kiedy się zdarzy |
| – | Paczka wydania 0.5.8, Linux | – | później, nic teraz nie rób |

## TERAZ

### 10. Devonia: kręcenie młotem (Godfrey zaliczony)
Godfrey i reszta Devonii przeszły 11.12. Druga poprawka (11.12 wieczór): uderzenie z góry ze złotym ładowaniem (3002)
dokleja się po innych ciosach rzadziej (20% zamiast 28–35%), a kręcenie młotem z bliska losuje się częściej.
- **Uruchom:** `GRACZ\uruchom\normal.bat`. Bossy wracają po Ctrl+Alt+9.
- **Zrób:** jedna walka z Devonią na dachu Sena, zwykły dystans.
- **Sprawdź:** kręcenie młotem pojawia się co jakiś czas; nie spada z dachu przy tym ruchu (rusza w Twoją stronę na ok.
  10 m); uderzenie z góry z falą dalej bywa, tylko rzadziej.
- **Odpowiedz:** „gra” albo co nie tak (ile razy widziałeś kręcenie, czy spadła).

### 10b. Ordovis w Darkroot Garden
Ordovis stoi tam, gdzie zapisałeś pozycję (Ctrl+Alt+7), jako zwykły przeciwnik: bez paska bossa, siła jak u
przeciwników tego obszaru (ok. 1140 HP zamiast ok. 1400 w Kiln, ciosy ok. 16% słabsze), 2000 dusz.
Wcześniej go nie było, bo gra czyta Darkroot z innego pliku mapy (wersja z DLC); poprawione.
- **Uruchom:** `GRACZ\uruchom\normal.bat`; z hitboxami `GRACZ\uruchom\debug.bat`. Teleport na zapisane miejsce:
  Ctrl+Alt+8.
- **Stoi i walczy:** jest na miejscu, nie zapada się w ziemię, patrzy w stronę, w którą patrzyłeś przy zapisie; reaguje,
  gdy podejdziesz; nie ma paska bossa na dole ekranu; kolce, złote ładowanie, fala i dźwięki jak w próbach w Kiln.
- **Leśni Łowcy (ludzie ok. 37 m dalej):** nie biją się z Ordovisem.
- **Nie wraca:** zabij go, odpocznij przy ognisku (albo wyjdź z gry i wczytaj): ma go nie być. Ctrl+Alt+9 przywraca go
  do kolejnej próby.
- **Gdyby znowu go nie było:** stań na miejscu i naciśnij Ctrl+Alt+0 (zapisze w logu przeciwników w pobliżu).
- **Odpowiedz:** „wszystko gra” albo co jest nie tak (F8, jeśli coś dziwnego).

### 10c. Pierścień Tygla
Nagroda za Ordovisa: +60 równowagi (poise), energia wraca o 5 na sekundę wolniej. Z Pierścieniem Wilka równowaga
łącznie +80, kara do energii zostaje. Paczka jest już wdrożona.
- **Uruchom:** `GRACZ\uruchom\normal.bat`. Zabij Ordovisa. Jeśli zabiłeś go już wcześniej na tym zapisie, wystarczy
  wejść do Darkroot Garden.
- **Nagroda:** kilka sekund po śmierci (albo po wczytaniu) pojawia się okienko z pierścieniem. Po odpoczynku, wyjściu
  z gry i wczytaniu **nie** dostajesz go drugi raz.
- **Wygląd:** własna ikona (złoty sygnet ze zwiniętym rogiem i bursztynem), nazwa i opis z liczbami; opis mieści się
  w oknie; inne ikony i opisy wyglądają normalnie.
- **HUD:** po założeniu widać trzy **czerwone strzałki w dół** (odwrotność zielonych od szybszej energii); po zdjęciu
  znikają. Z Wilkiem obok nich jest też jego ikona.
- **Liczby:** na ekranie wyposażenia zapisz „równowagę”: bez pierścieni, z samym Tyglem (+60), z samym Wilkiem (+40),
  z oboma (+80). Potem zdejmij Wilka: znowu +60.
- **Po śmierci i teleporcie** z oboma pierścieniami równowaga dalej pokazuje +80.
- **Energia:** czy z pierścieniem wraca odczuwalnie, ale nie dokuczliwie wolniej?
- **Odpowiedz:** cztery liczby równowagi, czy strzałki widać, i „reszta gra” albo co jest nie tak.

### 10d. Wstrząs Tygla (nowy cud)
Nagroda za Devonię. Rzucasz go ruchem Gravelord Sword Dance (zamach i uderzenie ręką w ziemię), a od ziemi rozchodzi
się złota fala z jej ładowanego ciosu młotem. Wymaga wiary 32, jedno miejsce na czar, 4 użycia, talizman w ręce.
- **Uruchom:** `GRACZ\uruchom\normal.bat` (zasięg fali widać z hitboxami: `debug.bat`). Zabij Devonię; jeśli na tym
  zapisie już nie żyje, wystarczy wejść do Sen's Fortress. Zapamiętaj cud przy ognisku.
- **Dostrajanie (poprawione 11.12 po Twoim zgłoszeniu):** uruchom grę od nowa; zwój, który już masz, powinien być na
  liście Attune Magic, także gdy to jedyny cud. Zdobywać go drugi raz nie trzeba.
- **Nagroda:** okienko ze zwojem kilka sekund po śmierci (albo po wczytaniu), tylko raz; nazwa, opis i własna ikona
  (złote kręgi na ziemi), inne ikony bez zmian.
- **Efekt:** pomarańczowe światło przy dłoni od podniesienia ręki aż do uderzenia w ziemię (poprawione 11.12: czy nie
  ma już przerwy ani mrugnięcia, gdy ręka rusza w dół, i czy Gravelord Sword Dance wygląda po staremu); fala rusza w chwili uderzenia ręką w ziemię (nie przed, nie po),
  leży na ziemi pod postacią (nie wisi w powietrzu), słychać huk. Sprawdź też na schodach albo pochyłości.
- **Walka:** trafia wrogów dookoła (ok. 3,5 m), przewraca lub mocno zachwiewa; czy obrażenia i 4 użycia są w porządku
  w porównaniu z Gniewem bogów?
- **Po staremu:** Gravelord Sword Dance (jeśli go masz), Gniew bogów i ciosy Devonii wyglądają jak dotąd.
- **Odpowiedz:** „gra” albo co nie tak (fala za wcześnie / za późno, za duża, za mała, za słaba, za mocna, brak
  dźwięku, zawieszenie). Przy dziwnym zachowaniu F8.

### 1zk. Lądowanie: pomiar startu biegu po przyziemieniu
Sam pomiar, w grze nic się nie zmienia. Sprawdzamy, czy po lądowaniu gra każe postaci zacząć od marszu, zanim
pobiegnie (w ER tak nie jest).
- **Uruchom:** `GRACZ\uruchom\normal.bat` (zwykłe ustawienia).
- Na płaskim: 5 skoków z biegu i 5 ze sprintu, gałka i sprint trzymane dalej po lądowaniu. Potem 2 zejścia z krawędzi
  biegiem i 2 przewroty w biegu.
- **Przy okazji (sprzątanie kodu przez Gemini):** raz wypij Estus w marszu; raz namierz wroga i odbiegnij od niego
  (namierzenie ma się trzymać jak dotąd).
- **Oddajesz:** „zrobione” i czy Estus albo namierzanie działały inaczej niż zwykle; resztę biorę z logu. F8 nie jest
  potrzebne.

### 1zh. Przeskok stóp: skoki z oryginalną animacją spadania
**Wstrzymany (10.12):** przeskok przy zejściu wrócił w rundzie 6, najpierw analiza. Nie rób tego testu.
1zg (10.12): z oryginalną animacją spadania zejścia z krawędzi są bez przeskoku, więc przyczyną jest animacja spadania z ER.
Tę animację wstawiliśmy w listopadzie, bo z oryginalną przy dłuższym locie po skoku szarpały ręce i nogi. Teraz trzeba
sprawdzić same skoki z tą samą rundą, żeby wybrać naprawę.
- **Uruchom:** `GRACZ\uruchom\test_przeskok_stop.bat`, runda **6**. Okna launchera nie zamykaj.
- **Z wysokiej krawędzi** (jak w 1ze): 3 skoki z biegu (nie sprint), 2 skoki z miejsca, 2 skoki ze sprintu.
- **Na płaskim:** 3 skoki z biegu.
- **F8** przy każdym skoku, w którym coś przeskoczy albo szarpnie (w locie albo przy lądowaniu).
- **Oddajesz:** przy których skokach był przeskok stóp przy lądowaniu; czy ręce albo nogi szarpały w locie, gdy skok
  przechodził w spadanie; czy coś wyglądało gorzej niż zwykle.

### 9. Paczka 0.5.9: Seamless Co-op we dwoje
Grasz z paczki, nie z `GRACZ\uruchom`. Oboje macie tę samą paczkę i tę samą wersję Seamless Co-op (SC).
- **Przygotowanie (każde z was):** rozpakuj `dist\release\ER-Inspired_DSR_Remake_v0.5.9.zip` do nowego folderu poza folderem
  gry, `Setup.bat`, wariant **Normal**, „Zapisz i utwórz launcher”. Dalej według pliku `Seamless_Coop.md` z paczki (to też test
  tej instrukcji): SC do osobnego folderu, to samo hasło, `allow_invaders = 0`, `serverless_features = 0`,
  `Launch_SeamlessCoop.bat`. Steam online.
- **Najpierw sam:** w menu głównym napis z wersją 0.5.9; postać ma przedmioty SC; skok i przewrót działają.
- **We dwoje:** host Blessed Eye Orb, gość Crystal Eye Orb. Pochodźcie chwilę i powalczcie ze zwykłymi wrogami, potem jeden boss
  z modu (np. Asylum albo Stray Demon w Azylu, Gwynfrey w Anor Londo).
- **Odpowiedz:** instrukcja była zrozumiała (co poprawić)? sesja się połączyła? co widział gość przy unikach i skoku hosta (i na
  odwrót)? walka z bossem: pasek HP u obojga, boss ginie u obojga, zapis pokonania po wczytaniu? Cokolwiek dziwnego: godzina i
  kto był hostem. Logi: `Launch_SeamlessCoop_with_logs.bat` (co-op z logiem i F8; panelu przy drugiej osobie nie używaj).
- **Pierwsza próba (07.12):** sesja i świat działają; błędy ruchu i skoku u drugiej osoby idą do osobnego wątku
  (nic tu nie rób, dostaniesz osobny test).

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
Skróty domyślne (zmiana w `er_panel.ini`): **Ctrl+Alt+cyfra**, okno gry ma mieć fokus. Sygnał dźwiękowy (`Sounds=0` wyłącza): wysoki = włączone / zrobione, niski = wyłączone,
długi bardzo niski = nie udało się lub niedostępne. Ekranu panel nie ma.

| Skrót | Co robi |
|---|---|
| Ctrl+Alt+1 | noclip; `PageUp` w górę, `PageDown` w dół, `Home` szybciej, `End` wolniej (x1, x2, x4, x8, x16) |
| Ctrl+Alt+3 / 4 | gracz nie umiera / każdy cios zabija |
| Ctrl+Alt+5 / 6 | AI wrogów zamrożone / wrogowie nie atakują |
| Ctrl+Alt+7 / 8 | zapisz pozycję / teleport na zapisaną pozycję (ta sama mapa) |
| Ctrl+Alt+9 | reset areny: **wszyscy** bossowie wracają, warp do ostatniego ogniska |
| Ctrl+Alt+0 | zapisz stan panelu w logu |
| F10 / F11 / Insert | zatrzymaj czas / jedna klatka / zwolnienie (animacje postaci; w zwolnieniu nasz skok może wyglądać dziwnie) |

Hitboxy działają tylko w kopii gry z modem 266 (`GRACZ\uruchom\hitbox_2_z_naszym.bat`): Ctrl+Alt+2 kapsuły postaci,
Ctrl+Alt+H bryły ataków. W zwykłej grze te skróty dają długi niski sygnał.
Dowolny inny config testowy z hitboxami: przeciągnij jego plik `.toml` na `GRACZ\uruchom\debug.bat` (bez pliku = normalny
zestaw).

### Paczka wydania 0.5.8 (launcher)
Czeka do zamknięcia tematu skoku (decyzja 03.12). Nową paczkę i kroki testu dostaniesz wtedy.

### Linux
Tylko gdy będziesz mieć Linuksa pod ręką: rozpakuj paczkę poza folderem gry, uruchom `setup/Setup.sh` i sprawdź, czy
mod działa (przy namierzeniu przewrót w każdą stronę). Pełne kroki: [TESTY_TECH.md](TESTY_TECH.md).

## Przy zwykłej grze
- Gwyn (Kiln): przy wbiciu miecza ostrze idzie teraz łukiem do pionu (przed wbiciem lekko do przodu). Jeśli wygląda źle, napisz.
- Postać stoi mimo wciśniętego kierunku: **przytrzymaj gałkę jeszcze ok. 2 s, potem F8**, dopiero potem unik
  (przy trzymanej gałce log sam zapisuje stan postaci).
- Coś innego jest nie tak: F8 i napisz mniej więcej godzinę.
- F8 działa w `normal.bat` / `easy.bat` i w paczce wydania przez `Launch_with_logs.bat`.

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
