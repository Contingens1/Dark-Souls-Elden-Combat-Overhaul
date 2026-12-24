# Testy: co masz zrobić

Stan: 2026-12-23. **Jedyna lista testów.** Tu jest tylko to, czego potrzeba od Ciebie.
Tło i wpisy logu (dla Claude): [TESTY_TECH.md](TESTY_TECH.md). Zaliczone i dawne: [TESTY_HISTORIA.md](TESTY_HISTORIA.md).

| Nr | Co | Czas | Kiedy |
|---|---|---|---|
| 26 | **Skok na schody, ataki z wyskoku, przewrót po lądowaniu** | 10 min | teraz |
| 27 | **Kaiden: parowanie, riposta, cios w plecy** | 10 min | teraz |
| 28 | **Walka z namierzeniem: czy postać już się nie zawiesza** | 10 min | teraz |
| 29 | **Balans: Kaiden jako elita, silny atak z wyskoku** | 15 min | teraz |
| 30 | **Blok tarczą w biegu i sprincie** | 5 min | teraz |
| 31 | **Przewrót przy namierzeniu jak w Elden Ringu** | 5 min | teraz |
| 32 | **Własne ognisko** | 5 min | teraz |
| 33 | **Bossowie: uczciwe fale, szybsze tempo** | 20 min | teraz |
| 14 | **Firesage: krótkie potwierdzenie w paczce wydania** | 5 min | przy następnym wydaniu |
| 22 | **Demon Prince: druga faza, Książę demonów (laser i meteory)** | 20 min | gdy efekty pierwszej fazy będą gotowe (wątek Demon Prince'a) |
| 9 | **Zawis przy skoku ze schodów, we dwoje** | 15 min | gdy będzie druga osoba |
| 1k | **Kamera: nagrać próby w obu grach** | 25 min | później, gdy będzie czas |

Od 19.12 skoki, lądowania i przeskok stóp (dawne 1zk, 1zh, 25) Claude sprawdza sam w grze. Teleport z panelu (24) odpada: to tylko menu debugowania.
Jeśli po 19.12 skoki albo ataki z wyskoku wyglądają gorzej: zamknij grę, uruchom `GRACZ\uruchom\przelacz_skoki.bat`, wybierz `1` (stara wersja), porównaj; `2` wraca do nowej. Napisz, która lepsza.
| 1e | Gdy pad znowu przestanie działać: sprawdzenie przed restartem | 2 min | kiedy się zdarzy |
| – | Paczka wydania 0.5.8, Linux | – | później, nic teraz nie rób |

## TERAZ

**Do wydania potrzebne są tylko testy 26, 27, 28, 30 i 31**, wszystkie z `GRACZ\uruchom\normal.bat`, można je zrobić za jednym razem. Testy 29, 32 i 33 to propozycje: mogą poczekać na następne wydanie.
Wszystko za jednym razem, po kolei: `normal.bat` (26, 27, 28, 30, 31) → `balans_proba.bat` (29) → `ognisko_proba.bat` (32) → `bossy_proba.bat` i `bossy_proba_b.bat` (33).

### 26. Skok na schody, ataki z wyskoku, przewrót po lądowaniu
- **Uruchom:** `GRACZ\uruchom\normal.bat`.
- **Schody:** 3-4 skoki ze sprintu w górę schodów, tam gdzie wcześniej było zwolnienie i przyspieszenie. Czy tempo jest teraz równe?
- **Wielki topór** (dwuręczny, np. Wlk. topór czarnego rycerza): 3 skoki z biegu z lekkim atakiem i 2 z mocnym. Czy cios kończy się
  normalnym lądowaniem z toporem?
- **Przewrót:** katana i topór, po 3 razy: atak z wyskoku, a zaraz po dotknięciu ziemi jedno krótkie wciśnięcie uniku. Postać ma sama
  przejść w przewrót, gdy skończy się podnosić (topór ok. pół sekundy po lądowaniu, katana wcześniej). Tak samo z drugim atakiem.
- **Za ciężka broń** (czerwony × na ikonie, np. Wielki młot demona jedną ręką): 2-3 ataki z wyskoku. Zamach ma być pełny, obrażenia prawie zerowe.
- **Silny atak z wyskoku** (Shift + LPM w locie) ciężką bronią albo kosą, w stojącego przeciwnika: 3-4 razy. Każdy trafiony cios ma zabrać tyle samo życia.
- Biczy na razie nie oceniaj: w skoku się nie rozwijają, to znany błąd.
- **Oddajesz:** przy każdym z czterech punktów „dobrze” albo co jest nie tak; jeśli coś jest źle, F8 zaraz po tym.

### 27. Kaiden: parowanie, riposta, cios w plecy
- **Uruchom:** `GRACZ\uruchom\normal.bat` (parowanie jest już w zwykłej paczce). W grze `M`, ostatnia pozycja listy (Firelink Altar), `Enter`; Kaiden stoi na schodach przed mgłą Gwyna.
- Weź małą tarczę albo sztylet do parowania. Sparuj go kilka razy różnymi atakami i zadaj ripostę, potem kilka razy dźgnij w plecy.
- **Oddajesz:** czy parowanie jest za łatwe, za trudne czy w sam raz; czy reakcja Kaidena pasuje do Twojego ciosu (upadek, klękanie, wstawanie);
  czy któregoś ataku nie da się sparować.

### 28. Zawieszenie przy namierzeniu
- **Uruchom:** `GRACZ\uruchom\normal.bat`, dowolny przeciwnik, który chodzi wokół Ciebie (np. Kaiden: `M`, Firelink Altar).
- Namierz go i przez 2-3 minuty rób dużo przewrotów w tył i w bok, cały czas trzymając kierunek. Czasem namierz go dopiero, gdy masz go za plecami, i od razu ruszaj.
- **Oddajesz:** czy postać choć raz stanęła mimo trzymanego kierunku (wtedy F8 od razu), i czy obrót do celu na początku ruchu wygląda dobrze.

### 29. Balans: Kaiden jako elita, silne ataki z wyskoku (do decyzji)
- **Uruchom:** `GRACZ\uruchom\balans_proba.bat` (zwykła gra z propozycjami; `normal.bat` zostaje po staremu). Postać z bronią i zbroją na koniec gry.
- **Kaiden** (`M`, Firelink Altar): elita na miarę czarnego rycerza. Bije o połowę mocniej i ma 1755 HP zamiast 1026, ale nosi lżejszą zbroję, więc każdy Twój cios zabiera mu więcej. Powalcz 2-3 razy, dla porównania z rycerzami obok.
- **Dragonslayer Armour:** bez zmian, liczby już pasują do trudnej blokady na wczesnym etapie.
- **Firesage** (mag, Demon Ruins): pocisk, fale ognia i ciosy z bliska są o 30% mocniejsze, deszcz ognia bez zmian. Pokonasz go przy okazji? Powiedz, czy bije wystarczająco.
- **Silny atak z wyskoku** (`J`, potem silny atak): teraz zawsze jeden cios, mocniejszy od lekkiego. Najbardziej widać u rapierów Velki i Ricarda, Sztyletu Priscilli, Księżycowego wielkiego miecza, bułatu, falcjona i zwykłych halabard oburącz.
- **Oddajesz:** przy każdym „tak zostaje”, „za mocny” albo „za słaby”.

### 30. Blok tarczą w biegu i sprincie
- **Uruchom:** `GRACZ\uruchom\normal.bat`, dowolne miejsce, broń z tarczą.
- **Zrób:** biegnij i trzymaj blok, potem to samo w sprincie. W sprincie zmień też chwyt na dwie ręce. Spójrz z boku.
- **Oddajesz:** czy tarcza jest przed piersią i postać nie kładzie się do ziemi; czy zwykły bieg i sprint wyglądają jak dotąd.

### 31. Przewrót przy namierzeniu jak w Elden Ringu
- **Uruchom:** `GRACZ\uruchom\normal.bat`, dowolny przeciwnik.
- **Zrób:** namierz go i rób przewroty w tył, w lewo, w prawo i na skos; raz z puszczonym, raz z trzymanym kierunkiem. Potem w tył i od razu atak.
- **Zmiana:** postać nie kręci już piruetu przy wstawaniu, tylko od razu wstaje przodem do przeciwnika.
- **Oddajesz:** czy ruch wygląda naturalnie w każdą stronę i czy postać leci tam, gdzie trzymasz kierunek. Gdyby było gorzej: `DirectionalRolls=0` w `er_engine.ini` przywraca stary przewrót.

### 32. Własne ognisko (próba, do decyzji)
- **Uruchom:** `GRACZ\uruchom\ognisko_proba.bat` (zwykła gra z jednym dodanym ogniskiem; `normal.bat` bez zmian).
- **Zrób:** `M`, Undead Parish. Drugie ognisko stoi 4 m dalej, przy schodach w górę. Rozpal je, odpocznij, zgiń gdzieś w pobliżu.
- **Oddajesz:** czy zachowuje się jak zwykłe ognisko i przy których bossach chcesz takie mieć.

### 33. Bossowie z podstawki: uczciwe fale, szybsze tempo (próba, do decyzji)
- **Uruchom:** `GRACZ\uruchom\bossy_proba.bat` (zwykła gra ze zmienionymi bossami; `normal.bat` bez zmian). Zwykła postać, szybki albo średni przewrót.
- **Ornstein i Smough, druga faza (najważniejsze):** gdy zostaje sam Smough albo sam wielki Ornstein, czekaj na wyskok i siad. Zamiast stojącej kuli rozchodzi się po ziemi fala piorunów. Przeturlaj się, gdy do Ciebie dochodzi, w bok, do tyłu i przez nią.
- **Tempo:** obaj są w drugiej fazie o 15% szybsi, częściej łączą ciosy i mniej spacerują. Wielki Ornstein nie powtarza w kółko tego samego siadu.
- **Quelaag (`M`, Quelaag's Domain), dwie wersje jej wybuchu do porównania:** `bossy_proba.bat` = ogień rozchodzi się od niej po ziemi i rani tam, gdzie właśnie jest jego brzeg (przeturlaj się, gdy do Ciebie dochodzi); `bossy_proba_b.bat` = jeden krótki wybuch od razu w pełnym rozmiarze (przeturlaj się na błysk). Reszta gry jest w obu taka sama.
- **Ceaseless Discharge (`M`, Demon Ruins: Bonfire 1):** gdy wali ramieniem w półkę, przeturlaj się w chwili uderzenia. Leżące ramię nie powinno już ranić po przewrocie.
- **Przy okazji, jeśli trafisz:** Stray Demon i Four Kings mają te same dwie wersje co Quelaag. Moonlight Butterfly i Centipede Demon mają w obu krótki wybuch; u Moonlight Butterfly zwróć uwagę, czy obrażenia wchodzą razem z błyskiem (tego jednego nie udało się obejrzeć). Artorias zostaje taki, jak go przerobiłeś.
- **Oddajesz:** czy obraz zgrywa się z obrażeniami; która wersja u Quelaag zostaje; czy fala wygląda dobrze i czy da się ją przeturlać; czy tempo jest za duże, dobre czy za małe (osobno Smough, Ornstein, Quelaag).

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

### 14. Firesage: krótkie potwierdzenie w paczce wydania
Walka, cutscenka, bruzdy i AI zaakceptowane (19.12). Zostaje tylko sprawdzenie w paczce wydania, nie w wersji testowej.
- **Uruchom:** grę z rozpakowanej paczki wydania (`Setup.bat`, wariant Normal).
- Wejdź do bossa (scena), pokonaj go: napis zwycięstwa, dusze, przejście otwarte.
- **Oddajesz:** „działa” albo co było inaczej.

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
