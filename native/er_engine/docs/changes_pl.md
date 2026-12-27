### 0.7.4

Wersja testowa (pre-release).

- **Centipede Demon:** lawa na jego arenie nie zabiera życia w czasie walki. Po zwycięstwie, od następnego wczytania, pali jak w grze. Jego najwyższy skok nie wylatuje już ponad sufit.
- **Ordovis, Devonia i Gwynfrey:** jedno tupnięcie zabiera życie raz. Dotąd tuż przy nodze trafiała osobno stopa i dwa rzędy kolców, razem ponad jedną trzecią paska życia. Kolce lecą tak samo jak przedtem.

### 0.7.3

Wersja testowa (pre-release).

- **Okno moda także na Linuksie.** Plik `Setup_Linux`: te same presety, opcje, klawisze i mody graficzne co na Windowsie. Nie trzeba już terminala; w Steamie wklejasz raz jedną linię, którą pokaże okno.
- **Mniej plików.** W folderze moda są teraz trzy: `Setup.bat`, `Setup_Linux` i krótkie `README.txt`. Gra z logiem i co-op uruchamiają się z okna (Ustawienia).
- **Podręcznik.** Wszystkie opisy są na jednej stronie, pod przyciskiem „Podręcznik” w oknie.
- **Co-op:** okno pyta o folder Seamless Co-op zwykłym wyborem folderu, bez czarnego okna.
- **Mod Engine 2:** okno ma przycisk „Pobierz”, który otwiera właściwą stronę.
- Aktualizacja z 0.7.2 i starszych sama porządkuje folder. Ustawienia zostają. Jeśli masz własny skrót do `Launch_with_logs.bat` albo `Launch_SeamlessCoop.bat`, zrób go od nowa: te pliki są teraz w folderze `setup`.

**Możliwe błędy w 0.7.3**

- **Linux:** okno było sprawdzane na Ubuntu z próbnym Steamem, bez samej gry.

### 0.7.2

Wersja testowa (pre-release).

**Uczciwe trafienia bossów**
- **Taurus Demon:** uderzenie topora ma krótką falę, w tej samej chwili co kurz, i mniejszy zasięg. Leżący topór nie rani.
- **Asylum Demon:** po skoku fala rani w chwili lądowania, a nie po nim. Wystarcza jeden dobrze zrobiony przewrót.
- **Gaping Dragon:** nie rani stopami, na których stoi. Przy obrocie, kroku i szarży rani jak dotąd.
- **Ornstein i Smough:** wielki Ornstein nie rani włócznią, która już się zatrzymała. Naprawiony błąd oryginalnej gry: gdy jeden ginął w chwili ataku drugiego, po przerywniku w sali zostawał niewidoczny cios.

**Sterowanie**
- **Skok na klawiaturze jest pod klawiszem „Skok” z ustawień gry (domyślnie spacja), a nie na stałe pod `J`.** Jeśli masz w grze pod spacją także przewrót (tak jest domyślnie), skok zostaje pod `J`, dopóki nie dasz przewrotowi innego klawisza. Zrobisz to jednym kliknięciem w oknie moda, na stronie „Gra”. Pad bez zmian: L3.

**Grafika**
- **Strona „Mody graficzne” w oknie moda:** trzy polecane mody innych autorów z linkami. Pobierasz mod z Nexus Mods, a okno samo znajduje plik w Pobranych, rozpakowuje go i dodaje. Same mody nie są częścią tej paczki.
- **Łagodniejsze światło w Izalith** (Demon Ruins i Lost Izalith), osobna opcja: skały nie są już czarne, a lawa nie zalewa obrazu.

**Możliwe błędy w 0.7.2**

- **Mody graficzne:** nie były jeszcze sprawdzone w grze razem z tym modem. Jeśli gra przestanie się uruchamiać, wyłącz ostatnio dodany.
- **Taurus Demon:** zasięg fali jest dobrany na próbę.

### 0.7.1

Wersja testowa (pre-release).

