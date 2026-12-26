# Testy: zaliczone i dawne

Tylko historia. Aktualne zadania: [TESTY.md](TESTY.md).

## Zaliczone

- 26.12, **47 (Taurus Demon rani tylko tym, co widać, wersja 0.7.1):** ok (gracz).
- 24.12, **26 (skok ze sprintu: lądowanie bez zacięcia nóg, wersja po poprawce):** dobrze (gracz).
- 24.12, **27 (Kaiden: parowanie, riposta):** podoba się (gracz). Parowanie dość łatwe, ale da się nie trafić (parę razy spudłował); zostaje.
- 24.12, **30 (blok tarczą w biegu i sprincie):** ok (gracz).
- 24.12, **31 (przewrót przy namierzeniu):** „całkiem spoko” (gracz).
- 24.12, **29 (balans: Kaiden, Firesage, silny atak z wyskoku):** bez gry, gracz przyjął same liczby. Wpisane do zwykłej gry 24.12.
- 24.12, **28 (zawieszenie przy namierzeniu):** nie da się sprawdzić na żądanie, zdarzało się bardzo rzadko i raczej na bossach. Zostaje w „Przy zwykłej grze”.
- 24.12, **26 (skoki, ataki z wyskoku, przewrót po lądowaniu):** tempo po skoku ze sprintu równe, reszta pobieżnie w porządku (gracz). Animacja po skoku ze sprintu zacinała się; poprawka w nowym teście 26.
- 19.12, **23 (parowanie i riposta Ordovisa, paczka `pary_ordovis`):** działa (gracz). Parowanie wchodzi „dość łatwo”, jak zwykle w DS1; zgrania reakcji z ripostą gracz nie oceniał osobno, nic nie rzuciło się w oczy.
- 14.12, **21 (panel testowy: napisy i menu klawiszy):** działa; gracz przestawił klawisze w menu na same cyfry i przyjął je jako domyślne, dźwięk domyślnie wyłączony.
  Bez oceny: czy przy otwartym menu klawisze sterują też postacią.
- 14.12, **21 (Demon Prince, druga faza):** przemiana, pasek, zwycięstwo i dusze działają, ale Książę po przemianie stoi i nie walczy. Płaski krąg w brzuchu przy wybuchu nie podoba się graczowi,
  sama zmiana modelu jest efektowna. Poprawki w teście 22.
- 14.12, **20 (Demon Prince, pierwsza faza z efektami Neona):** działa (gracz). Żar po właściwej stronie, crash się nie powtórzył. Dalsze efekty gracz prowadzi z Neonem, druga faza w teście 21.
- 14.12, **19 (Demon Prince, żar, podłoga, krawędź):** przerwany crashem. Żar widać, ale odwrotnie: świecił demon plujący, a gasł nacierający; u jaśniejszego demona słabiej widać różnicę (gracz).
  Przyczyna: odwrócone włącz / wyłącz w skrypcie. Crash: nasz `er_engine.dll` sięgał po demona sprzed śmierci gracza. Obie poprawki w teście 20; podłoga, odstępy i krawędź bez oceny.
- 14.12, **18 (Demon Prince, trucizna, mgła, krawędź):** mgła dobra, wschodnia krawędź naprawiona, role się wymieniają (gracz). Trucizna widoczna, ale zbyt skromna. Nie widać, który demon
  się pali, a który gaśnie. Demony spadły w przepaść po zachodniej stronie, na arenie stoi Capra, demony wchodzą jeden w drugiego. Poprawki w teście 19, trucizna u Gemini.
- 14.12, **17 (Demon Prince, dwa demony, trucizna, dźwięk):** walka działa, demony wymieniają się rolami, dźwięk się zgrywa (gracz). Trucizna w większości
  niewidoczna, mgła to trzy sztywne prostokąty z przerwami, w jednym miejscu krawędzi można wypaść z areny. Poprawki w teście 18.
- 14.12, **16 (Demon Prince, dwa demony):** nie zaliczony. Demon from Below w kółko się zapalał (ryk), Demon in Pain tylko pluł, nikt nie nacierał, także
  po śmierci drugiego. Przyczyna: sygnał ze skryptu animacji działał tylko na gracza. Poprawka w teście 17.
- 14.12, **15 (Demon Prince, ogień przy bossie i chmura trucizny):** płaty ognia wiszące na bossie zniknęły. Trucizna nadal zasłania wszystko,
  efektów jest za dużo, a lawa zostaje i bywa w powietrzu (gracz). Cały zestaw efektów powstaje od nowa.
- 13.12, **1fs (Firesage, zestaw maga z kosturem, 4 rundy):** hitboxy się pokazują, wybuch wokół bossa jest dobry (gracz).
  Dalej według uwag testerów. Boss jest w osobnej paczce testowej, nie w zwykłym zestawie ani w wydaniu.
- 13.12, **13 (cutscenka na moście, Drake Sword):** miecz przychodzi. Puści stoją na moście, ale prawie nie widać, jak padają;
  gracz przyjął to na razie, poprawka zapisana w `PLAN_PROJEKTU.md`.
- 13.12, **12 (Dragonslayer w zwykłej paczce z resztą bossów):** przeszedł (gracz).
- 13.12, **11 (skok ze sprintu przy namierzeniu):** działa (gracz). Skoki kierunkowe z Elden Ringa zamknięte.
- 13.12, **10 (Devonia po trzeciej zmianie AI):** ciosów ze złotym ładowaniem mniej, ale za dużo zwykłych uderzeń z góry
  (3000), a kręcenia młotem gracz nie widział. Dalsza poprawka w osobnym wątku gracza. O drabinie w zwykłej paczce bez uwag.
- 13.12, **11 (skok z biegu przy namierzeniu, skosy po lądowaniu):** działa „dość przyzwoicie”. Skok ze sprintu leciał do celu;
  poprawka w nowym teście 11.
- 13.12, **11 (skok przy namierzeniu, cztery kierunki):** dobrze w przód, w tył i na boki. Po skoku po skosie bieg szedł w jednym
  z czterech kierunków; poprawka w nowym teście 11.
- 13.12, **10b (Ordovis w Darkroot Garden):** pojawia się i raczej nie wraca po pokonaniu (gracz). Szczegóły na liście dla
  testerów w paczce.
- 13.12, **10c (Pierścień Tygla):** sprawdzony przez gracza, do ulepszenia (bez szczegółów). Reszta na liście dla testerów.
- 13.12, **Devonia martwa po odpoczynku i drabina w Twierdzy Sena:** zaliczone w paczkach testowych z wątku drabiny, od 13.12 w
  zwykłej paczce.
- 13.12, **10 (Devonia, druga poprawka AI):** kręcenie młotem się pojawia, ale za rzadko; uderzeń z góry nadal za dużo.
  Trzecia poprawka w teście 10.

- 10.12, **1zj (koniec animacji lądowania ze sprintu):** runda 2 (koniec tak jak w grze) „o wiele lepsza”; jest teraz
  zwykłym ustawieniem. Skoki i ataki przy wrogach po poprawce filtra: bez różnicy (ani lepiej, ani gorzej).
- 10.12, **1zi (lądowanie, przycięte animacje lądowania):** ślizg w każdej rundzie; najlepsza runda 2 (bez trzymania
  prędkości i bez mostka): ślizg zlewa się ze zwolnieniem w „pseudo płynny rozpęd”, nadal nie jak trzeba. Zatrzymanie
  przy skoku na schody naprawione. Runda 3 nieważna (błąd odczytu ustawienia). Runda 2 jest teraz zwykłym ustawieniem;
  dalej 1zj.
- 10.12, **1zg (runda 6):** pliki moda, tylko oryginalna animacja spadania. Pierwsza ocena: przy zejściach bez przeskoku;
  po dłuższej grze w tej samej rundzie (gracz, wieczór 10.12) przeskok przy zejściu jednak jest, mniejszy albo tylko na
  prawej nodze. Animacja spadania z ER go wzmacnia, ale nie jest jedyną przyczyną.
- 10.12, **1zf (rundy 4 i 5):** z oryginalnymi plikami skoku / spadania / lądowania (wariant z paczki 0.5.9) i w grze bez
  moda przeskoku nie ma ani razu. Przyczyna jest w plikach animacji gracza z moda (1zg).
- 10.12, **1ze (przeskok stóp przy zejściu z krawędzi, po zejściu osobno, F8):** przeskok we wszystkich rundach: zwykłej,
  maska 7 i `[Original] Jump=1` (najwyraźniejszy przy 3, przy masce 7 może trochę słabszy, niepewne). Przy niskich
  zejściach (ok. 1–2 m) go nie ma. Kod skoku w DLL nie jest przyczyną; animacje spadania i lądowania były z moda (1zf).

