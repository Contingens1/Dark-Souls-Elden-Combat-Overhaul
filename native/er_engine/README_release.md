# ER-Inspired DSR Remake v{VERSION} — Dark Souls Remastered

Ruch, uniki, skok i picie estusa w stylu Elden Ringa w Dark Souls Remastered. Od 0.4.0 także pierwszy przerobiony boss: Rycerz Artorias z drugą fazą i atakami z Nightreign. Od 0.5.4 w fazie testów także Capra Demon i Gaping Dragon, od 0.5.5 Gwyn z drugą fazą (Soul of Cinder z Dark Souls III).

## Wymagania

> **Do działania moda WYMAGANY jest Mod Engine 2 w wersji wspierającej Dark Souls Remastered.**
> Bez niego mod się nie uruchomi. Mod Engine 2 nie jest dołączony do paczki.

- **Mod Engine 2 z obsługą Dark Souls Remastered** — wydanie, które w swoim folderze ma plik `launchmod_darksoulsremastered.bat` (launcher przyjmuje `-t dsr`). Działający build dla DSR: <https://www.nexusmods.com/darksoulsremastered/mods/790>. Oficjalne wydanie z GitHuba (`ModEngine-2.1.0.0`) nie ma wsparcia dla DSR. Starsze wydania, tylko dla Dark Souls 3 / Elden Ring, też nie zadziałają. Rozpakuj go w dowolne miejsce (nie musi być w katalogu gry).
- **Dark Souls Remastered** (Steam), wersja exe z SHA-256 `A45AAA36…` (aktualna w chwili wydania moda). Narzędzie konfiguracji sprawdza to samo i ostrzega, jeśli masz inną.
- Windows 10 / 11. Linux (Steam + Proton): eksperymentalnie, sekcja „Linux”.

## Uruchomienie (bez instalacji)

Mod niczego nie instaluje: nie zmienia plików gry ani Mod Engine 2. Wystarczy rozpakować folder i raz wskazać, gdzie leży Mod Engine 2.

1. Rozpakuj **całe** archiwum do zwykłego folderu, np. `Dokumenty\ER-Inspired_DSR_Remake_v{VERSION}`. **Nie rozpakowuj do katalogu gry.**
2. Uruchom **`Setup.bat`** (dwuklik). Otworzy się okno moda po polsku albo po angielsku (przełącznik w prawym górnym rogu).
3. Okno samo poszuka Mod Engine 2 na dyskach. Zielona kropka na dole = gotowe. Jeśli go nie znajdzie albo znajdzie nie ten, kliknij **Wskaż folder** i wybierz ten, w którym leży `modengine2_launcher.exe`.
4. Wybierz, jak chcesz grać (sekcja „Presety i opcje” niżej), i kliknij **GRAJ**.
5. Następnym razem wystarczy skrót na pulpicie. Otwiera okno moda; w **Ustawieniach** możesz go przełączyć tak, żeby od razu uruchamiał grę. To samo robi plik **`Launch_ER-Inspired_DSR_Remake.bat`**.

**Co robi `Setup.bat`:** zapisuje ścieżkę do Mod Engine 2 i Twoje wybory (w `bin\er_engine.ini`) i tworzy w folderze moda pliki `ER-Inspired_DSR_Remake.toml`, `ER-Inspired_DSR_Remake_logs.toml` i `Launch_ER-Inspired_DSR_Remake.bat`, przy niektórych wyborach folder `custom` z jednym plikiem parametrów, oraz opcjonalny skrót na pulpicie. Nic więcej: niczego nie kopiuje do gry ani do Mod Engine 2 i niczego nie rejestruje w systemie. Wybory możesz zmienić w każdej chwili, działają od następnego uruchomienia gry.

Jeśli przeniesiesz folder Mod Engine 2 w inne miejsce, uruchom `Setup.bat` jeszcze raz. Folder moda możesz przenosić dowolnie; skrót na pulpicie trzeba wtedy utworzyć ponownie (znów `Setup.bat`).

**Usunięcie moda:** usuń folder moda i skrót. Pliki gry nie są modyfikowane — gra uruchomiona ze Steama działa zawsze bez moda.

### Presety i opcje

| Preset | Ruch z Elden Ringa | Bossowie z Dark Souls | Nowi przeciwnicy | Stamina i upadki |
|---|---|---|---|---|
| **Normal** | tak | przerobieni | tak | złagodzone |
| **Easy** | tak | jak w grze | nie | złagodzone |
| **Oryginalni bossowie** | tak | jak w grze | tak | złagodzone |
| **Tylko ruch** | tak | jak w grze | nie | jak w grze |

- **Wszystkie opcje osobno** (rozwijana lista pod presetami): każdą funkcję ruchu, każdego przerobionego bossa i każdego nowego przeciwnika włączysz lub wyłączysz osobno. Okno pokazuje wtedy „Własny wybór”, a **Wróć do ...** przywraca preset.
- Animacje chodu, biegu i przewrotu są w jednym wspólnym pliku postaci, więc działają zawsze.
- Wyłączony boss nie cofa zapisu gry: pokonany zostaje pokonany, a zdobyte przedmioty zostają.
- **Mody graficzne**: polecane mody innych autorów; okno prowadzi do ich stron i samo dodaje pobrany plik.
- **Inne mody**: folder moda graficznego albo jego DLL. Okno sprawdza, czy oba mody zmieniają te same pliki przy obecnym wyborze.
- **Ustawienia**: Mod Engine 2, skrót, sprawdzanie aktualizacji, Seamless Co-op, gra z logiem.

## Aktualizacje *(od 0.3.0)*