- **Axe of Gwynfrey** (dawniej Axe of Godfrey, po polsku „Topór Gwynfreya”) wygląda teraz tak jak topór, którym walczy Gwynfrey: z oboma ostrzami, pomniejszony do rozmiaru broni gracza. Nowa nazwa, opis i ikona. Siła bez zmian. Topór z wersji 0.7.0 zmieni się w zapisie sam.
- **Taurus Demon** rani tylko tym, co widać. Stopy nie biją już przy obrocie w miejscu i przy krokach w bok. Zniknął niewidoczny drugi cios, który trafiał po uderzeniu, gdy topór już leżał. Dotyczy też Taurus Demonów w Demon Ruins.
- **Pinwheel** jest trudniejszy: krótsze przerwy, szybsze ataki, więcej ataków z bliska i więcej życia (ok. 2200 zamiast 1326). Kopie też czekają krócej.
- Taurus Demon i Pinwheel mają w oknie moda osobne opcje. Szybsze ruchy Pinwheela należą do opcji „Szybsze tempo bossów”.

**Możliwe błędy w 0.7.1**

- **Pinwheel:** wartości są dobrane na próbę. Może się okazać za trudny na początek Catacombs albo nadal za łatwy.
- **Taurus Demon:** hitboxy sprawdzone w danych i w krótkiej próbie, nie w całej walce.

### 0.7.0

Wersja testowa (pre-release).

**Nowe okno moda** (`Setup.bat`, po polsku i po angielsku)
- **Presety na pierwszym ekranie:** Normal, Easy, Oryginalni bossowie i Tylko ruch. Wybierz i kliknij **GRAJ**.
- **Wszystkie opcje osobno:** każda funkcja ruchu, każdy przerobiony boss, każdy nowy przeciwnik i dodatkowe ognisko przed Bed of Chaos. Opis: „Presety i opcje” wyżej.
- To samo na Linuksie: `Setup.sh --preset`, `--on`, `--off`, `--options`.
- **Po aktualizacji ustawienia zostają.** Kto miał wariant Easy, ma preset Easy, a wyłączone ognisko zostaje wyłączone.
- Pliki bossów leżą teraz w osobnych folderach w `files\bosses`, po jednym na opcję.

**Nowa broń**
- **Axe of Godfrey** (od 0.7.1 „Axe of Gwynfrey”) — wielki topór z Elden Ringa, nagroda za Gwynfrey w Anor Londo, jeden na postać. Jeśli Gwynfrey już u Ciebie nie żyje, topór przyjdzie po wejściu do Anor Londo. Wymaga 42 siły (28 oburącz) i 14 zręczności, waży 20, ulepsza się go Twinkling Titanite do +5. Ma ruchy zwykłych wielkich toporów, także z biegu, z przewrotu i z wyskoku. Żywic i czarów na broń nie da się na niego nałożyć.

**Naprawione**
- Skrót na pulpicie nie powstawał, gdy ścieżka moda zawierała litery, których nie zna systemowe kodowanie Windows.

**Możliwe błędy w 0.7.0**

- **Axe of Gwynfrey:** siła dobrana z porównania z toporami z gry, sprawdzona na nieruchomych wrogach, nie w zwykłej walce. Silny atak z wyskoku z ok. 5 m potrafi nie dosięgnąć. Topór zostaje w zapisie: w grze bez moda albo ze starszą wersją jego miejsce jest puste, a postać bije pięściami; po powrocie do tej wersji topór wraca.
- **Własny wybór:** sprawdzone jest, że gra dostaje właściwe pliki, ale nie każda walka przy każdej mieszance. Jeśli coś jest nie tak, napisz, które opcje były włączone (są w `bin\er_engine.ini`, sekcje `[Launcher]` i `[Content]`).
- **Linux:** sprawdzone tylko na próbnej instalacji Steam, bez uruchomienia gry.

### 0.6.0

Wersja testowa (pre-release). Dużo zmian u bossów; sprawdzone w krótkich, w dużej części automatycznych próbach w grze, jeszcze bez normalnego przejścia. Lista rzeczy do sprawdzenia i możliwych błędów: „Możliwe błędy w 0.6.0” niżej.

**Nowy boss**
- **Demon Prince z Dark Souls III** (Demon Ruins, plac po Ceaseless Discharge; zamiast stada Taurus Demonów) — najpierw dwa demony, Demon in Pain i Demon from Below, potem Demon Prince. Druga faza zależy od tego, który demon zginie ostatni: laser albo deszcz meteorów. 40 000 dusz. Lawa musi być już wyschnięta.