- do 10.12, **4 i 10 (panel debugowy, hitboxy, zatrzymanie i zwolnienie czasu, noclip):** wszystko działa, kilka razy
  poprawiane i sprawdzone przez gracza.
- do 10.12, **5 (triggery Godfreya i Devonii):** sprawdzone, triggery zmienione; AI dalej poprawiane w wątku portów.
- do 10.12, **8 (Asylum i Stray Demon w zestawie testowym):** sprawdzone.
- 10.12, **3 (Centipede, macka):** w grze bez moda zachowuje się tak samo (nie da się trafić). Temat zamknięty, wrócimy
  na życzenie gracza.

- 07.12, **1zc i 1zd (przeskok nóg, maski `[Debug] JumpOffMask`):** przeskok przy maskach 1, 2, 4, 3, 5, 6; brak
  tylko przy 7. Każda grupa kodu skoku sama go daje (W-71). Dalej analiza, nie kolejne warianty.

- 07.12, **zawieszenia w walce z bossem (testy 6, 6b, 6c, 6d w TESTY.md; numer zbiegł się z testem agro):** Devonia.
  6: sonda pokazała, że flagę ruchu kasuje koniec obrotu w miejscu gry. 6b (`LockOnTurnClipOff=0`): bez zmian.
  6c (`[Original] LockOnRoll=1`): zawieszeń brak. 6d (zwrot do celu po omnirollu, `LockOnRollFaceTarget=720`):
  **zawieszeń brak**. Do zrobienia: zwrot za szybki po przewrocie do tyłu; prędkość zgadnięta, czeka na pomiar w ER.

- 07.12, **6 (wrogowie agrują z daleka, bisekcja A–K + poprawka):** agro robiły skrypty AI portów bossów
  (niezdefiniowane stałe `GOAL_*`). Po poprawce w `normal.bat`: Anor Londo bez agro, mimik nie chodzi; Sen bez agro;
  Devonia walczy jak przedtem. Ognisko w Anor Londo dalej się nie zapala (na Steamie działa): osobny temat.
- 06.12, **1y (skok: opadanie po krzywej ER, DLL dev 19:26):** zawiśnięcie i szybszy spadek wyglądają dobrze, nic
  nie szarpie; skok na stopień OK; atak z wyskoku chyba lepiej niż wcześniej. **Do poprawki:** pod niskim sufitem
  postać odbija się, opada i wisi ok. 5 cm nad ziemią do końca klipu (log: przyziemienie w oknie lotu nie kończy
  skoku, W-60). Przeskok nóg bez zmian.
- 06.12, **1z (`[Original] Jump=1`, zejście z krawędzi chodem / biegiem):** przeskoku nóg **nie ma**. Przeskok
  robi więc kod DLL skoku / lądowania.
- 06.12, **1x (JT66 w skoku z miejsca przesunięte poza lot):** przeskok nóg bez zmian; eksperyment cofnięty. Nowe:
  przeskok jest też przy zejściu z krawędzi w chodzie / biegu; ze sprintu (skok i zejście) go nie ma.
- 06.12, **2 (Gwyn: przejście do fazy 2, testy 5–8):** test 8 zaliczony: klęk po ciosie (z lekkim opóźnieniem po reakcji na trafienie, do przyjęcia), wbicie, wybuch, pełny pasek, faza 2, śmierć przy 0 HP; miecz przed Gwynem, nie w spódnicy. Po teście dodany łuk ostrza do pionu przy wbiciu (nie sprawdzony w grze, tylko Blender). Po drodze: test 5 (DLL nie widziała przejścia ze skryptu mapy, brak śmierci w fazie 2), testy 6–7 (reakcja na trafienie odrzucała wymuszony klęk; skrypt ponawia go teraz, aż ruszy).
- 06.12, **4 (panel debugowy):** zaliczone w grze: noclip (wejście, pion, wyjście, szybkość x1–x16 w obie strony),
  flagi 3–6, zapis i teleport pozycji, Ctrl+Alt+9 bez bossa (warp do ogniska), zapis stanu. Hitboxy wyłączone w buildzie
  (Ctrl+Alt+2 tylko sygnał). Zostaje: reset areny z pokonanym bossem.
- 06.12, **4b (hitboxy, diagnostyka, 3 testy):** nic się nie rysuje; kod rysujący zapisuje komendy, ale nikt ich nie odtwarza; zapis bajtu „All Draw Hit” wysypywał grę. Wstrzymane, szczegóły w nieoficjalnych notatkach (W-47…W-52).
- 06.12, **1p (JT51 do 0,7 s):** przeskok stopy przy szczycie bez zmian; eksperyment cofnięty z migawki.
  Gracz: opadanie wolniejsze niż w ER; wysokości bez wyraźnej różnicy (bieg może odrobinę wyżej).
- 06.12, **1t (przysiad na kości Master):** gracz: przysiad wygląda lepiej. Wysokość bez zmian (1,14 / 1,17 m).
  Przeskok stopy przy szczycie zostaje, także przy skoku z miejsca, zawsze w tym samym miejscu.
- 06.12, **1s (skok: TakeoffDip i wysokość z tabeli klipu):** wysokość 1,14 / 1,17 / 1,17 m (z miejsca / bieg /
  sprint; ER 1,13 / 1,17 / 1,18), oderwanie ok. 0,22 s. Gracz: wysokość lepsza. Zostaje: początek wznoszenia z
  miejsca wygląda źle (stopy w przysiadzie, W-40) i przeskok stopy przy szczycie.
- 05.12, **1f (wybór przeciwnika):** `c4050` (gracz: Kaiden Sellsword). `c4200` i `c5240`: skrypt AI odczytany
  niedokładnie, ich analizom nie ufać.
- 05.12, **test 1u (drugi unik po poprawce):** gracz: kolejkowanie działa. Bez DLL 9/10 szybkich kliknięć na końcu
  pierwszego (1 przy 0,21 s po starcie odłożone albo zgubione).
- 05.12, **test 1h:** bez DLL (z plikami moda, też bez `c0000.esd`) drugi unik nadal jest odkładany (0/5, 0/6).
- 05.12, **skos kamery (T21)** dograny i **normal / easy** (test 1b): gracz nie zauważył różnic, log też nie.
- 05.12, **test 1g (drugi unik):** bez moda wychodzi na końcu pierwszego (12/12), z modem wciśnięty przed końcem uniku jest odkładany do zatrzymania postaci (0/32), także po F5 i F6.
- 04.12, **porównanie ruchu:** tor w Dark Souls (T01–T20, T12, T16, T21) i w Elden Ringu (13 prób) oraz skoki P05,
  P08, P10 nagrane i przyjęte (05.12). Wybór przeciwników (40 postaci) zrobiony.
- 03.12 (nocna DLL 30.11 01:17), **test U zaliczony:** obrażenia z upadku ×0,75 (`DamagePercent=75`, `DeathHeight=26`),
  liczby z logu zgodne ze wzorem; gracz: w porządku. Paczka główna / wydanie mają jeszcze starsze ini.
- 03.12, **test S zamknięty bez dalszego strojenia:** hamowanie po puszczeniu gałki dobre; do poprawy w nowym module:
  dosuwanie w locie z miejsca, drobny przeskok stóp na szczycie, spowolnienie przy niektórych ścianach.

- 30.11 (nocna DLL z 30.11 00:18, jeszcze nie w paczce 0.5.8): skok w trybie powietrznym (`[Jump] AirMode=1`, kolizja przy wybiciu włączona). Gracz 23.11: zwykłe skoki i wysoki schodek dobrze; 30.11: „wydaje się w porządku”.
  - **Ściana (wersja 2):** od 0,4 s skoku DLL wylicza kierunek ściany i usuwa tylko ruch w nią. Log: 4 skoki ze sprintu w ścianę oddają grawitację przy −6,2 m/s jak na płaskim i lądują po ok. 0,81–0,84 s (na płaskim 0,89 s); bez wiszenia na szczycie. Wersja 1 (próba pełnym ruchem co 4. klatkę) zostawiała pod kątem i w narożnikach −1,5 m/s.
  - **Skok tuż po lądowaniu ze sprintu:** skok ze sprintu z płynną skalą prędkości poziomej. Log: +46 ms → 70% (5,0 m/s), +156 ms → 77% (5,5), +375 ms → 92% (6,5), +469 ms → 98% (6,9), po lądowaniu 7,1 m/s; bez okienka i przeskoku (przedtem 0,2–0,5 s po lądowaniu skok z biegu 4,8 m/s, potem nagle 7,1).
