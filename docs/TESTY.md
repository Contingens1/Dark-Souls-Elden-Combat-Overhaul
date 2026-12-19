# Testy: co masz zrobić

Stan: 2026-12-14. **Jedyna lista testów.** Tu jest tylko to, czego potrzeba od Ciebie.
Tło i wpisy logu (dla Claude): [TESTY_TECH.md](TESTY_TECH.md). Zaliczone i dawne: [TESTY_HISTORIA.md](TESTY_HISTORIA.md).

| Nr | Co | Czas | Kiedy |
|---|---|---|---|
| 24 | **Teleport w trakcie walki: czy nic się nie psuje** | 4 min | teraz |
| 1zk | **Lądowanie: pomiar startu biegu po przyziemieniu** | 5 min | teraz |
| 22 | **Demon Prince: druga faza, Książę demonów (laser i meteory)** | 20 min | teraz |
| 14 | **Firesage z cutscenką w zwykłej paczce** | 15 min | teraz |
| 1zh | Przeskok stóp: skoki z oryginalną animacją spadania | 5 min | wstrzymany, nic nie rób (1zg do ponownej analizy) |
| 9 | **Zawis przy skoku ze schodów, we dwoje** | 15 min | gdy będzie druga osoba |
| 1k | **Kamera: nagrać próby w obu grach** | 25 min | teraz |
| 1e | Gdy pad znowu przestanie działać: sprawdzenie przed restartem | 2 min | kiedy się zdarzy |
| – | Paczka wydania 0.5.8, Linux | – | później, nic teraz nie rób |

## TERAZ

### 24. Teleport w trakcie walki: czy nic się nie psuje
Poprawki z 19.12: po teleporcie albo wczytaniu mod nie sięga już do pamięci starej mapy. Zwykła gra ma działać jak dotąd.
- **Uruchom:** `GRACZ\uruchom\debug.bat`.
- Poza walką: sprint 10 s (ma nie kosztować staminy), potem 2 skoki z atakiem.
- Podejdź do wroga, a gdy zacznie atak, wciśnij **9** (reset areny, teleport do ogniska). Po wczytaniu powtórz sprint i 2 skoki z atakiem.
- Jeszcze raz: menu ognisk (**M**), teleport do innego ogniska w trakcie walki, potem sprint i skok z atakiem.
- **Oddajesz:** „działa” albo co było inaczej (gra się zamknęła, sprint zabiera staminę, skok z atakiem dziwnie szybki lub wolny).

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

### 22. Demon Prince: druga faza, Książę demonów
Po pokonaniu obu demonów ostatni pada, wstaje jako Książę z pełnym paskiem i walczy dalej. Kto zginie ostatni, decyduje o jego ataku specjalnym.
- **Uruchom:** `GRACZ\uruchom\demon_prince_para.bat`. Pierwszą fazę skróci zabijanie jednym ciosem (**Ctrl+Alt+4**, potem wyłącz tym samym).
- **Wariant z laserem:** zabij najpierw Cierpiącego demona (czarny), potem Demona z czeluści (czerwonobrązowy).
- **Wariant z meteorami:** odwrotnie. Walka wraca po każdym wczytaniu gry, także po wygranej, więc możesz powtarzać do woli.
- **Przemiana (ok. 22 s):** ostatni demon kończy zaczęty ruch (zwykle 2-5 s, nie da się go już ranić), pada zgaszony, potem wstaje ze skrzydłami i żarem, pasek „Książę demonów”
  pełny. Ma być duży słup ognia z całego ciała, **bez kręgu w brzuchu**.
- **Najważniejsze: po przemianie Książę ma od razu walczyć** (zaczyna odskokiem w tył z falą ognia).
- **Walka:** doskoki, loty, serie pazurami; pierwszy atak specjalny najwcześniej po 20 s, potem co ok. 75-90 s. Czy Książę nie stoi bezczynnie, nie wylatuje poza arenę i nie bije za mocno?
- **Koniec:** po śmierci Księcia napis zwycięstwa, 40 000 dusz i znika mgła.
- **Śmierć gracza:** zgiń raz w drugiej fazie. Po powrocie mają być znowu dwa demony z pełnymi paskami.
- **Oddajesz:** co działa, a co nie, osobno dla lasera i meteorów. Wygląd efektów oceniaj dla Neona, nie tutaj.

### 14. Firesage z cutscenką w zwykłej paczce
Dotąd działał w osobnej paczce. Teraz jest w modzie razem z resztą bossów, te same pliki (finał „bogaty”). Zastępuje test 1fk.
- **Przygotowanie:** zrób kopię zapisu sprzed pierwszego wejścia do Demon Firesage'a (scena gra tylko raz).
- **Uruchom:** `GRACZ\uruchom\normal.bat`.
- Wejdź do bossa i obejrzyj całą scenę. Po niej masz od razu sterowanie, a pni i gałęzi na arenie już nie ma.
- Daj się zabić i wejdź drugi raz: scena się nie powtarza, przeszkód dalej nie ma, boss walczy.
- W walce: bruzdy na jego piersi świecą; w przerwach między czarami obraca się za tobą i czasem idzie w bok.
- Pokonaj go: napis zwycięstwa, dusze, przejście dalej otwarte. Wczytaj grę: nie wraca.
- Wróć do kopii zapisu, wejdź jeszcze raz i **pomiń scenę**: ma być tak samo jak po obejrzeniu.
- **Oddajesz:** „działa” albo w którym z tych miejsc było inaczej; przy bruzdach: za słabo, za mocno czy w sam raz.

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

### 9. Zawis przy skoku ze schodów i skoki drugiej osoby (wstrzymany, czeka na drugą osobę)
Sam i bez sesji nie zawisa (sprawdzone 15.12), więc potrzebna jest druga osoba. Plik jest gotowy (19.12): zapisuje, na czym postać stoi i kto jest obok.
- **Przygotowanie:** skopiuj `GRACZ\coop_sonda\er_engine_diag.dll` do folderu `bin` w swojej paczce 0.5.10 (zastąp stary). Druga osoba nic nie zmienia.
- **Uruchom (oboje):** `Launch_SeamlessCoop_with_logs.bat`, Anor Londo, bez noclipu.
- **Schody:** skaczcie w dół z tych schodów, na których zawisało, osobno, po 5 razy. Gdy zawiśniesz, od razu **F8**.
- **Płasko:** po 5 skoków każde, druga osoba patrzy. Czy skoki drugiej osoby dalej szarpią?
- **Oddajesz:** gdzie zawisało i `bin\er_engine.log` z paczki, najlepiej z krótkim nagraniem jednego zawisu.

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
**Home** otwiera menu, w którym zmienisz każdy klawisz. Dźwięki są domyślnie wyłączone (`Sounds=1` włącza): wysoki = włączone / zrobione, niski = wyłączone,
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