**Przerobieni bossowie**
- **Capra Demon:** komplet ruchów Omen Killera z Elden Ringa (postawa, chód, bieg, odskoki i pary ciosów) i **większa arena** z pustym środkiem, żeby kamera miała miejsce. Schody z podestem zostają.
- **Gaping Dragon:** skrzydła i ramiona nie przeskakują między ciosami, a kurz, wstrząs i obrażenia po skoku są w chwili lądowania.
- **Ornstein i Smough, Quelaag i inni:** szybsze ataki, w drugiej fazie Ornstein i Smough częściej łączą ciosy. Po staremu: `BossTempo=0` w sekcji `[Bosses]`.
- **Wybuchy jako fala:** u Quelaag, Stray Demona, Four Kings, Smougha, dużego Ornsteina, Gravelord Nito i Seatha wybuch to teraz fala, która wychodzi od bossa. Przewrót **w stronę bossa**, gdy fala dochodzi, omija ją; przewrót od bossa albo nie w porę nie pomaga.
- **Ceaseless Discharge:** ramię leżące po uderzeniu już nie rani. **Moonlight Butterfly** i **Centipede Demon** mają krótszy wybuch.

**Przeciwnicy z Elden Ringa**
- **Kaiden** przeniósł się z Kiln of the First Flame do **Undead Burg** (dolna część, plac z psami). Siła dopasowana do okolicy: groźny jak Black Knight. Nie odradza się, zostawia **Murakumo**.
- **Devonia:** na czas walki wyrwę w murze nad ogniskiem zamyka mgła, żeby boss tamtędy nie spadał.
- Skóra, metal i włosy Kaidena, Gwynfrey, Devonii, Ordovisa i Dragonslayer Armour mają właściwy połysk.

**Ruch i broń**
- **Bicze** rozwijają się w ataku z wyskoku, a silny cios uderza o ziemię.
- **Skok w bok przy namierzeniu:** postać patrzy na cel i nie odwraca się do niego plecami.

**Do włączenia i wyłączenia**
- **Dodatkowe ognisko przed Bed of Chaos** (Lost Izalith, mała wieża przed mostem do bossa) — `Setup.bat`, „Wszystkie opcje osobno”. Domyślnie włączone, także w Easy.
- **Mod w folderze z polskimi literami:** gdy ścieżka moda zawierała litery, których nie zna systemowe kodowanie Windows (np. `C:\Users\Łukasz` na angielskim Windowsie), gra uruchamiała się bez moda i bez komunikatu. Teraz mod działa. Po aktualizacji uruchom raz `Setup.bat`.

**Możliwe błędy w 0.6.0**

- **Demon Prince:** siła ciosów jest dobrana z grubsza. Dwa meteory tuż po sobie mogą trafić mimo jednego przewrotu. Seria komet w drugiej fazie sprawdzona tylko w kilku walkach.
- **Kaiden w Undead Burg:** nowe miejsce i nowa siła, sprawdzone tylko krótko. Jeśli pokonałeś go w Kiln, w Undead Burg stoi znowu.
- **Capra Demon:** wygląd nowej areny i zachowanie psów na schodach.
- **Fale:** czy obraz zgadza się z obrażeniami, zwłaszcza tuż przy bossie. Kryształy Seatha po fali stoją jeszcze kilka sekund i ranią, jak w grze.
- **Tempo bossów:** może być za duże dla wolnych postaci.
- **Co-op:** nowości z tej wersji nie były sprawdzane we dwie osoby.

### 0.5.12

Wersja testowa (pre-release).

- **Aktualizacja ze starszej wersji:** po przejściu na 0.5.11 zostawały stare ustawienia lądowania z `bin\er_engine.ini` (np. `LandBlend=300`), więc lądowanie po ataku z wyskoku nie wyglądało tak, jak powinno. Ta aktualizacja sama je poprawia. Wartości zmienione przez Ciebie zostają. Reszta jest taka jak w 0.5.11.

### 0.5.11

Wersja testowa (pre-release).