- 23.11 (poza paczką, `dist\mods\sound_test\`): podmiana dźwięków w `sound\frpg_main.fsb` przez `tools\fsb4_tool.py`. Estus i podniesienie przedmiotu zastąpione tonami testowymi 4,5 s (oryginał 2,5 s i 1,5 s); grają w całości, gra stabilna, obie flagi mono/stereo działają. Słychać mono, bo te próbki są 3D (dźwięk z pozycji w świecie); stereo tylko w dźwiękach 2D. Tony były ściszone o 14 dB, więc cicho — własne dźwięki normalizować. „Skrobanie” przy podnoszeniu jest też w zwykłym modzie: to osobny dźwięk animacji, nie bank.
- 17.11 (wydanie 0.5.7): kamera przy dużych wrogach i obrażenia od upadku.
  - **Kamera:** `[Camera] PushOut=0` łata test flagi pod RVA `0x23A023`, więc gra nie wypycha kamery przez strefę wokół dużych wrogów. Gracz: nie ma przeskakiwania, jest dużo lepiej. Kamera nadal czasem na krótko wchodzi w wroga tuż przy niej. Ukrywanie przez ChrFlags1 `0x800000` nie działa i jest usunięte; płynne wygaszanie (trop `camouflage`) na później.
  - **Upadek:** `[Fall] DamagePercent=60`, `DeathHeight=26` i ESD gracza z progiem śmierci 26 m (`tools\esd_fall_death.py`). Log: 21,1 m −779 HP (1327 → 548) i przeżycie; przy ×0,5 11,4 m −190, 17,7 m −455. Ubytek HP = wynik wzoru gry × maks. HP, co do punktu.
- 16.11 (na `main`): sprint przy namierzeniu w każdą stronę, wersja 3.1. Gracz: hamowanie i powrót do celu bardzo dobre, obroty w trakcie sprintu bardzo dobre, różne kąty bez błędów. Start jeszcze trochę drewniany: postać od razu się obraca i zwalnia (z logu: przy zmianie animacji biegu tyłem → bokiem → przodem prędkość spada z ~4 do 2,3–3 m/s, sprint dochodzi do 6 m/s dopiero po ~0,3 s). Poprawka startu: następna wersja.
- 15.11 noc (na `main`, wejdzie do następnego wydania): sterowanie w powietrzu przy dalekim skoku w dół. Postać obraca się do gałki przez cały lot, wolno jak w ER (60°/s); gracz: „na początku większa sterowność, potem mniejsza, ale działa”.
- 15.11 noc: Capra Demon jako Omen Killer w porządku. Gaping Dragon bez krytycznych problemów (gracz chce do niego kiedyś wrócić, ma potencjał).
- 15.11 wieczór (weszło do 0.5.3): skok z lądowaniem w bieg i w sprint, bez hamowania, bez poślizgu (także po skoku na wyższe), bez przeskoku rąk i broni w locie.
- 15.11 (decyzja): wstawanie po powaleniu zostaje jak w DSR. Pierwszy unik i ruch są w tych samych chwilach co w ER; ER różni się tylko wyglądem (postać wstaje ~0,3 s wcześniej) i krótszą nietykalnością na ziemi.
- 15.11 (po południu): bronie z unikalnym zestawem ruchów (Quelaag's Furysword, Dark Silver Tracer). Zwykłe ataki zostają unikalne, dodane (z wyskoku, ze sprintu) są z grupy broni, atak po przewrocie dobry. Atak z biegu Dark Silver Tracer wygląda jak R2: to oryginał DS1 (w DSR to sztylet, grupa 20; klip `a20_4500` jest taki sam w plikach gry). R2 ze sprintu w stylu ER mają na razie tylko młoty (grupy 33 i 35).

## Archiwum (testy zamknięte)

Poprawki z testów 0 i 1 są w głównym modzie od 0.5.6; skok od 23.11 działa w trybie powietrznym (aktualny test: S). Słowo „TERAZ” w treści poniżej odnosi się do 16–17.11.

Dawny nagłówek: 2026-11-17 (ok. 11:40), nocna DLL = `main` + diagnostyka. Wydanie 0.5.6 opublikowane: namierzanie v3.8d, sprint przy namierzeniu do v3.7d i poprawki skoku z punktów 0 i 1 są już w głównym modzie (ini i pliki). **Do sprawdzenia przy okazji: paczka 0.5.6 w grze** (`Launch_ER-Inspired_DSR_Remake.bat` po instalacji): namierzanie bez przeskoków, sprint przy namierzeniu, skok w sprincie na klawiaturze. **To jedyna aktualna lista testów.** Po każdym teście poprawiam ten plik.

Dawny opis uruchamiania (listopad):

- DLL ma to samo co wydanie 0.5.5, plus diagnostykę, F8, sprint przy namierzeniu v3.5 (punkt 0) i poprawki skoku (punkt 1).

0. **Sprint przy namierzeniu — przycisk uniku na padzie + pomiar kamery (nocna DLL z 17.11 10:19, `launch_test_all.bat`).** Przy zawieszeniu od razu F8.
   - **Zgłoszenie (17.11 rano, pad): przy namierzeniu sprint nie wchodził, potem zaczął; w prawo kilka razy unik od razu.** Log: DLL zna przycisk uniku / sprintu tylko z nauki i pamiętała jeden — w pliku był przycisk myszy `0x006` z sesji na klawiaturze. B na padzie (`0x10D`) nie był dla niej unikiem, więc przy namierzeniu unik w bok / do tyłu wychodził przy wciśnięciu (jak w grze bez moda), a sprint przy namierzeniu nie startował (47, 52, 87, 144, 154 s). 90–115 s na myszy działało; w 157,6 s DLL nauczyła się B i od 159,6 s pad działał.
   - **Poprawka:** osobny wyuczony przycisk dla klawiatury / myszy i dla pada (pad domyślnie B), aktywny ten, który wciśnięto ostatnio — w tej samej klatce, przed obsługą wejścia. Plik `er_engine_rollkey.txt` ma teraz trzy liczby (ostatni, klawiatura / mysz, pad); stary format z jedną liczbą działa. W nocnym folderze wpisane `269 6 269` (pad B, mysz 0x006). Sprawdź: na padzie od pierwszego wciśnięcia przy namierzeniu przytrzymanie = sprint w każdą stronę, krótkie wciśnięcie = unik po puszczeniu; potem zmiana na mysz i z powrotem bez „nauki”. W logu `roll key: 0x006 -> 0x10D (pad)`.
   - **Test gracza 17.11 ok. 10:25: pad i mysz działają** (przełączanie przycisku uniku OK).
   - **Kamera — pierwszy pomiar (17.11 10:25):** przeskok widoczny głównie w sprincie i tylko przy kilku przeciwnikach. Log: w 4 zdjęciach namierzenia w sprincie gracz nie wciskał namierzenia — gra sama zgubiła cel w trakcie sprintu DLL (`target lost`), a 5–9 klatek wcześniej kamera skręciła o ok. 40° (8–10° na klatkę). Dwa razy przy namierzeniu wstrzymanym w sprincie kamera skakała tam i z powrotem po 12–22° na klatkę, potem cel zgubiony. Wniosek: cel przełącza się sam / jest gubiony, gdy sprint oddala postać od celu i obraca ją tyłem; przy jednym przeciwniku nie ma na kogo przełączyć. **Wymaganie gracza:** na padzie cel może się zmienić tylko ruchem prawej gałki; na myszy wyraźnym ruchem myszy. Pola ChrFollowCam z tabeli CE okazały się innymi polami (pozycje); kierunek kamery bierzemy z macierzy aktualnej kamery.
   - **Drugi pomiar (nocna DLL 17.11 10:29):** w logu `lock target: point moved X m in one frame (another target?)` (z odległością, prawą gałką i stanem DLL) oraz `lock target: lost at X m`; w `cam_probe.log` punkt namierzenia, odległość i prawa gałka co klatkę. Do zrobienia: kilka przeciwników, namierzenie i sprint od celu / w bok, bez ruszania prawą gałką; przy przeskoku F8.
   - **Wynik drugiego pomiaru (17.11 ok. 10:35):** cel przeskakiwał sam między dwoma przeciwnikami (10,9 m od siebie) bez ruchu prawej gałki (0,00 / 0,01), raz 4 razy w 200 ms, zawsze w sprincie DLL przy 11–12 m od postaci, potem `lost at 11–12 m`. Zasięg `LockCamParam.chrLockRangeMaxRadius` = 15 m (nie zmieniany przy porcie kamery z ER). Hipoteza: gra mierzy zasięg od kamery, która przy namierzeniu stoi za postacią po przeciwnej stronie niż cel (ok. +3,8 m), więc przy sprincie od celu wypada on z zasięgu, gra bierze bliższego kamerze przeciwnika, kamera się obraca i tak w kółko. W kodzie: setter namierzenia gracza `FUN_140322200` (flaga PlayerIns `+0x1A0`, woła przełącznik trybu `0x37AC00`); wyboru celu jeszcze nie znaleziono.
   - **Test 17.11 ok. 10:50: „niewiele się zmieniło”, przeskoki dalej przy 11–12 m — zmiana nie była załadowana:** `launch_test_all.bat` bierze GameParam z `bossy_nightreign\files_bosses_param` (budowany z GameParam głównego moda przez `tools\boss_gameparam.py`), nie z paczki nocnej.
   - **(Wycofane, bez wpływu; skrypt `set_lock_range.py` usunięty — zasięg ustawia DLL, v3.8c) GameParam bossów 17.11 ~11:00:** zasięg namierzenia ×4/3 względem gry: 15 → 20 m (31 wierszy), 7 → 9,3 m (7 wierszy, ciasne miejsca), w `files_bosses_param` (`--bosses`) i w paczce nocnej. Skrypt `tools\set_lock_range.py` (zawsze od wartości z gry; `--main` dla głównego moda dopiero po teście; ponowne zbudowanie GameParam bossów bez `--main` gubi zmianę). Migawka: `work\snapshots\LOCKRANGE_BEFORE_2026-11-17_STABLE\`. Sprawdź przy kilku przeciwnikach: sprint od celu i w bok bez prawej gałki — cel nie powinien przeskakiwać ani znikać przy ~12 m; czy nie jest za daleko przy zwykłym namierzaniu (nowy cel do 20 m). W logu `lock target:`. Następny krok, jeśli przeskoki zostaną na granicy zasięgu: blokada samoczynnej zmiany celu (tylko prawą gałką / ruchem myszy).
   - **Test 17.11 ok. 10:55 (zasięg 20 m załadowany): „dalej źle”, zasięg się nie zmienił; na stojąco po przeniesieniu celu prawą gałką cel po 3 klatkach (47 ms) wraca sam na tego, na którego patrzę** (log: co ~400 ms para przeskoków A→B, B→A przy 11,7–11,9 m). Zasięg z `LockCamParam` nie jest tym ograniczeniem.
   - **TERAZ v3.8 `LockOnTargetGuard=1` (nocna DLL 17.11 10:53):** blokada samoczynnej zmiany celu. Każda zmiana celu w grze idzie przez jedną funkcję (`PadManipulator::SetLockTarget`, RVA `0x391970`, uchwyt celu w `manip+0x220`); DLL przepuszcza: nowe namierzenie, zdjęcie, ten sam cel, zmianę, gdy stary cel zginął / zniknął, i **jedną zmianę na jedno wychylenie prawej gałki / ruch myszy od spoczynku**. Resztę odrzuca (cel zostaje). Sprawdź: (1) kilku przeciwników, sprint od celu i w bok bez prawej gałki — cel się nie zmienia, kamera nie skacze; (2) na stojąco przeniesienie celu prawą gałką w lewo / w prawo — zostaje na nowym; (3) mysz: wyraźny ruch przenosi cel; (4) zabicie celu przy kilku przeciwnikach — jak w grze. W logu `lock target guard: switch … let through (powód) / refused`. Migawka: `work\snapshots\LOCKTARGET_BEFORE_2026-11-17_STABLE\`. Porównanie: `LockOnTargetGuard=0`.
   - **Test v3.8 (17.11 ok. 11:00): „nic się nie zmieniło”.** Log: hook działał, ale przepuścił wszystkie 37 zmian jako „stary cel zniknął” — wyszukiwanie postaci po uchwycie (`FUN_140371B50`) przyjmuje identyfikatory sieciowe, nie uchwyty `0x1002xxxx`, więc nic nie znajdowało. Widać też, że przy trzymanej prawej gałce gra przełącza A→B i po 16–30 ms B→A, co ~400 ms.
   - **TERAZ v3.8b (nocna DLL 17.11 11:00):** martwy cel rozpoznawany przez przejrzenie listy postaci (uchwyt = `ChrIns+8`, HP `+0x3E8`); nieznaleziony liczy się jak żywy (zmiana tylko gałką / myszą). Zasięg 20 m wycofany (bez wpływu: cel dalej ginął przy 11–12 m) — oba GameParamy przywrócone z `work\snapshots\LOCKRANGE_BEFORE_2026-11-17_STABLE\`. Utrata celu przy ~12 m to osobna sprawa (nie `LockCamParam`; `NpcParam.lockDist` = 0 u 506 z 556 wierszy) — do zbadania po blokadzie. Sprawdź jak w v3.8; w logu `lock target guard: … refused (…, old target alive / not found …)`.
   - **Test v3.8b (17.11 ok. 11:05): „bardzo podobnie albo tak samo”; problem tylko na granicy zasięgu, blisko sprint nic nie psuje.** Log: hook odrzucał każdą zmianę (gra chciała zmienić cel w każdej klatce), a punkt namierzenia i kamera i tak szły na drugiego przeciwnika — gra trzyma cel także w menedżerze celu, uchwyt w manipulatorze to kopia.
   - **Przyczyna granicy ~12 m (Ghidra):** menedżer celu `LockTgtManImp` (`[exe+0x1C7A138]`, pola nazwane w jego menu debug `FUN_14040D7D0`) ma własne, stałe zasięgi: od kamery 15 m w stożku ±60° (`+0x1550`), od postaci 15 m w stożku ±30° (`+0x1538`), dookoła postaci 4 m (`+0x1530`), max 15 m (`+0x152C`), oraz włącznik automatycznej zmiany celu (`+0x1571`). W sprincie od celu cel jest za plecami, trzyma go tylko stożek kamery, a kamera stoi ~3,8 m za postacią → 15 m od kamery = 11–12 m od postaci. `LockCamParam` tego nie zmienia.
   - **TERAZ v3.8c (nocna DLL 17.11 11:07):** `LockOnTargetGuard=1` wyłącza w menedżerze automatyczną zmianę celu (co klatkę), `LockOnRange=20` podnosi zasięgi od kamery i od postaci do 20 m (tylko w górę). Hook zmiany celu tylko loguje (`WITHOUT camera input` = zmiana bez gałki/myszy, nie powinna się już pojawiać). Sprawdź: (1) sprint od celu przy kilku przeciwnikach — cel trzyma się dłużej (do ~16 m od postaci), bez przeskoków, na końcu zwykła utrata; (2) na stojąco przeniesienie celu prawą gałką — zostaje; (3) mysz; (4) zabicie celu przy kilku przeciwnikach (możliwe, że teraz namierzenie się zwolni zamiast przejść na kolejnego — powiedz, czy to OK). W logu na starcie `lock target manager …` z wartościami gry.
   - **Test v3.8c (17.11 ok. 11:12): zasięg większy (cel trzyma się do ~17 m), po zabiciu celu namierzenie się zwalnia (gracz: OK, lepiej bez samoczynnego przeskoku, jak w ER bez auto-locka), ale na nowej granicy przeskok dalej jest** (mniej rażący). Log: 11 zmian bez gałki, zawsze przy ~17 m.
   - **Przyczyna (Ghidra, `FUN_14040B0F0`):** co klatkę menedżer ocenia kandydatów w zasięgu (`FUN_14040BE00`) i bierze najlepszego; aktualny cel ma ocenę maksymalną, ale tylko w zasięgu — po wyjściu wygrywa najlepszy inny. Ręczna zmiana (`FUN_14040C2C0`) tylko przenosi flagę „aktualny” na nowego (bez oceny).
   - **Test gracza v3.8d (17.11 ok. 11:20): „w końcu działa”.** Log: 0 zmian celu bez gałki / myszy, 14 ręcznych zmian przeszło, namierzenie zwalnia się na granicy 16,9–17,3 m (`lock released by the game`), po zabiciu celu też zwolnienie. W wydaniu 0.5.6: `LockOnTargetGuard=1` i `LockOnRange=20` w ini głównego moda (w kodzie domyślnie 0).
   - **v3.8d (nocna DLL 17.11 11:14):** gdy cel jest namierzony, ocena innych kandydatów w pętli wyboru (tylko wywołanie z `0x40BBBA`) zwraca −FLT_MAX: wygrać może tylko aktualny cel; gdy wyjdzie z zasięgu, gra sama zwalnia namierzenie (swoją ścieżką). Sprawdź: (1) sprint od celu przy kilku przeciwnikach — na granicy (~17 m) namierzenie się zwalnia, bez przeskoku; (2) ręczna zmiana gałką / myszą — działa; (3) nowe namierzenie po zwolnieniu — łapie normalnie. W logu `lock target guard: lock released by the game (N rival ratings blocked …)`, `target rating hook @0x40BE00: MH_OK`.
   - **Pomiar kamery (tylko nocna DLL, `ER_DIAG=1`):** przy każdym założeniu / zdjęciu namierzenia DLL zapisuje kamerę od 15 klatek przed do 60 po do `cam_probe.log` (obok logu), a w logu jedną linię `cam probe #N` z największą zmianą na klatkę po i przed. Do zrobienia: kilka razy zdjąć namierzenie w sprincie do tyłu i w bok, kilka razy w zwykłym biegu, najlepiej przy kilku przeciwnikach i z celem daleko / wysoko; napisz mniej więcej, kiedy przeskok był wyraźny.
   - **Test gracza v3.7d (17.11 ok. 01:00): ignorowania inputu nie zauważył.** Log: poprawka zadziałała raz (135,8 s: namierzenie w sprincie wstrzymane, zmiana kierunku → stan DLL od razu oddany grze, potem patrzenie szło za gałką). W tej samej sytuacji gra raz puściła swój zawrót 610 (zawrócenie gałki w ruchu swobodnym przy wstrzymanym przełączeniu, poza oknem v3.7) — gracz nie zgłaszał, do obserwacji.
   - **Test gracza v3.7c (17.11 ok. 02:00): zawrót przy zdjęciu namierzenia w sprincie przestał się odtwarzać** (log: 10 razy wyłączony, w oknie żadnego `TURN CLIP`). Dwa zawroty gry ok. 0,9 s po zdjęciu namierzenia (poza oknem, postać już w stronę biegu) — do obserwacji.
   - **Zgłoszenie: czasem input jest ignorowany** („biegłem w lewo, dałem S, postać biegła dalej w lewo”, skończyło się upadkiem). Log: namierzenie włączone w trakcie sprintu (107,1 s) → przełączenie wstrzymane (v3.5), a przez 2,3 s kierunek ruchu stał na 156° mimo zmian A / S / D. Przyczyna w DLL: przy wstrzymanym przełączeniu gra jest w ruchu swobodnym, gdzie sprint biegnie w stronę patrzenia, a gra skręca postać do gałki; DLL weszła w swój stan sprintu i co krok fizyki trzymała patrzenie, więc nic nie mogło skręcić postaci. Tak samo w trzech innych wstrzymaniach w tej sesji (0,8–1,7 s).
   - **v3.7d:** przy wstrzymanym przełączeniu sprintem steruje gra (DLL nie wchodzi w swój obrót / sprint); po sprincie DLL jak dotąd obraca postać do celu i puszcza przełączenie. Sprawdź: włącz namierzenie w trakcie sprintu i zmieniaj kierunek — postać ma skręcać za gałką; po puszczeniu sprintu obrót do celu.
   - **Zgłoszenie: kamera przeskakuje** przy zdjęciu namierzenia w sprincie (do tyłu najbardziej) i przy zmianie celu (duże przeskoki). **Doprecyzowanie gracza:** to nie obrót kamery o 180°, tylko lekki, szybki przeskok; przy zwykłym biegu go nie ma, więc powód jest związany ze sprintem przy namierzeniu. Wnioski (bez pomiaru): w biegu nie działa nic z DLL, a w sprincie w klatce zdjęcia namierzenia naraz kończą się stany DLL (trzymanie patrzenia w kroku fizyki, próg prędkości), gra zeruje rozpęd sprintu (DLL go przywraca) i wyłączany jest zawrót; w logu v3.7c postać bywała wtedy 6–28° od kierunku gałki (raz 141° w trakcie obrotu), więc gra mogła ją dokręcić w kilka klatek, a kamera za nią. Do pomiaru: kąt i pozycja kamery oraz patrzenie i prędkość postaci ±15 klatek wokół zdjęcia namierzenia, bieg i sprint dla porównania; potem złagodzenie. Przeskoki przy zmianie celu: sprawdzić, czy tak jest w grze bez moda. **Test gracza 17.11 ok. 01:00 (boss, jeden przeciwnik):** przeskoku prawie nie czuć. Hipoteza gracza: kamera po zdjęciu namierzenia wraca do ustawienia domyślnego, a przy jednym przeciwniku i biegu w miarę prosto różnica między kadrem namierzenia a domyślnym jest mała. Pomiar ma to rozstrzygnąć (kąt pionowy, odległość i FOV kamery przed i po zdjęciu namierzenia).
   - **Test gracza v3.7b (17.11 ok. 01:30):** zdjęcie namierzenia w zwykłym biegu OK (postać obraca się w stronę biegu, kamera stoi). W sprincie prosto do tyłu nadal bardzo niepłynny obrót, po skosie do tyłu czasem nadal zawrót. Log: zawrót (610 / 640) 16 razy, zawsze przy zdjęciu namierzenia w sprincie 126–179° od celu; poprawka v3.7b zadziałała raz. W klatce zdjęcia namierzenia gra ma zerowy kierunek ruchu (`TURN CLIP`: `sprinting 0`, `move dir -1`), więc v3.7b uznawała, że gałka stoi, i zostawiała zawrót gry. Niepłynny obrót to właśnie ten zawrót: animacja obraca postać o 180°, choć ta już patrzy w stronę biegu, i potem postać wraca.
   - **v3.7c:** zawrót wyłączony zawsze, gdy obracaniem postaci steruje DLL (obrót i sprint przy namierzeniu, powrót do celu), oraz przez 0,8 s po zdjęciu / założeniu namierzenia w trakcie sprintu DLL (postać już patrzy w stronę gałki). Poza tym w oknie sprawdzenie z v3.7b, z ostatnim kierunkiem gałki sprzed 150 ms. Zwykły zawrót gry (zawrócenie gałki w biegu bez namierzenia) bez zmian. W logu każdy „large turn” gracza z decyzją i powodem.
   - **v3.7 (`LockOnTurnClipOff=1`):** przy założeniu albo zdjęciu namierzenia z wychyloną gałką gra przez 0,8 s nie dostaje animacji obrotu w miejscu (602–605, 620), więc obraca postać płynnie. To samo w trakcie obrotu i sprintu DLL przy namierzeniu. DLL tylko na chwilę podmienia ich ID na −1; nie pomija żadnej animacji i nie dotyka sterowania ruchem (przyczyny zawieszeń w v3.3 i v3.6). Na stojąco (gałka puszczona) bez zmian.
   - **Test gracza v3.7 (17.11 ok. 01:00): sprint bokiem OK, przy sprincie do tyłu zawrót dalej.** Log: przy zdjęciu namierzenia w sprincie zawrót (610, raz 640) za każdym razem, gdy postać biegła 134–179° od celu (10 razy), nigdy przy 98–104° (bokiem, 4 razy); dwa razy też przy założeniu namierzenia po obrocie do celu (postać już 9–11° od celu). ID wyłączane w v3.7 to inne obroty. Zawrót 610 / 640 gra automat stanów gracza, gdy gra uzna, że kierunek, w który postać chce iść, zmienił się w ostatnich klatkach o ponad 105°. Przy zmianie namierzenia ten kierunek przeskakuje z celu na gałkę (albo odwrotnie), choć postać już tam patrzy, bo DLL obróciła ją wcześniej.
   - **v3.7b:** w tym samym oknie zawrót zostaje tylko wtedy, gdy postać naprawdę ma do obrócenia ponad 105° (do gałki bez namierzenia, do celu z namierzeniem). Zwykły zawrót gry, np. zawrócenie gałki w biegu bez namierzenia, bez zmian.
   - **Sprawdź:**
     - zdjęcie namierzenia w sprincie do tyłu, bokiem i po skosie do tyłu: bez zawrotu, bez zatrzymania, bez zawieszenia;
     - zdjęcie namierzenia w zwykłym biegu: bez zmian względem v3.7b (gracz: OK);
     - założenie namierzenia w biegu z celem z boku i za plecami; puszczenie sprintu przy namierzeniu (obrót do celu);
     - na stojąco: obrót do celu jak w grze;
     - przy okazji: przewrót i atak zaraz po zdjęciu / założeniu namierzenia.
   - W logu: `turn clips: large turn (U-turn clip) turned off (powód) / kept: facing …, stick/target …, … deg left`, `mode switch … (… during the DLL sprint 1)`, `window over`; wpis `TURN CLIP` = zawrót, który przeszedł.
   - Porównanie: `LockOnTurnClipOff=0` w nocnym ini = v3.5. Migawki: przed v3.7 `work\LOCKSPRINT_TURNCLIP_BEFORE_2026-11-17_STABLE\` (usunięta 2026-12-02), v3.7 `work\LOCKSPRINT_V37_2026-11-17\` (usunięta 2026-12-02), v3.7b `work\LOCKSPRINT_V37B_2026-11-17\` (usunięta 2026-12-02).
   - Co jest w v3.5 (bez zmian w v3.7):
     - **start:** gałka w bok / po skosie — bieg bokiem przez rozpęd (0,4 s), potem obrót i sprint; do tyłu obrót od 0,2 s; prędkość nie spada w trakcie obrotu (DLL tylko ją podnosi);
     - **namierzenie w trakcie sprintu:** sprint leci dalej, gra przechodzi w tryb namierzenia dopiero, gdy postać po sprincie patrzy na cel (< 20°); przewrót w tym czasie to zwykły przewrót w stronę gałki.
   - Wyniki: v3.2 „lepiej, fajnie wygląda”; v3.4/v3.5 „wejście w sprint działa”. v3.3 (pomijanie klipu obrotu) i v3.6 (wyłączanie bajtu `ChrCtrl+0x1B0`) dawały zawieszenia — wycofane. Ten bajt to włącznik całego sterowania ruchem, nie samych zawrotów.
   - **Znane w v3.5 (cel v3.7):** przy zdjęciu namierzenia w ruchu (sprint, bieg bokiem, tyłem) gra puszcza zawrót (animacja obrotu ok. 0,7 s z automatu stanów gracza).
   - Porównanie w `dist\mods\c0000_er_engine_night\bin\er_engine.ini`: `LockOnSprintLockGuard=0` (bez wstrzymania przy namierzeniu w sprincie), `LockOnSprintSpeedHold=0` i `LockOnSprintBackAngle=0` (= v3.1 z wydania 0.5.5).
1. **Skok: kurz, sprint, lądowanie — (nowe 16.11 noc, paczka nocna, `launch_test_all.bat`).** Zgłoszenie gracza: od 0.5.3 przy lądowaniu pył z dźwiękiem, skok w sprincie rozpędza się od nowa (małe hamowanie), z kilku schodków od razu długie lądowanie.
   - Co zmienione:
     - **pył i dźwięk:** z lądowania w bieg / sprint (904/905) usunięte pył i dźwięki lądowania skopiowane z lądowania DS1; z klipów skoku (900–902) usunięte zdarzenia lądowania DS1 od 0,65 s (od 0.5.3 klip gra do końca, więc odpalały przy dotknięciu ziemi);
     - **skok w sprincie:** sprint przy lądowaniu rozpoznawany też po stanie gry (licznik trzymania klawisza, flaga sprintu), więc działa na klawiaturze i na padzie (wcześniej tylko wyuczony klawisz — w logu przez 340 s pad zamiast klawiatury); przy lądowaniu w sprint DLL trzyma pełny rozpęd sprintu gry, więc po oddaniu sterowania gra już sprintuje;
     - **lekkie lądowanie (1750, postać staje):** od 3,5 m spadania zamiast 2 m (`c0000.esd` w paczce nocnej). Średnie (6 m) i ciężkie (12 m) bez zmian.
   - Sprawdź:
     - skok w biegu i w sprincie po płaskim, na klawiaturze: bez pyłu i dźwięku lądowania, po skoku w sprincie sprint leci dalej bez zwolnienia;
     - zeskok z kilku schodków (1,5–3 m) w biegu: płynny bieg dalej, bez zatrzymania;
     - wyższy zeskok (ok. 4–5 m): krótkie lądowanie gry jak dotąd;
     - przy okazji: skok z miejsca, z marszu, zaraz po lądowaniu unik / atak / puszczenie gałki.
   - **F8 po kilku skokach.** W logu: `land-to-run: 905 ... sprint key 1: learned …, game hold …` i `sprint ramp`.
   - **Test gracza 16.11 ok. 23:00 (klawiatura): „wygląda w miarę ok”.** Log (sesja z 3×F8):
     - wszystkie 14 lądowań ze sprintu jako 905, a ze skoków z biegu jako 904; przy każdym lądowaniu ze sprintu licznik trzymania gry > 0 (1,8–7,5 s) i flaga sprintu 1, przy skokach z biegu 0 — rozpoznanie nie zależy już od wyuczonego klawisza (w tej sesji wyuczony był akurat klawisz klawiatury 0x06);
     - rozpęd sprintu gry przy dotknięciu ziemi zawsze 0,00 → DLL 0,40, przy oddaniu sterowania nadal 0,40;
     - zeskoki 2,8 i 3,4 m (od początku spadania): bieg / sprint dalej bez zatrzymania; 4,0 m: lekkie lądowanie gry (1750) — próg 3,5 m działa; ciężkie lądowanie (1760) raz, po zbiegnięciu z krawędzi z ~12 m (z utratą HP) — zgodnie z grą;
     - **zostaje:** ok. 1,05 s po lądowaniu ze sprintu, jeśli sprint trwa, prędkość spada na 2 klatki do 2,42 m/s (40% z 6,06). Profil prędkości po oddaniu sterowania jest za każdym razem identyczny co do klatki, także przed zmianą: to ruch z klipu 905, który gra do swojego końca (~1,35 s) mimo zakończenia go przez DLL, a dwie ostatnie klatki mają 40% prędkości. Rozpęd sprintu tego nie zmienia (wcześniejsze przypuszczenie o ponownym starcie sprintu gry było błędne). Przy skoku z biegu (904) koniec klipu przechodzi płynnie w bieg 4,15.
   - **v1 (16.11 ok. 23:10):** stały próg 5,5 m/s po lądowaniu ze sprintu. **Test gracza ~23:15:** zwolnienia już nie ma, skok w sprincie działa, ale po skoku trochę w dół czasem lekki poślizg (sprint i bieg); skok z biegu ma lekkie „przyciąganie”. Log (4×F8): przy skoku w dół (zbocze, schody) trzymanie prędkości z 0.5.3 (`LandRunRootHold`, 130 ms z prędkością pionową −0,16 m/s) unosiło postać poziomo nad terenem, gra wchodziła w spadanie na 0,2–0,5 s, a po nim ruszała z miejsca (4,0 → 1,0 m/s i 0,4 s rozpędu = „przyciąganie”); próg v1 podbijał to ruszanie do 5,5 m/s (11 kroków = poślizg). Koniec klipu 904 ma ten sam spadek co 905: 4,15 → 1,20 m/s na 2 klatki.
   - **v2 do testu (16.11 ok. 23:20, nocna DLL; migawka v1: `work\JUMP_FLOOR_V1_2026-11-16\` (usunięta 2026-12-02)):**
     - trzymanie prędkości po dotknięciu ziemi ustawia tylko prędkość poziomą (w kroku fizyki), pionową zostawia grze — postać idzie w dół za zboczem i schodami;
     - zamiast progu `[Jump] LandDropBridge=1`: przez 0,9 s po oddaniu sterowania (bieg i sprint) nagły spadek prędkości (poniżej 60% poprzedniej klatki, postać na ziemi od ≥ 0,1 s) jest podtrzymany najwyżej 3 klatki. Ruszanie z miejsca po spadaniu, zatrzymanie na ścianie i lot zostają bez zmian.
   - Sprawdź: skoki w biegu i w sprincie w dół zbocza / schodów (bez poślizgu, bez „przyciągania”), po płaskim (bez szarpnięcia ok. 1 s po lądowaniu), kilka skoków jeden po drugim, skok pod ścianę. F8 po kilku skokach — w logu `speed bridge off … bridged N physics steps` (spodziewane: 2 kroki przy końcu klipu). Porównanie: `LandDropBridge=0`.
   - Niezałatwione: gdy po lądowaniu postać naprawdę zejdzie z krawędzi (spadanie gry), po drugim dotknięciu gra rusza z miejsca — wtedy trzeba by puścić lądowanie w bieg drugi raz.
   - **Test gracza v2 (16.11 ok. 23:30): zsuwanie zniknęło.** Zostało „minimalne szarpnięcie przy prawie każdym skoku (poza w miejscu)”, akceptowalne. Log (45 lądowań, 2×F8): mostek działa (1–2 klatki przy końcu klipu, najniższa 1,20 / 2,46). Szarpnięcie = koniec 130 ms trzymania prędkości: od ok. 150 ms po dotknięciu ziemi ruch przejmuje sam klip lądowania — bieg 4,60 → 3,90 → 4,25 → 4,54 → 4,77 m/s (wahanie ±0,35–0,7 m/s przez 200 ms, w prawie każdym lądowaniu z biegu), sprint 5,2–6,0 → 6,37 w jednej klatce (gdy w powietrzu był wolniejszy). Do tego przy puszczonym sprincie tuż przed lądowaniem pierwsza klatka 6,95 → 4,60. Pomysł (mały, ten sam hak): od dotknięcia ziemi do końca okna mostka prędkość pozioma zmienia się najwyżej o ~0,15 m/s na klatkę, a trzymanie startuje od prędkości z powietrza.
   - **v3 do testu (16.11 ok. 23:30, nocna DLL; migawka v2: `work\JUMP_BRIDGE_V2_2026-11-16_STABLE\` (usunięta 2026-12-02)):** `[Jump] LandSmoothRate=15` — od dotknięcia ziemi do 0,9 s po oddaniu sterowania prędkość pozioma zmienia się najwyżej o 0,15 m/s na klatkę (~9 m/s², jak rozpęd biegu w grze), kierunek zostaje gry; trzymanie po dotknięciu ziemi zaczyna od prędkości z lotu. Mostek dalej łapie nagłe spadki najpierw. Nie działa w powietrzu, przy ścianie (< 0,5 m/s), po puszczeniu gałki ani przy żadnej akcji (skok, unik, atak, spadanie). Sprawdź: skoki z biegu i w sprincie po płaskim i w dół — bez szarpnięcia ok. 0,15 s po lądowaniu; puszczenie sprintu tuż przed lądowaniem (płynne zwolnienie do biegu w ~0,25 s); skok pod ścianę; unik / atak zaraz po lądowaniu. F8 — w logu `speed bridge off … smoothed N steps, largest cut …`. Porównanie: `LandSmoothRate=0` (= v2).
   - **Test gracza v3 (16.11 ok. 23:40): „nadal czuć lekkie przyciąganie, szczególnie przy biegu bez sprintu; poza tym ok”.** Log (21 lądowań, F8): zmiany prędkości już najwyżej 0,15 m/s na klatkę (szarpnięcia zniknęły; unik 710 i atak zaraz po lądowaniu kończą okno poprawnie). Zostaje fala prędkości z samego klipu ER: bieg 4,60 → 4,22 → 4,75 → (po oddaniu sterowania) spadek do 4,15 przez 0,4 s — klip ER „Land_To_Run” prowadzi do biegu ER (~4,7 m/s), a bieg DSR to 4,15, więc po rozpędzeniu gra ściąga postać z powrotem (to jest „przyciąganie”). Sprint podobnie (klip ~6,5–6,9, sprint DSR 6,06), ale różnica względnie mniejsza. Pomysł v4: w oknie trzymać prędkość biegu / sprintu DSR (4,15 / 6,06) z tym samym limitem zmian, kierunek z gry; gdy prędkość gry odbiega o > 1 m/s (gracz zmienia tempo, ściana) i w ostatnich 0,3 s okna — za grą.
   - **Gracz: „to wygląda na przyciąganie w dół, nie do tyłu”.** Przyczyna (klipy ER, wysokość miednicy w modelu): oba klipy lądowania ER zaczynają się głębokim przysiadem — miednica 0,93 m w locie → 0,54 m w 0,07–0,13 s, prosto dopiero ok. 0,47 s. Lądowanie w bieg startowało od 0,15 s (miednica ~0,56 m: ciało spadało o 37 cm w 0,1 s przejścia), w sprint od 0,30 s (~16 cm) — stąd „w dół”, mocniej przy biegu. Skok z miejsca kończy się lądowaniem gry, bez tego klipu. Wybicie też ma dołek (−0,30 m w 0,13 s, z miejsca −0,34 m), ale tam gracz go nie czuje. v4 (prędkość pozioma) odłożone — nie o to chodziło.
   - **Do testu (16.11 ok. 23:50, tylko nocne ini, bez przebudowy DLL):** `LandRunStart=350`, `LandDashStart=350` (było 150 / 300): przysiad przy lądowaniu ok. 17 cm w biegu i 13 cm w sprincie; prędkość klipu w tym miejscu to już bieg / sprint. Sprawdź: skoki z biegu i w sprincie — czy zniknęło przyciąganie w dół, czy lądowanie nie jest za „sztywne” (bez żadnego ugięcia). Jeśli za mało ugięcia: 300; jeśli dalej ciągnie: 400 (ok. 11–12 cm).
   - **Test gracza (16.11 ok. 23:45): przyciąganie w dół zniknęło („nie przyciąga całego modelu”).** Zostało: patrząc z tyłu, przy lądowaniu z biegu i sprintu ręce „przyciągane do ciała” — mignięcie jak dawniej w locie (900 → 1550). Z marszu i z miejsca nie ma (lądowanie gry, ręce wracają powoli). Przyczyna (pomiar klipów ER, dłonie względem szyi): w pętli lotu (1550 ← `202040`) ręce rozłożone, dłonie ok. 1,0 m od siebie, przy bokach; w 904 / 905 od 0,35 s ręce już przy ciele w ruchu biegu (0,65 m, prawa dłoń 0,42–0,51 m w przód; od 0,15 s było 0,77 m). Przejście 100 ms przesuwało prawą dłoń o ok. 45 cm, ok. 3,5× szybciej niż w samym klipie ER.
   - **Do testu (16.11 ok. 23:55, tylko nocne ini):** `LandRunBlendIn=250` (było 100) i `LandRunRootHold=250` (było 130, trzymanie prędkości na całe przejście). Ręce przechodzą z pozy lotu w ok. 0,25 s, mniej więcej w tempie klipu ER. Przysiad wychodzi jeszcze płytszy (ok. 2–6 cm). Sprawdź z tyłu: skoki z biegu i ze sprintu — czy ręce nie migają, czy lądowanie nie jest za „sztywne” i czy nie wraca ślizganie (trzymanie prędkości dłużej). Za sztywne: `LandRunStart` / `LandDashStart` 300. Ręce dalej za szybko: `LandRunBlendIn` 300 (i `LandRunRootHold` tyle samo). W logu z tego testu jeden skok ze sprintu (prędkość 6,5) wylądował w bieg (904), bo sprint był puszczony w powietrzu — jak w ER.
   - **Test gracza 250 ms (16.11 ok. 23:55): „wygląda lepiej, ale nadal trochę przeskakuje, absolutnie akceptowalne”.** Ślizganie nie wróciło, lądowanie nie jest za sztywne, puszczony sprint w powietrzu → lądowanie w bieg (sprawdzone celowo, OK).
   - **Do testu (tylko nocne ini):** `LandRunBlendIn=350`, `LandRunRootHold=350` (sam klip ER przenosi ręce w ok. 0,35 s; oddanie sterowania grze i tak dopiero po 450 / 500 ms). Sprawdź z tyłu ręce, a do tego nogi w pierwszych krokach — dłuższe przejście może dać „pływające” nogi (poza nóg z lotu miesza się dłużej z biegiem). Jeśli nogi pływają albo lądowanie robi się za miękkie: wróć do 250 albo 300 (oba klucze tyle samo).
   - **Test gracza 350 ms (16.11 ok. 23:55): fizyka dobra, nic nie pływa; w sprincie nadal minimalny przeskok rąk, przy skoku w górę (na wyższy poziom) wyraźny.** Log (50 lądowań): wszystkie 7 skoków w górę (+0,4 do +1,3 m) lądują w 688–704 ms, gdy klip skoku jeszcze gra; gra w tej samej klatce kończy warstwy 7/23 (`-1`), czyli zdejmuje dopiero co puszczone 904 / 905, a DLL puszcza je ponownie klatkę później („started again”). Przez tę klatkę widać pozę biegu gry, a nowe przejście startuje już z niej, nie z pozy skoku — stąd wyraźny przeskok. Przy lądowaniu z pętli lotu gra kończy wcześniej tylko warstwy 8/24 i tego nie ma. 4 z tych 7 skoków to sprint, więc część „minimalnego” przeskoku w sprincie to pewnie to samo.
   - **Do testu (16.11 ok. 23:59, nocna DLL przebudowana, 314 368 B; migawka sprzed: `work\JUMP_ARMS_BEFORE_2026-11-16_STABLE\` (usunięta 2026-12-02)):** `[Jump] LandKeepOnGameEnd=1` — w ciągu 200 ms od startu lądowania DLL nie przepuszcza `-1` gry na warstwach 7/23, a gra dostaje taki wynik, jaki sama by zwróciła (`{-1, warstwa}`, z dekompilacji `FUN_14037a040` / `FUN_140439c90`). Stan gry jest jak przy zwykłym lądowaniu z pętli lotu, klip lądowania zostaje, a przejście idzie z pozy skoku. Sprawdź: skoki z biegu i ze sprintu na wyższy poziom (schodek, skrzynia, ok. 0,5–1,3 m), patrząc z tyłu — czy zniknął przeskok rąk; czy zaraz po takim lądowaniu działają unik, atak, puszczenie gałki i kolejny skok (bez zawieszenia). F8 — w logu `land-to-run: the game's end of layers 7/23 … skipped` zamiast `started again`. Porównanie: `LandKeepOnGameEnd=0`.
   - **Test gracza (17.11 ok. 00:03): „nie widzę szczególnej różnicy”.** Bieg po płaskim idealnie; przy skoku w górę (bieg i sprint) dalej lekki przeskok rąk, w sprincie po płaskim lekko zauważalny. Log (49 lądowań): poprawka działa technicznie — 11 skoków w górę, za każdym razem `-1` gry pominięte, ani jednego `started again`; bez zawieszeń po tych lądowaniach (jedna naprawa flagi ruchu 52 s po zwykłym lądowaniu, niezwiązana). Poza rąk w klipie skoku w chwili lądowania (0,69 s: dłonie 0,95 m od siebie, prawa 0,15–0,2 m w przód) jest prawie taka jak w pętli lotu, więc różnica to raczej sposób przejścia: po płaskim lądowanie wchodzi na pustą warstwę 7, a pod nim gaśnie pętla lotu na warstwie 8; przy skoku w górę lądowanie zastępuje klip skoku na tej samej warstwie 7. W sprincie klip 905 od 0,35 s ma prawą dłoń w najdalszym wymachu w przód (0,51 m), który zaraz wraca — wygląda jak machnięcie.
   - Dalsze pomysły (niepewny efekt, na później): przy skoku w górę przełożyć pozę skoku na warstwę 8/24 i wygasić ją jak pętlę lotu (kilka klatek sterowania warstwami); albo przerobić początek klipów 904/905 (płytszy przysiad, ręce bez zmian) i startować je wcześniej.
   - Powrót: `work\JUMP_DUST_BEFORE_2026-11-16_STABLE\` (usunięta 2026-12-02) (pliki ruchu paczki nocnej, DLL, kod, narzędzia); próg lądowania = usunąć `files_c0000_night\chr\c0000.esd.dcx`.

# Przeniesione z TESTY_TECH.md 05.12: testy S i U (03.12)

## S i U, wynik z logu (2026-12-03, nocny log, sesja od wiersza 452169)
- Skoki płaskie: szczyt 1,36–1,39 m po ok. 0,48 s; lądowanie 1,00–1,05 s (bieg, sprint), 1,09–1,22 s z miejsca.
- Prędkość pozioma: bieg 4,77, sprint 7,10 m/s. `rozped: koniec` 114, `limit czasu` 0, `HANG probe` 0, F8 7 razy.
- Upadek 14,84 / 15,41 / 16,21 m: −817 / −881 / −976 przy 2139 HP, zgodnie ze wzorem.
- Skoków na strome zbocze gracz nie robił (utknięcie 5a niesprawdzone; nowy moduł lotu i tak dostaje wykrywacz utknięcia).
- Wrażenia gracza (03.12), wymagania dla nowego modułu lotu, obecnego skoku nie stroić:
  1. Skok z miejsca + krótkie W: postać **nie** przesuwa się płynnie.
  2. Puszczone W z biegu / sprintu: zwalnia bez zatrzymania, dobrze.
  3. Długość / ciężar skoku: za mało, żeby ocenić.
  4. Przeskok pozy w kilku wariantach skoku, drobny (same stopy), **w najwyższym punkcie**; F8 po każdym (znaczniki w
     sesji od wiersza 452169).
  5. Nic gorzej; niektóre ściany nadal spowalniają (możliwe, że kolizje DSR nie są pod skok; niesprawdzone). Ataki z
     wyskoku nadal niedopracowane.
  6. Obrażenia z upadku (`DamagePercent=75`): w porządku.

## Opisy testów S i U (stan sprzed 03.12; launchery już nieaktualne)

Oba testy w jednym uruchomieniu: `dist\mods\bossy_nightreign\launch_test_all.bat`. Najpierw S.

S. **Skok: sterowanie w locie i hamowanie po puszczeniu gałki — nocna DLL 30.11 01:17 (`launch_test_all.bat`).** Test 01:12: sterowanie lepsze; skok ze sprintu opadał za wolno (lądowanie 1,06–1,08 s, z klipem było 0,89–0,91 s). Decyzja gracza: jedna spójna grawitacja zamiast osobnej na każdy skok, więc wszystkie skoki i ataki z wyskoku spadają teraz z `[Jump] FallGravity=16` (wartość ataków z wyskoku, już sprawdzona). Skok z biegu będzie przez to ok. 0,06 s krótszy w powietrzu niż w teście 01:12. Test 00:57: przeskok rąk przy spadaniu zniknął, opadanie od szczytu jedną parabolą (12 m/s², w logu 12,9) działa. Dwa błędy poprawione: (1) dosuwanie gałką w locie przesuwało pozycję, a od trybu powietrznego (23.11) fizyka ją nadpisuje, więc w skoku z miejsca W nic nie robiło, a pod koniec klipu rozpęd dostawał naraz 2 m/s (przeskok); teraz to prędkość, która przy W narasta (6 m/s²) i po puszczeniu powoli wygasa (3 m/s²); (2) puszczenie W w biegu zatrzymywało postać w powietrzu; teraz skok z biegu i ze sprintu zwalnia przez 0,4 s do 40% prędkości (`[Jump] ReleaseBrake=400`, `ReleaseKeep=40` w nocnym ini).
   - Skok z miejsca, potem jedno lub dwa krótkie W: postać płynnie przesuwa się w powietrzu do przodu i trochę dryfuje po puszczeniu; W trzymane: dalej, bez przeskoku na końcu.
   - Skok z biegu i ze sprintu, puść W tuż po wybiciu i w połowie lotu: wyraźne zwolnienie, bez zatrzymania; z W trzymanym: odległość jak dotąd.
   - Skok w dół z krawędzi, w ścianę, na wysoki schodek, atak z wyskoku: jak dotąd; ręce bez przeskoku.
   - F8. W logu `jump fall gravity: apex at … kept …%, drift … m/s` i `kept …%` w wierszu `rozped: spadanie od`.
   - Skok ze sprintu, z biegu i z miejsca na płaskim: opadanie wszędzie tak samo szybkie; sprint szybszy niż w teście 01:12, bieg odrobinę szybszy. Czy któryś skok nie wygląda teraz na za krótki albo zbyt „ciężki”?
   - Skok z biegu w dół z krawędzi (gracz 01:12: „przeskok, nogi jakby już w biegu, nie ma rozpędu”): zrób 3–4 takie skoki i przy tym, który wygląda źle, naciśnij F8 od razu po lądowaniu. Zapamiętaj, czy przeskok jest w powietrzu (zaraz po szczycie / w połowie spadania), czy w chwili dotknięcia ziemi.
   - Strojenie bez przebudowy (nocne ini): `ReleaseKeep` (ile zostaje), `ReleaseBrake` (jak szybko), `FallGravity` (opadanie).

U. **Obrażenia od upadku ×0,75 (nocna paczka, `launch_test_all.bat`, ini 23.11).** `[Fall] DamagePercent=75` (było 60), `DeathHeight=26` bez zmian, DLL i ESD bez zmian.
   - Oczekiwane przy tym samym obciążeniu co 17.11 (współczynnik ciężaru ok. 0,88): z 21 m ok. 970 HP przy 1327 maks. HP, z 11 m ok. 270 HP, z 17 m ok. 630 HP. Wzór: (h / 23,1)² × współczynnik ciężaru × maks. HP.
   - Same obrażenia zabijają od ok. 24,6 m przy średnim obciążeniu, od 23,1 m przy ciężkim; przy lekkim do 26 m (próg ESD) i to jest w porządku.
   - Zrób 2–3 skoki z różnych wysokości, potem F8.

## 1za / 1zb (06.12, wieczór)
- **1za zaliczony:** pod niskim sufitem postać od razu staje na ziemi; krzywa, zeskoki i skoki „bardziej eldenowe”. Jednorazowe dosuwanie przy skoku na stopień (F8, znacznik 1 o 63735 ms), nieodtworzone.
- **1zb:** przeskok nóg bez zmian przy wyłączonych wszystkich kluczach lądowania. Gracz: przeskok zawsze krótko po starcie (poniżej 1 s), także przy zeskoku i skoku z biegu, tylko dolna część ciała; ze sprintu brak.