Launcher przed każdym uruchomieniem gry sprawdza na GitHubie, czy jest nowsza wersja moda (trwa to najwyżej kilka sekund; bez internetu gra startuje normalnie). Jeśli jest, pyta, czy ją pobrać i zainstalować:
- **Tak** — pobiera paczkę, wymienia pliki w folderze moda i uruchamia grę już na nowej wersji. Twoje ustawienia z `bin\er_engine.ini` zostają, launcher i ścieżka do Mod Engine 2 też. Poprzednia wersja trafia do `_backup\v<wersja>` (cofnięcie = skopiować jej zawartość z powrotem do folderu moda).
- **Nie** — gra startuje na obecnej wersji, pytanie wróci przy następnym uruchomieniu.

Aktualizacja zmienia wyłącznie pliki w folderze moda — nie dotyka gry ani Mod Engine 2. Wyłączenie sprawdzania: `CheckForUpdates=0` w `bin\er_engine.ini`. Ręczne sprawdzenie: `powershell -ExecutionPolicy Bypass -File setup\Update.ps1 -Manual`.

**Przejście z 0.1.0 / 0.2.0:** te wersje nie mają aktualizacji. Rozpakuj nową wersję do nowego folderu i uruchom `Setup.bat` jeszcze raz (nowy launcher zawiera sprawdzanie aktualizacji). Ustawienia z `bin\er_engine.ini` przenieś ręcznie, jeśli je zmieniałeś.

**Konfiguracja bez okna** (dla zaawansowanych): `Setup.bat -Silent -ModEngine2Path "D:\ścieżka\do\ModEngine2" [-Preset Easy] [-Shortcut]`. Ręcznie, bez `Setup.bat`: `modengine2_launcher.exe -t dsr -c "<folder moda>\ER-Inspired_DSR_Remake.toml"`.

## WAŻNE

- **Graj wyłącznie offline.** Mod zmienia działanie gry w pamięci — gra online grozi banem. Mod nie ma własnej blokady sieci; przed uruchomieniem przełącz Steama w tryb offline albo ustaw w grze start w trybie offline.
- Na innej wersji `DarkSoulsRemastered.exe` hooki się nie założą i mechaniki z DLL nie będą działać (log: `bin\er_engine.log`).

## Nowe w 0.7.2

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

### Możliwe błędy w 0.7.2
- **Mody graficzne:** nie były jeszcze sprawdzone w grze razem z tym modem. Jeśli gra przestanie się uruchamiać, wyłącz ostatnio dodany.
- **Taurus Demon:** zasięg fali jest dobrany na próbę.

## Nowe w 0.7.1

Wersja testowa (pre-release).

- **Axe of Gwynfrey** (dawniej Axe of Godfrey, po polsku „Topór Gwynfreya”) wygląda teraz tak jak topór, którym walczy Gwynfrey: z oboma ostrzami, pomniejszony do rozmiaru broni gracza. Nowa nazwa, opis i ikona. Siła bez zmian. Topór z wersji 0.7.0 zmieni się w zapisie sam.
- **Taurus Demon** rani tylko tym, co widać. Stopy nie biją już przy obrocie w miejscu i przy krokach w bok. Zniknął niewidoczny drugi cios, który trafiał po uderzeniu, gdy topór już leżał. Dotyczy też Taurus Demonów w Demon Ruins.
- **Pinwheel** jest trudniejszy: krótsze przerwy, szybsze ataki, więcej ataków z bliska i więcej życia (ok. 2200 zamiast 1326). Kopie też czekają krócej.
- Taurus Demon i Pinwheel mają w oknie moda osobne opcje. Szybsze ruchy Pinwheela należą do opcji „Szybsze tempo bossów”.

### Możliwe błędy w 0.7.1
- **Pinwheel:** wartości są dobrane na próbę. Może się okazać za trudny na początek Catacombs albo nadal za łatwy.
- **Taurus Demon:** hitboxy sprawdzone w danych i w krótkiej próbie, nie w całej walce.

## Nowe w 0.7.0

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

### Możliwe błędy w 0.7.0
- **Axe of Gwynfrey:** siła dobrana z porównania z toporami z gry, sprawdzona na nieruchomych wrogach, nie w zwykłej walce. Silny atak z wyskoku z ok. 5 m potrafi nie dosięgnąć. Topór zostaje w zapisie: w grze bez moda albo ze starszą wersją jego miejsce jest puste, a postać bije pięściami; po powrocie do tej wersji topór wraca.
- **Własny wybór:** sprawdzone jest, że gra dostaje właściwe pliki, ale nie każda walka przy każdej mieszance. Jeśli coś jest nie tak, napisz, które opcje były włączone (są w `bin\er_engine.ini`, sekcje `[Launcher]` i `[Content]`).
- **Linux:** sprawdzone tylko na próbnej instalacji Steam, bez uruchomienia gry.

## Nowe w 0.6.0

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

### Możliwe błędy w 0.6.0
- **Demon Prince:** siła ciosów jest dobrana z grubsza. Dwa meteory tuż po sobie mogą trafić mimo jednego przewrotu. Seria komet w drugiej fazie sprawdzona tylko w kilku walkach.
- **Kaiden w Undead Burg:** nowe miejsce i nowa siła, sprawdzone tylko krótko. Jeśli pokonałeś go w Kiln, w Undead Burg stoi znowu.
- **Capra Demon:** wygląd nowej areny i zachowanie psów na schodach.
- **Fale:** czy obraz zgadza się z obrażeniami, zwłaszcza tuż przy bossie. Kryształy Seatha po fali stoją jeszcze kilka sekund i ranią, jak w grze.
- **Tempo bossów:** może być za duże dla wolnych postaci.
- **Co-op:** nowości z tej wersji nie były sprawdzane we dwie osoby.