- **Lądowanie po skoku z biegu i ze sprintu:** nogi biegną dalej tym samym krokiem, a stopy nie przeskakują. Skok ze sprintu na schody już nie zwalnia.
- **Ataki z wyskoku:** cios trafia do końca ruchu, także w chwili lądowania, i nikogo nie trafia dwa razy. Silny atak (R2) jest jednym ciosem, zawsze mocniejszym od lekkiego. Ze zbyt ciężką bronią atak z wyskoku też działa, ale zadaje śladowe obrażenia.
- **Przewrót i atak wciśnięte przy lądowaniu** po ataku z wyskoku nie przepadają: wychodzą, gdy tylko postać może się ruszyć.
- **Przewrót przy namierzeniu** ma osobne animacje w przód, w tył, w lewo i w prawo, jak w Elden Ringu, a postać dalej patrzy na cel. Po staremu: `DirectionalRolls=0` w sekcji `[Roll]` w `bin\er_engine.ini`.
- **Zawieszenie przy namierzeniu** z celem za plecami (postać stała mimo wciśniętego kierunku) jest naprawione u źródła.
- **Blok tarczą w biegu i sprincie:** postać nie pochyla się już nienaturalnie do przodu.
- **Kaiden:** można go sparować i dobić albo trafić w plecy. Bije mocniej (×1,5) i ma więcej życia, ale lżejszą zbroję.
- **Ordovis:** można go sparować i dobić.
- **Firesage:** pojedyncze ciosy mocniejsze o 30%.
- **Easy z oryginalną kamerą:** pierścień, cud i silny atak z wyskoku działają teraz także w tym ustawieniu.
- **Panel testowy** (tylko z `Launch_with_logs.bat`, domyślnie wyłączony): menu ognisk z teleportem, dusze, materiały, wszystkie bronie i zmiana poziomu broni. Autor: [kiki-okami](https://github.com/kiki-okami). Lista klawiszy w sekcji „Zgłaszanie błędów”.

**Znany błąd:** bicze nie rozwijają się w ataku z wyskoku.

### 0.5.10

Wersja testowa (pre-release).

- **Linux:** paczkę można rozpakować dowolnym programem. Wcześniej `unzip` i 7-Zip źle odtwarzały foldery i `Setup.sh` zgłaszał brak plików. `Setup.sh` wypisuje teraz samą linię do wklejenia w Steamie, reszta jest w `--help`.
- **Panel testowy** (tylko z `Launch_with_logs.bat`, domyślnie wyłączony): pokazuje na ekranie, co jest włączone, a `Home` otwiera menu zmiany klawiszy. Domyślne klawisze to teraz same cyfry, bez Ctrl+Alt, a dźwięki są wyłączone. Pomysł i pierwsza wersja: [kiki-okami](https://github.com/kiki-okami).

### 0.5.9

Wersja testowa (pre-release).

- **Seamless Co-op** *(eksperymentalnie)*: gra we dwoje z tym modem przez osobno pobrany Seamless Co-op dla Dark Souls Remastered. Launcher `Launch_SeamlessCoop.bat`, instrukcja w pliku **`Seamless_Coop.md`** obok tego README. Co-op wymaga Steama online: przeczytaj uwagę na początku tej instrukcji.
- **Skok w każdą stronę przy namierzeniu.** Przy namierzonym celu skok z biegu leci tam, gdzie wychylasz gałkę: w przód, w tył, w lewo albo w prawo, a postać dalej patrzy na cel, jak w Elden Ringu (osobne animacje skoku i lądowania). Wcześniej zawsze leciał w stronę celu. Skok ze sprintu leci tam, dokąd biegniesz. Wyłączenie: `LockOnDirections=0` w sekcji `[Jump]` w `bin\er_engine.ini`.
- **Zbroja Pogromcy Smoków (Dragonslayer Armour)** *(w fazie testów)*: boss z Dark Souls III na moście w Undead Parish, z własną cutscenką: Hellkite Drake nadlatuje, pali pustych na moście i ginie od pioruna. Pasek bossa, 8000 dusz i **Drake Sword**, nie wraca po pokonaniu.
  - Scena uruchamia się tylko na zapisie, na którym smok jeszcze nie przeleciał nad mostem (albo w NG+). Na starszym zapisie zostaje zwykły Hellkite, bez nowego bossa.
  - Po scenie Hellkite'a już nie ma, więc Drake Sword z jego ogona dostajesz za pokonanie bossa.
- **Firesage, ognisty mag** *(w fazie testów)*: zastępuje Demon Firesage'a w Demon Ruins. Walczy kosturem i ogniem, a walkę otwiera nowa cutscenka, w której jego fala ognia usuwa pnie i gałęzie z areny. Nazwa na pasku i nagrody jak w oryginale.
- **Ordovis, rycerz Tygla** *(w fazie testów)*: przeciwnik z Elden Ringa w Darkroot Garden, za drzwiami z pieczęcią Artoriasa. Bez paska bossa, nie odradza się. Nagroda: **Pierścień Tygla** (+60 równowagi, energia wraca wolniej).
- **Wstrząs Tygla** *(w fazie testów)*: nowy cud za pokonanie Devonii, złota fala wokół postaci (wiara 32).
- **Devonia:** częściej rozpędza młot w biegu, rzadziej uderza z góry ze złotym ładowaniem. Więcej efektów u niej i u Gwynfreya.
- **Pokonani Gwynfrey, Devonia i Ordovis nie wracają** po odpoczynku przy ognisku.
- **Drabina w Twierdzy Sena:** krótka droga do ogniska z podestu przy schodach, z pominięciem Devonii.
- **Linux:** poprawiony `setup/Setup.sh`. Gra z modem startuje pod Protonem zwykłym przyciskiem Graj (wcześniej launcher szukał gry w złym folderze), a skrypt uwzględnia warianty i pola „przywróć z oryginalnej gry”. Po aktualizacji uruchom `Setup.sh` jeszcze raz. Seamless Co-op: `Setup.sh --coop <folder>` i `--coop` przed `%command%`.
- **Dla testerów:** lista rzeczy do sprawdzenia w pliku **`Dla_testerow.md`** obok tego README.
- **Okienko aktualizacji** nie wypisuje już zmian, tylko odsyła do README i GitHuba.
- **Asylum Demon** *(w fazie testów)*: nowe AI z kombinacjami i ataki z animacjami z Elden Ringa (m.in. skok zakończony uderzeniem o ziemię), mniej kurzu przy uderzeniach młotem.
- **Stray Demon**: nowe AI, które dobiera atak do odległości i kierunku, z kombinacjami dwóch i trzech ciosów i nowymi ciosami Avatara z Nightreign. Ataki z falą zostają jak w grze, ale boss używa ich rzadziej.
- **Numer wersji moda w menu głównym gry**, obok wersji gry.
- **Polskie nazwy na pasku HP:** Gwynfrey, czempion innej epoki i Devonia, rycerz Tygla. W pozostałych językach gry zostają nazwy angielskie.

### 0.5.8

Wersja testowa (pre-release).

- **Dwa warianty moda do wyboru w `Setup.bat`** (zakładka „Rozgrywka”):
  - **Normal** — ruch z Elden Ringa i przerobieni bossowie (Artorias, Gwyn, Capra Demon, Gaping Dragon, od 0.5.8 też Centipede Demon i Stray Demon);
  - **Easy** — tylko ruch z Elden Ringa, bossowie jak w oryginalnej grze.
- **Obrażenia od upadku 75%** obrażeń z gry (było 60%; np. z 21 m ok. 970 HP przy 1300 HP). Upadek zabija od 26 m. Przy dużym obciążeniu same obrażenia mogą zabić wcześniej. Pole „Obrażenia od upadku” (niżej) daje 100% i śmierć od 20 m jak w grze.
- **„Przywróć z oryginalnej gry”** (zakładka „Rozgrywka”) — każde pole przywraca całą funkcję z gry: kamerę (namierzanie: dystans, FOV, wysokość; wypychanie kamery przy dużych wrogach), picie Estusa (w miejscu, całym ciałem), skok i lądowanie (skok tylko ze sprintu, animacje z gry, bez ataków z wyskoku), tempo ataków, obrażenia od upadku (100%, śmierć od 20 m), przewroty przy namierzeniu, namierzanie, staminę przy sprincie i podnoszenie przedmiotów. Szczegóły pokazują się po najechaniu na pole. Drobne ustawienia zostają w `bin\er_engine.ini` (przycisk otwiera plik).
- **Przenikanie przez ściany na początku skoku** jest teraz przełącznikiem i domyślnie jest **wyłączone**. Skok zaczęty tuż przy ścianie przechodził przez nią (także przez zamknięte drzwi i mgłę bossa). Kto chce tego używać do skrótów, włącza je w `Setup.bat`.
- **Zakładka „Inne mody”** — dodajesz folder moda graficznego (albo innego moda do Mod Engine 2) lub jego DLL i gra ładuje go razem z tym modem. Narzędzie pokazuje, czy oba mody zmieniają te same pliki. Wtedy gra bierze je z tego moda. Mody graficzne (tekstury, modele) zwykle nie mają wspólnych plików z tym modem.
- Pliki moda leżą teraz w folderach `files\movement` (ruch), `files\bosses` (bossowie), `files\params` i `files\player` (warianty dla pól „przywróć z oryginalnej gry”).
- **Panel testowy** dla trybu z logiem (`Launch_with_logs.bat`): skróty Ctrl+Alt+cyfra, domyślnie wyłączony. Opis w sekcji „Zgłaszanie błędów”.
- **Trzech przeciwników z Elden Ringa** *(w fazie testów)*: Kaiden (Piec Pierwszego Płomienia), Gwynfrey, Champion of Another Age (Anor Londo, przejście do windy) i Devonia, Knight of the Crucible (dach Twierdzy Sena). Należą do wariantu Normal razem z resztą przerobionych bossów. Opis w sekcji „Bossowie w fazie testów”.
- **Zawieszenia w walce z bossem naprawione.** Po przewrocie przy namierzeniu postać potrafiła stać w miejscu mimo wychylonej gałki, najczęściej w walce z bossem. Przyczyna: przewrót zostawiał postać tyłem lub bokiem do celu, gra zaczynała obrót w miejscu, a jego koniec kasował ruch. Teraz po przewrocie postać sama obraca się przodem do celu. Tempo obrotu: `LockOnRollFaceTarget` w sekcji `[Roll]` (stopnie na sekundę, `0` = wyłączone).
- **Skok bliżej Elden Ringa:** przed wybiciem postać przykuca, a wysokość i przebieg lotu (ok. 1,15 m, krótkie zawiśnięcie na szczycie, potem opadanie) idą za animacją skoku z Elden Ringa. Lądowanie i uderzenie głową w niski sufit są rozpoznawane po faktycznym ruchu postaci.
- **Dwa przewroty pod rząd:** przewrót wciśnięty w trakcie pierwszego wykonuje się na jego końcu (wcześniej czasem przepadał).
- **Gwyn:** przejście do drugiej fazy działa też wtedy, gdy wywołuje je skrypt mapy (wcześniej Gwyn potrafił zostać na 1 HP).
- Aktualizacja z 0.5.7: ustawienie `DamagePercent` znika, obrażenia od upadku zmieniają się na 75%. Pozostałe Twoje ustawienia zostają, wariant to Normal.

### 0.5.7

- **Kamera przy dużych wrogach bez przeskoków.** Gra wypychała kamerę przez strefę wokół dużych wrogów (np. Taurus Demon), w jednej klatce o 3–4 m od gracza, prosto w model wroga. Teraz tego nie robi. Kamera może jeszcze na chwilę wejść w wroga, który stoi tuż przy niej, ale krócej i bez skoku. Ustawienie: `PushOut` w sekcji `[Camera]` (`1` = jak w grze).
- **Mniejsze obrażenia od upadku.** Gracz traci 60% obrażeń z gry (np. z 11 m ok. 210 HP zamiast 360 przy 1500 HP). Upadek zabija dopiero od 26 m, a nie od 20 m, więc między obrażeniami a śmiercią nie ma nagłego skoku. Wrogowie bez zmian. Ustawienie: `DamagePercent` w sekcji `[Fall]` (`100` = jak w grze).

### 0.5.6

- **Namierzanie bez przeskoków.** Cel zmienia się tylko po ruchu prawej gałki albo myszy. Gra nie przeskakuje już sama na innego wroga (wcześniej najczęściej w sprincie przy kilku przeciwnikach, razem z kamerą). Gdy cel wyjdzie poza zasięg albo zginie, namierzenie się zwalnia, jak w Elden Ringu bez auto-namierzania. Zasięg namierzenia wynosi 20 m (w grze 15 m, a przy sprincie od celu puszczało już przy 11–12 m). Ustawienia: `LockOnTargetGuard` i `LockOnRange` w sekcji `[Roll]`.
- **Sprint przy namierzeniu** *(work in progress)*:
  - postać nie zwalnia przy obrocie;
  - przy gałce w bok lub po skosie biegnie bokiem do startu sprintu, jak w Elden Ringu;
  - namierzenie włączone w trakcie sprintu nie przerywa go;
  - przy włączaniu i wyłączaniu namierzenia w ruchu nie ma animacji zawrotu, postać obraca się płynnie.
- **Przycisk uniku osobno dla klawiatury i myszy oraz dla pada.** Po przejściu z jednego na drugie unik i sprint przy namierzeniu działają od pierwszego wciśnięcia.
- **Skok:**
  - skok w sprincie działa też na klawiaturze: po lądowaniu sprint leci dalej;
  - lądowanie w bieg lub sprint bez ściągania postaci w dół, bez przeskoku rąk i bez szarpnięć prędkości;
  - nie ma już pyłu i dźwięku lądowania z DS1 przy lądowaniu w biegu;
  - lekkie lądowanie (postać staje) dopiero od 3,5 m spadania (wcześniej od 2 m).

### 0.5.5

Wersja testowa (pre-release).

- **Sprint w każdą stronę przy namierzeniu** *(work in progress)*. Przy namierzonym celu przytrzymanie klawisza sprintu z gałką w bok, do tyłu albo po skosie daje sprint w tę stronę, jak w Elden Ringu: postać obraca się po najkrótszym kącie w stronę gałki i przechodzi w sprint, w trakcie skręca za gałką, a po puszczeniu klawisza wraca przodem do celu. Kamera zostaje na celu. Start sprintu jest jeszcze trochę sztywny (krótkie zwolnienie przy obrocie) — poprawka w drodze. Wyłączenie: `LockOnSprintFree=0` w sekcji `[Roll]` w `bin\er_engine.ini` (sprint przy namierzeniu znów tylko w przód).
- **Gwyn z dwiema fazami** *(w fazie testów)*: sekcja „Bossowie w fazie testów”.
- **Log do zgłaszania błędów (F8):** sekcja „Zgłaszanie błędów”.
- **Linux (eksperymentalnie):** skrypt `setup/Setup.sh`, sekcja „Linux”.

### 0.5.4

Wersja testowa (pre-release): poprawki sprawdzone w grze, ale mogą pojawić się błędy.

- **Sterowanie przy dłuższym skoku w dół.** W locie postać obraca się w stronę gałki przez cały czas, wolno jak w Elden Ringu (60°/s), więc przy dalekim skoku w dół sterowanie już nie znika po chwili. Tempo obrotu: `AirTurnSpeed` w sekcji `[Jump]` w `bin\er_engine.ini` (`0` = wyłączone).
- **Dwóch nowych bossów w fazie testów** (sekcja „Bossowie w fazie testów”): Capra Demon z atakami Omen Killera z Elden Ringa i Gaping Dragon z nowym AI na wzór Nightreign. Przeszli test bez krytycznych błędów, ale mogą jeszcze wymagać dopracowania. Zgłoszenia mile widziane.

### 0.5.3

Wersja testowa (pre-release): poprawki sprawdzone w grze, ale mogą pojawić się błędy. Z przerobionych bossów paczka zawiera nadal tylko Artoriasa.

- **Lądowanie po skoku jak w Elden Ringu.** Po skoku z biegu postać ląduje w bieg, a ze sprintu z trzymanym B w sprint, bez hamowania i bez rozpędzania od nowa. Po dłuższym spadaniu zostaje krótkie lądowanie (jak w ER). Wyłączenie: `LandToRun=0` w `bin\er_engine.ini`.
- **Bez poślizgu** po lądowaniu, także po skoku z niższego miejsca na wyższe (schody, krawędź).
- **Bez przeskoku rąk i broni w locie:** animacja skoku z ER gra do końca i przechodzi płynnie w pozę lotu z ER.
- **Znane problemy:** przy lądowaniu po ataku z wyskoku poza przeskakuje (biodra i nogi w dół, przy katanie też ręce), poza R2 młota; poprawka w przygotowaniu.

### 0.5.2

Wersja testowa (pre-release): poprawki sprawdzone w grze, ale mogą pojawić się błędy. Z przerobionych bossów paczka zawiera nadal tylko Artoriasa.

- **Podnoszenie przedmiotów w marszu: naprawiony błąd z 0.5.1.** Po podniesieniu w ruchu kolejne przedmioty potrafiły zostawać na ziemi, a postać czasem stawała w miejscu.
- **R2 ze sprintu** (młoty i wielkie młoty, jedną ręką i oburącz): atak z biegu jak w Elden Ringu, zamiast zatrzymania i zwykłego R2.
- **Bronie z unikalnymi atakami** (np. Great Club, Smough's Hammer, Grant, Large Club, Claymore, Moonlight Greatsword):
  - mają ataki z wyskoku swojej grupy broni z ER (młoty także R2 ze sprintu); wcześniej R2 z wyskoku nie działało;
  - ich unikalne ataki zachowują się w tym samym tempie co reszta broni (dopasowanym do ER); wcześniej miały tempo z DSR.
- **Ataki z wyskoku i R2 ze sprintu nie odbijają się od terenu**, także przy skoku pod górę. Broń może przy tym wejść w ziemię, jak w Elden Ringu.
- Przedmiot, którego masz już maksymalną liczbę (np. 99 mchów), zostaje na ziemi bez komunikatu. Tak działa sama gra.
- **Znane problemy:** przy lądowaniu po R1 postać jest jeszcze ściągana w dół; po skoku ze sprintu model lekko się ślizga, a po skoku z biegu postać lekko wyhamowuje.

### 0.5.1

Wersja testowa (pre-release): poprawki sprawdzone w grze, ale mogą pojawić się błędy. Z przerobionych bossów paczka zawiera nadal tylko Artoriasa.

- **Estus chowa broń** na czas picia, jak w Elden Ringu, w miejscu i w marszu. Ręka z flaszką trafia do ust, bez mignięcia broni między łykami.
- **Podnoszenie przedmiotów w marszu** (jak w ER): postać nie zatrzymuje się, przedmiot trafia do ekwipunku. Wyłączenie: `PickupWhileMoving=0` w `bin\er_engine.ini`.
- **Ataki z wyskoku:**
  - katana z własnymi atakami z wyskoku z ER (wcześniej zastępcze) i z poprawnym układem rąk; R2 katany w powietrzu działa;
  - pięści i R2 młota z atakami z ER;
  - lądowanie bez ślizgu i bez skoku pozy, koniec lądowania bez przeskakiwania nóg (sekcja `[Jump]` w `bin\er_engine.ini`).
- **Znane problemy:** przy lądowaniu R1 postać jest jeszcze wyraźnie ściągana w dół (przy R2 słabiej); młot przy R2 potrafi się odbić od ziemi, zwłaszcza po skoku na wyższe podłoże.

### 0.5.0

- **Artorias — dopracowane efekty drugiej fazy** (sprawdzone w grze):
  - Na mieczu przez całą drugą fazę widać gęstą mroczną aurę. W 0.4.0 efekt na mieczu w ogóle się nie wyświetlał. Z ciała aura zniknęła, żeby się z nią nie zlewała.
  - Trzy skoki (salta zakończone skokiem z góry i dwa wielkie skoki) zapowiadają iskry z końca miecza w locie.
  - Przy uderzeniu miecz wbija się w ziemię, a chwilę później wybucha mały mroczny wybuch z dźwiękiem, na 2 m wokół ostrza. W 0.4.0 ten wybuch nie zadawał obrażeń.
  - Dobrze wyczuty przewrót omija i cios, i wybuch. Przy zbyt wczesnym przewrocie trafi cię wybuch.
  - Skok po saltach ma dźwięk uderzenia miecza o ziemię, a pierwszy z dwóch wielkich skoków jest krótszy (12 m zamiast 15 m).
  - Przejście do drugiej fazy rusza zaraz po zakończeniu bieżącego ciosu (wcześniej czasem z opóźnieniem do 3 s).

### 0.4.0

- **Rycerz Artorias — przerobiona walka z drugą fazą** (sekcja „Artorias”). Wczesna wersja: efekty drugiej fazy (dym na mieczu, iskry przed uderzeniem, wybuch przy lądowaniu skoków) są jeszcze do sprawdzenia i dopracowania.
- **Darmowy sprint:** wróg, który już walczy z graczem (goni go albo atakuje) w promieniu 40 m, też wyłącza darmowy sprint — nawet bez namierzenia i bez trafienia.
- **Zawieszenie przy namierzeniu:** z celem za plecami postać z trzymanym kierunkiem zaczynała obrót w miejscu w kółko i nie szła. To błąd oryginalnej gry, który przewroty w dowolną stronę wywoływały częściej; naprawiony u źródła (`LockTurnLoop`, sekcja „Ustawienia”).

### 0.3.0

- **Aktualizacje z poziomu launchera** (sekcja „Aktualizacje”).
- **Sprint poza walką nie zużywa wytrzymałości** (jak w ER). Przewroty, skoki i ataki kosztują zawsze.
- **Trafienie przerywa picie i użycie przedmiotu** — flaszka nie zostaje już w ręce przy powaleniu.
- **Dusze i człowieczeństwo w ruchu** — przy ich użyciu postać zwalnia do chodu jak przy estusie (wcześniej mogła biec i miała zablokowany kierunek).
- **Estus:** limit prędkości nie wyłącza się już przy długim ciągu łyków.
- **Przewroty przy namierzeniu:** przewrót skolejkowany w trakcie innej animacji (np. reakcji na trafienie) zachowuje wybrany kierunek, zamiast iść w przód; przewrót przy puszczeniu klawisza działa też przy gałce po skosie (przód–bok).
- **Halabardy:** atak z rozbiegu nie jest już nienaturalnie szybki.