## Nowe w 0.5.12

Wersja testowa (pre-release).

- **Aktualizacja ze starszej wersji:** po przejściu na 0.5.11 zostawały stare ustawienia lądowania z `bin\er_engine.ini` (np. `LandBlend=300`), więc lądowanie po ataku z wyskoku nie wyglądało tak, jak powinno. Ta aktualizacja sama je poprawia. Wartości zmienione przez Ciebie zostają. Reszta jest taka jak w 0.5.11.

## Nowe w 0.5.11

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

## Nowe w 0.5.10

Wersja testowa (pre-release).

- **Linux:** paczkę można rozpakować dowolnym programem. Wcześniej `unzip` i 7-Zip źle odtwarzały foldery i `Setup.sh` zgłaszał brak plików. `Setup.sh` wypisuje teraz samą linię do wklejenia w Steamie, reszta jest w `--help`.
- **Panel testowy** (tylko z `Launch_with_logs.bat`, domyślnie wyłączony): pokazuje na ekranie, co jest włączone, a `Home` otwiera menu zmiany klawiszy. Domyślne klawisze to teraz same cyfry, bez Ctrl+Alt, a dźwięki są wyłączone. Pomysł i pierwsza wersja: [kiki-okami](https://github.com/kiki-okami).

## Nowe w 0.5.9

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

## Nowe w 0.5.8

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

## Nowe w 0.5.7

- **Kamera przy dużych wrogach bez przeskoków.** Gra wypychała kamerę przez strefę wokół dużych wrogów (np. Taurus Demon), w jednej klatce o 3–4 m od gracza, prosto w model wroga. Teraz tego nie robi. Kamera może jeszcze na chwilę wejść w wroga, który stoi tuż przy niej, ale krócej i bez skoku. Ustawienie: `PushOut` w sekcji `[Camera]` (`1` = jak w grze).
- **Mniejsze obrażenia od upadku.** Gracz traci 60% obrażeń z gry (np. z 11 m ok. 210 HP zamiast 360 przy 1500 HP). Upadek zabija dopiero od 26 m, a nie od 20 m, więc między obrażeniami a śmiercią nie ma nagłego skoku. Wrogowie bez zmian. Ustawienie: `DamagePercent` w sekcji `[Fall]` (`100` = jak w grze).

## Nowe w 0.5.6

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

## Nowe w 0.5.5

Wersja testowa (pre-release).

- **Sprint w każdą stronę przy namierzeniu** *(work in progress)*. Przy namierzonym celu przytrzymanie klawisza sprintu z gałką w bok, do tyłu albo po skosie daje sprint w tę stronę, jak w Elden Ringu: postać obraca się po najkrótszym kącie w stronę gałki i przechodzi w sprint, w trakcie skręca za gałką, a po puszczeniu klawisza wraca przodem do celu. Kamera zostaje na celu. Start sprintu jest jeszcze trochę sztywny (krótkie zwolnienie przy obrocie) — poprawka w drodze. Wyłączenie: `LockOnSprintFree=0` w sekcji `[Roll]` w `bin\er_engine.ini` (sprint przy namierzeniu znów tylko w przód).
- **Gwyn z dwiema fazami** *(w fazie testów)*: sekcja „Bossowie w fazie testów”.
- **Log do zgłaszania błędów (F8):** sekcja „Zgłaszanie błędów”.
- **Linux (eksperymentalnie):** skrypt `setup/Setup.sh`, sekcja „Linux”.

## Zgłaszanie błędów *(od 0.5.5)*

Gdy coś działa źle (np. postać się zawiesza), uruchom grę plikiem **`Launch_with_logs.bat`** zamiast zwykłego launchera. To ta sama wersja moda, tylko z zapisem logu:
1. Graj normalnie. Gdy coś pójdzie nie tak, od razu naciśnij **F8** (zapisuje ostatnie zdarzenia).
2. Po wyjściu z gry wyślij plik **`bin\er_engine.log`** z folderu moda (np. w zgłoszeniu na GitHubie) i napisz, co się stało i mniej więcej kiedy. Poprzednie uruchomienie zostaje w `bin\er_engine.prev.log`.

Log zawiera tylko zdarzenia z gry (animacje, przyciski, pozycje postaci), bez danych osobistych. `Launch_with_logs.bat` korzysta z Mod Engine 2 wskazanego w `Setup.bat`, więc najpierw raz uruchom `Setup.bat`.

### Panel testowy *(od 0.5.8, tylko z `Launch_with_logs.bat`)*

Skróty do szybkiego sprawdzania rzeczy w grze. Domyślnie wyłączony: włącz go w `bin\er_engine.ini`, sekcja `[Debug]`, `Panel=1`. **Uwaga:** nieśmiertelność, zabijanie jednym ciosem, reset areny, dusze, materiały, bronie, poziom broni i teleport do ognisk zmieniają Twój zapis gry (np. pokonany boss wraca). Najlepiej używaj panelu na osobnej postaci.

Działa przy aktywnym oknie gry. Wynik pokazuje się w prawym górnym rogu ekranu. **`Home`** otwiera menu, w którym zmienisz każdy klawisz (zapis w `bin\er_panel.ini`; jeśli masz plik ze starszej wersji, niezmienione skróty Ctrl+Alt przejdą na nowe). Dźwięki są domyślnie wyłączone (`Sounds=1` w tym samym pliku je włącza).

| Skrót | Co robi |
|---|---|
| 1 | latanie przez ściany (noclip); `PageUp` w górę, `PageDown` w dół, `End` szybciej, `Delete` wolniej |
| 3 / 4 | postać nie umiera / każdy cios zabija |
| 5 / 6 | wrogowie stoją w miejscu / wrogowie nie atakują |
| 7 / 8 | zapisz pozycję / wróć na zapisaną pozycję (na tej samej mapie) |
| 9 | reset areny: pokonany boss wraca, przeniesienie do ostatniego ogniska |
| 0 | zapisz stan panelu w logu |
| M | menu ognisk: strzałki w górę / w dół wybierają, w lewo / w prawo przeskakują o 10, `Enter` przenosi, `M` lub `Esc` zamyka |
| F3 | +1 000 000 dusz |
| F4 | +15 każdego materiału do ulepszeń |
| F2 | wszystkie bronie, tarcze i katalizatory (po jednej sztuce) |
| Num9 / Num5 | broń w prawej ręce +1 / −1 (w granicach jej ścieżki ulepszeń; Pyromancy Flame się nie zmienia) |
| Home | menu klawiszy |

**Menu ognisk:** wybrane ognisko staje się ostatnim, więc wrócisz do niego także po śmierci i po resecie areny. Możesz też wybrać ognisko, które normalnie pojawia się dopiero po pokonaniu bossa (np. u Nito). Jeśli ten boss jeszcze żyje, pojawi się, gdy wejdziesz w miejsce, które uruchamia walkę.

## Linux *(eksperymentalnie, od 0.5.5)*

Sprawdzone: CachyOS, Proton Experimental i 11.0. Steam Deck i Steam z Flatpaka: niesprawdzone, zgłoszenia mile widziane.
1. Rozpakuj mod poza folderem gry, np. do `~/Games/`.
2. Pobierz Mod Engine 2 z obsługą Dark Souls Remastered (jak w „Wymagania”) i rozpakuj gdziekolwiek.
3. W Steamie włącz dla gry Proton (Właściwości → Zgodność) i uruchom ją raz, żeby powstał prefiks.
4. W terminalu, w folderze moda: `bash setup/Setup.sh` (opcjonalnie `--me2 /ścieżka/do/ModEngine2`). Skrypt niczego nie instaluje i nie zmienia gry ani Steama, tylko zapisuje pliki w folderze moda.
   Presety i opcje: `--preset Easy`, `--off gwyn,estus`, `--on kaiden`; `--options` wypisuje wszystkie. Wybór zostaje zapisany.
5. Wklej wypisaną linię w Opcje uruchamiania gry w Steamie: `"/ścieżka/do/moda/Launch_ER-Inspired_DSR_Remake.sh" %command%`. Wersja z logiem (zgłaszanie błędów): `--logs` przed `%command%`.
6. Graj offline, uruchamiając grę zwykłym przyciskiem Graj w Steamie. Usunięcie: wyczyść Opcje uruchamiania.

**Aktualizacja** na Linuksie jest ręczna: rozpakuj nową paczkę i uruchom w niej `Setup.sh` jeszcze raz. Jeśli używasz linii z wersji 0.5.5–0.5.8, zrób to koniecznie: tamten skrypt zamyka grę po ok. 1 s.

**Seamless Co-op:** `bash setup/Setup.sh --coop /ścieżka/do/SeamlessCoop`, potem `--coop` przed `%command%`. Start, menu i świat solo działają, sesja we dwoje na Linuksie jest niesprawdzona.

## Nowe w 0.5.4

Wersja testowa (pre-release): poprawki sprawdzone w grze, ale mogą pojawić się błędy.

- **Sterowanie przy dłuższym skoku w dół.** W locie postać obraca się w stronę gałki przez cały czas, wolno jak w Elden Ringu (60°/s), więc przy dalekim skoku w dół sterowanie już nie znika po chwili. Tempo obrotu: `AirTurnSpeed` w sekcji `[Jump]` w `bin\er_engine.ini` (`0` = wyłączone).
- **Dwóch nowych bossów w fazie testów** (sekcja „Bossowie w fazie testów”): Capra Demon z atakami Omen Killera z Elden Ringa i Gaping Dragon z nowym AI na wzór Nightreign. Przeszli test bez krytycznych błędów, ale mogą jeszcze wymagać dopracowania. Zgłoszenia mile widziane.

## Bossowie w fazie testów *(od 0.5.4)*

- **Capra Demon** (Miasto Nieumarłych, niższa część) — ruchy i kombinacje ciosów Omen Killera z Elden Ringa, większa arena *(od 0.6.0)*.
- **Gaping Dragon** (Głębiny) — nowe AI na wzór Nightreign: atak dobierany do odległości i strony gracza, przerwy między atakami, obrót w trakcie ataku, plucie kwasem poniżej 70% HP. Fala po skoku trafia w chwili uderzenia, szarża rani raz.
- **Gwyn, Pan Popiołu** *(od 0.5.5)* (Piec Pierwszego Płomienia) — dwie fazy. Faza 1 to Gwyn z Dark Souls. Przy 0 HP Gwyn nie ginie: cofa się, opada na kolano, wbija miecz w ziemię (wybuch ognia i fala wokół niego, ok. 4 m — przewrót albo odejście ją omija) i odzyskuje pełny pasek HP. W fazie 2 walczy ruchami Soul of Cinder z Dark Souls III; płomień na całym ostrzu i czerwona poświata na piersi oznaczają fazę 2. Każdy pasek ma mniej HP niż oryginalny, razem walka jest trochę dłuższa.
- **Centipede Demon** *(od 0.5.8)* (Ruiny Demonów) — ataki z Nightreign. Znany błąd: w trakcie ataków mackami nie da się go trafić.
- **Asylum Demon** *(od 0.5.9)* (Azyl Nieumarłych, pierwsza walka) — nowe AI z kombinacjami, cztery ataki z animacjami z Elden Ringa, mniej kurzu przy uderzeniach młotem.
- **Stray Demon** *(od 0.5.8, nowe AI od 0.5.9)* (Azyl Nieumarłych, powrót) — ciosy Avatara z Nightreign. AI dobiera atak do odległości i kierunku, ma kombinacje dwóch i trzech ciosów; ataki z falą rzadziej niż w grze.
- **Przeciwnicy z Elden Ringa** *(od 0.5.8)* — modele, animacje i AI z Elden Ringa:
  - **Kaiden** (Undead Burg, dolna część; do 0.5.12 w Kiln of the First Flame) — zwykły przeciwnik bez paska bossa, nie odradza się; 2000 dusz i Murakumo;
  - **Gwynfrey, Champion of Another Age** (Anor Londo) — pojawia się w przejściu do windy, przejście zamyka ściana światła do końca walki; 30 000 dusz;
  - **Devonia, Knight of the Crucible** (dach Twierdzy Sena) — walka zaczyna się na schodach przed dachem; 15 000 dusz i cud Wstrząs Tygla;
  - **Ordovis, rycerz Tygla** *(od 0.5.9)* (Darkroot Garden, za drzwiami z pieczęcią Artoriasa) — zwykły przeciwnik bez paska bossa, nie odradza się; 2000 dusz i Pierścień Tygla.
- **Przeciwnik z Dark Souls III** *(od 0.5.9)*: **Zbroja Pogromcy Smoków** (most Hellkite'a w Undead Parish) — walka po cutscence; 8000 dusz i Drake Sword.
- **Firesage, ognisty mag** *(od 0.5.9)* (Demon Ruins, zamiast Demon Firesage'a) — model i animacje z Elden Ringa, walka po cutscence; nagrody jak w oryginale.
- **Demon Prince** *(od 0.6.0)* (Demon Ruins, po Ceaseless Discharge) — boss z Dark Souls III: dwa demony, potem Demon Prince z laserem albo meteorami; 40 000 dusz.
- Wyłączanie: każdego bossa i przeciwnika osobno w `Setup.bat` („Wszystkie opcje osobno”), wszystkich naraz presetem **Easy**.

## Nowe w 0.5.3

Wersja testowa (pre-release): poprawki sprawdzone w grze, ale mogą pojawić się błędy. Z przerobionych bossów paczka zawiera nadal tylko Artoriasa.

- **Lądowanie po skoku jak w Elden Ringu.** Po skoku z biegu postać ląduje w bieg, a ze sprintu z trzymanym B w sprint, bez hamowania i bez rozpędzania od nowa. Po dłuższym spadaniu zostaje krótkie lądowanie (jak w ER). Wyłączenie: `LandToRun=0` w `bin\er_engine.ini`.
- **Bez poślizgu** po lądowaniu, także po skoku z niższego miejsca na wyższe (schody, krawędź).
- **Bez przeskoku rąk i broni w locie:** animacja skoku z ER gra do końca i przechodzi płynnie w pozę lotu z ER.
- **Znane problemy:** przy lądowaniu po ataku z wyskoku poza przeskakuje (biodra i nogi w dół, przy katanie też ręce), poza R2 młota; poprawka w przygotowaniu.

## Nowe w 0.5.2

Wersja testowa (pre-release): poprawki sprawdzone w grze, ale mogą pojawić się błędy. Z przerobionych bossów paczka zawiera nadal tylko Artoriasa.

- **Podnoszenie przedmiotów w marszu: naprawiony błąd z 0.5.1.** Po podniesieniu w ruchu kolejne przedmioty potrafiły zostawać na ziemi, a postać czasem stawała w miejscu.
- **R2 ze sprintu** (młoty i wielkie młoty, jedną ręką i oburącz): atak z biegu jak w Elden Ringu, zamiast zatrzymania i zwykłego R2.
- **Bronie z unikalnymi atakami** (np. Great Club, Smough's Hammer, Grant, Large Club, Claymore, Moonlight Greatsword):
  - mają ataki z wyskoku swojej grupy broni z ER (młoty także R2 ze sprintu); wcześniej R2 z wyskoku nie działało;
  - ich unikalne ataki zachowują się w tym samym tempie co reszta broni (dopasowanym do ER); wcześniej miały tempo z DSR.
- **Ataki z wyskoku i R2 ze sprintu nie odbijają się od terenu**, także przy skoku pod górę. Broń może przy tym wejść w ziemię, jak w Elden Ringu.
- Przedmiot, którego masz już maksymalną liczbę (np. 99 mchów), zostaje na ziemi bez komunikatu. Tak działa sama gra.
- **Znane problemy:** przy lądowaniu po R1 postać jest jeszcze ściągana w dół; po skoku ze sprintu model lekko się ślizga, a po skoku z biegu postać lekko wyhamowuje.

## Nowe w 0.5.1

Wersja testowa (pre-release): poprawki sprawdzone w grze, ale mogą pojawić się błędy. Z przerobionych bossów paczka zawiera nadal tylko Artoriasa.

- **Estus chowa broń** na czas picia, jak w Elden Ringu, w miejscu i w marszu. Ręka z flaszką trafia do ust, bez mignięcia broni między łykami.
- **Podnoszenie przedmiotów w marszu** (jak w ER): postać nie zatrzymuje się, przedmiot trafia do ekwipunku. Wyłączenie: `PickupWhileMoving=0` w `bin\er_engine.ini`.
- **Ataki z wyskoku:**
  - katana z własnymi atakami z wyskoku z ER (wcześniej zastępcze) i z poprawnym układem rąk; R2 katany w powietrzu działa;
  - pięści i R2 młota z atakami z ER;
  - lądowanie bez ślizgu i bez skoku pozy, koniec lądowania bez przeskakiwania nóg (sekcja `[Jump]` w `bin\er_engine.ini`).
- **Znane problemy:** przy lądowaniu R1 postać jest jeszcze wyraźnie ściągana w dół (przy R2 słabiej); młot przy R2 potrafi się odbić od ziemi, zwłaszcza po skoku na wyższe podłoże.

## Nowe w 0.5.0

- **Artorias — dopracowane efekty drugiej fazy** (sprawdzone w grze):
  - Na mieczu przez całą drugą fazę widać gęstą mroczną aurę. W 0.4.0 efekt na mieczu w ogóle się nie wyświetlał. Z ciała aura zniknęła, żeby się z nią nie zlewała.
  - Trzy skoki (salta zakończone skokiem z góry i dwa wielkie skoki) zapowiadają iskry z końca miecza w locie.
  - Przy uderzeniu miecz wbija się w ziemię, a chwilę później wybucha mały mroczny wybuch z dźwiękiem, na 2 m wokół ostrza. W 0.4.0 ten wybuch nie zadawał obrażeń.
  - Dobrze wyczuty przewrót omija i cios, i wybuch. Przy zbyt wczesnym przewrocie trafi cię wybuch.
  - Skok po saltach ma dźwięk uderzenia miecza o ziemię, a pierwszy z dwóch wielkich skoków jest krótszy (12 m zamiast 15 m).
  - Przejście do drugiej fazy rusza zaraz po zakończeniu bieżącego ciosu (wcześniej czasem z opóźnieniem do 3 s).

## Nowe w 0.4.0

- **Rycerz Artorias — przerobiona walka z drugą fazą** (sekcja „Artorias”). Wczesna wersja: efekty drugiej fazy (dym na mieczu, iskry przed uderzeniem, wybuch przy lądowaniu skoków) są jeszcze do sprawdzenia i dopracowania.
- **Darmowy sprint:** wróg, który już walczy z graczem (goni go albo atakuje) w promieniu 40 m, też wyłącza darmowy sprint — nawet bez namierzenia i bez trafienia.
- **Zawieszenie przy namierzeniu:** z celem za plecami postać z trzymanym kierunkiem zaczynała obrót w miejscu w kółko i nie szła. To błąd oryginalnej gry, który przewroty w dowolną stronę wywoływały częściej; naprawiony u źródła (`LockTurnLoop`, sekcja „Ustawienia”).

## Artorias *(od 0.4.0)*

- **Faza 1** — tylko ataki z Dark Souls, bez wzmocnienia; krótsza niż oryginalna walka.
- **Przejście** — gdy pasek HP spadnie do zera, Artorias nie ginie: klęka w animacji wzmocnienia (nie da się jej przerwać ani zadać obrażeń), odnawia całe HP i kończy wybuchem oraz dwoma pierścieniami mrocznych kul.
- **Faza 2** — wzmocnienie na stałe (mocniejsze ciosy) i nowe ataki przeniesione z Elden Ring Nightreign: długie combo, szarże z cięciem, dwa wielkie skoki pod rząd, salta zakończone skokiem z ciosem z góry. Na mieczu przez całą fazę mroczna aura; skoki zapowiadają iskry z końca miecza, a po wbiciu miecza w ziemię wybucha mały mroczny wybuch.
- Obie fazy mają razem ok. 1,2× HP oryginalnego Artoriasa. Po zabiciu w fazie 2 Artorias daje swoją duszę bossa; dusze pojawiają się z kilkusekundowym opóźnieniem.
- Wyłączenie drugiej fazy: `ArtoriasPhase2=0` w `bin\er_engine.ini` (domyślnie `2`, patrz „Ustawienia”). Ataki z Nightreign zostają w plikach, ale bez przejścia Artorias ginie przy 0 HP.

## Nowe w 0.3.0

- **Aktualizacje z poziomu launchera** (sekcja „Aktualizacje”).
- **Sprint poza walką nie zużywa wytrzymałości** (jak w ER). Przewroty, skoki i ataki kosztują zawsze.
- **Trafienie przerywa picie i użycie przedmiotu** — flaszka nie zostaje już w ręce przy powaleniu.
- **Dusze i człowieczeństwo w ruchu** — przy ich użyciu postać zwalnia do chodu jak przy estusie (wcześniej mogła biec i miała zablokowany kierunek).
- **Estus:** limit prędkości nie wyłącza się już przy długim ciągu łyków.
- **Przewroty przy namierzeniu:** przewrót skolejkowany w trakcie innej animacji (np. reakcji na trafienie) zachowuje wybrany kierunek, zamiast iść w przód; przewrót przy puszczeniu klawisza działa też przy gałce po skosie (przód–bok).
- **Halabardy:** atak z rozbiegu nie jest już nienaturalnie szybki.

## Co zmienia

| Mechanika | Opis |
|---|---|
| **Skok z ER** | Animacje wybicia z Elden Ringa (z miejsca, w marszu, ze sprintu) z przysiadem i wysokością ok. 1,15 m. Sterowanie w locie: obrót i dosuwanie gałką/WASD. Osobny przycisk skoku z miejsca i w marszu. Skok z półki w dół zachowuje rozpęd. Bez przewrotu po lądowaniu. |
| **Ataki z wyskoku z ER** *(wczesna wersja)* | Atak w trakcie skoku (R1 i R2, jedną ręką i oburącz) używa animacji ataków z wyskoku z Elden Ringa: zamach w locie, cios dokończony na ziemi, recovery w czasach ER. Kliknięcie tuż po skoku jest kolejkowane. 14 grup broni białej. |
| **Przewrót we wszystkie strony** | Przy namierzonym celu przewrót w dowolnym kierunku względem kamery zamiast 4 kierunków (własna implementacja w `er_engine.dll`). Bufor klawisza uniku: unik wciśnięty tuż przed kierunkiem nie przepada. |
| **Sprint przy namierzeniu** *(od 0.2.0)* | Przy namierzonym celu przewrót wychodzi przy puszczeniu klawisza (jak w ER i jak w DSR bez namierzenia), więc przytrzymanie klawisza nie robi już przewrotu w bok ani w tył. Od 0.5.5 *(work in progress)* sprint w każdą stronę: postać obraca się w stronę gałki, a po puszczeniu wraca przodem do celu. |
| **Przewroty i backstepy z ER** | Animacje przewrotów (4 progi obciążenia × 4 kierunki) i backstepów z Elden Ringa, z czasami ER: szybsze wyjście z przewrotu, nietykalność 13 klatek. Od 0.2.0 każda akcja po przewrocie ma własny czas z ER (atak najwcześniej, potem przedmiot i kolejny unik, ruch, garda) — ciężkiego przewrotu nie da się już spamować. |
| **Chód, bieg i sprint z ER** | Animacje ruchu z Elden Ringa we wszystkich 9 zestawach postaw broni (bez broni, jedną ręką, oburącz, łuk, kusza, tarcza oburącz) i 3 progach obciążenia. |
| **Tempo ataków z ER** | Ataki zostają z DSR, ale są odtwarzane szybciej w tych fragmentach, gdzie ER jest szybszy: wejście w cios do trafienia (maks. ×1,35) i końcówka do okna następnej akcji (maks. ×2). Nigdy nie zwalnia. Obejmuje R1 jedną ręką i oburącz, atak z biegu i z przewrotu dla 14 grup broni białej (bez pięści, tarcz, łuków, kusz i katalizatorów). R2: przyspieszona końcówka po trafieniu. Ciężkie bronie (wielkie młoty, wielkie topory) mają łagodniejsze przyspieszenie końcówki (maks. ×1,5). |
| **Estus w ruchu** | Picie w marszu, ze skręcaniem (także z pustej flaszki); na czas picia postać zwalnia do wolnego chodu i nie sprintuje (jak w ER). Od 0.2.0 czasy po łyku jak w ER: atak, unik i garda 0,2 s po rozpoczęciu odkładania flaszki, pełny ruch po 0,3 s. |
| **Kamera przy namierzeniu** | Odległość, pole widzenia i wysokość kamery przy namierzonym celu jak w Elden Ringu. |

## Sterowanie

- **Skok na padzie:** **L3** (wciśnięcie lewej gałki), bez żadnych ustawień.
- **Skok na klawiaturze** *(od 0.7.2)*: klawisz z wiersza **„Skok”** w ustawieniach sterowania gry, domyślnie **spacja**. Gra ma jednak domyślnie pod spacją także „Sprint/Przewrót/Krok w tył”. Dopóki oba wiersze mają ten sam klawisz, skok jest pod **`J`**, żeby jedno wciśnięcie nie robiło dwóch rzeczy. Żeby skakać spacją, daj przewrotowi inny klawisz: w oknie moda, na stronie „Gra”, przy wyłączonej grze (okno zmienia tylko te dwa klawisze w pliku ustawień gry i raz zostawia obok kopię `DarkSoulsKeys_before_launcher.ini`), albo w samej grze: System → Ustawienia sterowania → Klawiatura i mysz.
- Skok ze sprintu jak w DSR też działa.
- **Atak z wyskoku:** zwykły przycisk ataku (R1 / R2) w trakcie skoku.

## Ustawienia

`bin\er_engine.ini`:
- `OmniRoll=1` — przewrót we wszystkie strony przy namierzeniu (`0` = 4 kierunki jak w DSR),
- `DirectionalRolls=1` — przy namierzeniu osobne animacje przewrotu w przód, w tył, w lewo i w prawo, postać patrzy na cel (`0` = jeden przewrót obracany w stronę gałki),
- `RollBuffer=1` — bufor klawisza uniku (`0` = wyłączony),
- `LockOnSprint=1` — przy namierzeniu przewrót przy puszczeniu klawisza (`0` = jak w DSR: przewrót w bok i w tył od razu przy wciśnięciu),
- `LockOnSprintFree=1` — sprint w każdą stronę przy namierzeniu, work in progress (`0` = jak w DSR: tylko w przód). Strojenie: `LockOnSprintTurnIn` / `LockOnSprintTurnOut` (tempo obrotu w °/s), `LockOnSprintTurnStart` (po ilu ms trzymania klawisza zaczyna się obrót),
- `AttackFaceTarget=1` — atak zaraz po przewrocie przy namierzeniu obraca postać do celu, jak w Elden Ring (`0` = jak w DSR: cios idzie w kierunku przewrotu),
- `FreeOutOfCombat=1` (sekcja `[Stamina]`) — poza walką sprint nie zużywa wytrzymałości; przewroty, skoki i ataki kosztują zawsze (`0` = jak w DSR). „Walka" = namierzony cel, utrata HP w ostatnich 8 s albo atak bronią w ostatnich 5 s.
- `HitCancelsItem=1` (sekcja `[Items]`) — reakcja na trafienie przerywa picie estusa / użycie przedmiotu (`0` = wyłączone; flaszka potrafi wtedy zostać w ręce przy powaleniu),
- `LockTurnLoop=1` (sekcja `[Fixes]`) — naprawa zawieszenia przy namierzeniu (`0` = zachowanie oryginalnej gry),
- `ArtoriasPhase2=2` (sekcja `[Bosses]`) — druga faza Artoriasa: `2` = automatycznie (włączona w wariancie Normal), `1` = włączona, `0` = wyłączona,
- `GwynPhase2=2` (sekcja `[Bosses]`) — druga faza Gwyna (w fazie testów), wartości jak wyżej,
- `BossTempo=2` (sekcja `[Bosses]`) — szybsze ataki Ornsteina, Smougha, Quelaag i innych bossów z gry, wartości jak wyżej,
- `CheckForUpdates=1` (sekcja `[Update]`) — sprawdzanie nowej wersji przy uruchomieniu (`0` = wyłączone),
- `PushOut=0` (sekcja `[Camera]`) — gra nie wypycha kamery przez strefę dużych wrogów (`1` = jak w grze),
- sekcja `[Original]` (`Camera`, `Estus`, `Jump`, `AttackSpeed`, `FallDamage`, `LockOnRoll`, `LockOn`, `Stamina`, `Pickup`) — `1` = cała funkcja jak w grze; ustawia je `Setup.bat` (po zmianie ręcznej uruchom go jeszcze raz),
- `WallClip=0` (sekcja `[Jump]`) — `1` = skok zaczęty przy ścianie przechodzi przez nią (skróty),
- `Preset=Normal` (sekcja `[Launcher]`) — preset: `Normal`, `Easy`, `OriginalBosses` albo `Movement`; `ExtraMods=` — inne mody ładowane razem z tym,
- sekcja `[Content]` — bossowie i przeciwnicy osobno, np. `gwyn=0`: `auto` = jak w presecie, `1` = włączony, `0` = jak w grze. Obie sekcje ustawia `Setup.bat`; po zmianie ręcznej uruchom go jeszcze raz.

## Znane ograniczenia

- Ataki z wyskoku: przy bardzo długim upadku zamach kończy się w powietrzu i dalej leci zwykłe spadanie.
- Sprint w każdą stronę przy namierzeniu (work in progress): start jest jeszcze trochę sztywny, przy obrocie postać na chwilę zwalnia.
- Zawieszenie przy namierzeniu (postać stoi mimo wciśniętego kierunku) jest naprawione u źródła. Jeśli mimo to postać zawiśnie, zgłoś to z logiem (sekcja „Zgłaszanie błędów”).
- Przy zejściu z krawędzi (bez skoku) nogi na chwilę przeskakują do innej pozy. Przyczyna jest szukana.
- Artorias: balans sprawdzany tylko na NG+; wybuch przy skokach wygląda jeszcze skromnie (mechanika jest ważniejsza). Przejście do drugiej fazy czeka, aż Artorias dokończy cios, którego nie da się przerwać.
- Ślizganie przy lądowaniu po R1 i po skoku ze sprintu (patrz „Nowe w 0.5.2”); z bronią ręce przeskakują do innej pozy przy przejściu skok → spadanie.
- Unik kończący się na ścianie przy namierzeniu potrafi sporadycznie zawiesić postać w pozie do następnej akcji.

## Podziękowania

- **Player Animations Repository** (Nexus Mods, DSR #748) — animacje Elden Ringa przeniesione na szkielet DSR, użyte w plikach `files\movement\chr\*.anibnd.dcx`. **Nie publikuj tej paczki dalej bez zgody autorów tego repozytorium.**
- **DSROmniRoll** (Nexus Mods, DSR #1378) i **Simple Estus Walking** — pomysły, na których wzorowane są własne implementacje przewrotu we wszystkie strony i picia w ruchu. Ich pliki nie są częścią tej paczki.
- **Elden Ring Nightreign** (FromSoftware) — animacje ataków Artoriasa drugiej fazy przeniesione na jego szkielet z DSR (`files\bosses\artorias`); animacje ataków i logika AI Gaping Dragona z Nightreign jako wzór dla `files\bosses\gaping`.
- **Elden Ring** (FromSoftware) — animacje ataków Omen Killera przeniesione na szkielet Capra Demona (`files\bosses\capra`); modele, animacje, dźwięki i AI Kaidena, Godfreya i Crucible Knight Devonii (Elden Ring) przeniesione do DSR jako Kaiden, Gwynfrey i Devonia (`files\bosses\kaiden`, `gwynfrey`, `devonia`).
- **Dark Souls III** (FromSoftware) — model, animacje i dźwięki Dragonslayer Armour przeniesione do DSR (`files\bosses\dragonslayer`).
- **Elden Ring** (FromSoftware) — model i animacje Firesage'a przeniesione do DSR (`files\bosses\firesage`).
- **Dark Souls III** (FromSoftware) — animacje i przejście fazy Soul of Cinder przeniesione na szkielet Gwyna (`files\bosses\gwyn`); kombinacje ataków SoC jako wzór dla `files\bosses\_scripts\m18_00_gwyn`.
- **Mod Engine 2** (soulsmods; wersja z obsługą DSR od AltimorFP, z paczki Nikolay97) — ładowanie modów (nie jest dołączony).
- **MinHook** (Tsuda Kageyu) — biblioteka hooków wkompilowana w `er_engine.dll`.

Narzędzia: SoulsFormats, soulstruct, Ghidra, DS Anim Studio (szablon TAE).
