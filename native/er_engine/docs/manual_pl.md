## Start {#start}

1. Pobierz [Mod Engine 2 dla Dark Souls Remastered](https://www.nexusmods.com/darksoulsremastered/mods/790) i rozpakuj go gdziekolwiek. Wersja z GitHuba (`ModEngine-2.1.0.0`) nie obsługuje tej gry.
2. Rozpakuj całe archiwum moda do zwykłego folderu, nie do folderu gry.
3. Uruchom `Setup.bat` (Windows) albo `Setup_Linux` (Linux). Okno samo znajdzie Mod Engine 2.
4. Wybierz, jak chcesz grać, i kliknij **GRAJ**.

> **Graj tylko offline.** Mod zmienia grę w pamięci, a gra online grozi banem. Mod sam nie blokuje sieci: przełącz Steama w tryb offline albo ustaw w grze start offline.

Mod niczego nie instaluje i nie zmienia plików gry ani Mod Engine 2. Zapisuje tylko w swoim folderze, a poza nim najwyżej skrót i klawisze przewrotu i skoku (jeśli zmienisz je w oknie). Gra uruchomiona zwyczajnie ze Steama działa bez moda.

Mod jest zrobiony dla obecnej wersji gry ze Steama. Przy innej wersji okno ostrzega, a ruch z Elden Ringa nie będzie działał.

## Sterowanie {#sterowanie}

| | Pad | Klawiatura |
|---|---|---|
| **Skok** | L3 (wciśnięcie lewej gałki) | klawisz „Skok” z ustawień gry, zwykle spacja |
| **Atak z wyskoku** | R1 albo R2 w trakcie skoku | zwykły atak w trakcie skoku |
| **Sprint i przewrót** | bez zmian | bez zmian |

Gra ma domyślnie pod spacją także przewrót. Dopóki oba są pod jednym klawiszem, skok jest pod **J**, żeby jedno wciśnięcie nie robiło dwóch rzeczy. Inny klawisz dla przewrotu ustawisz w oknie moda na stronie „Gra” (przy wyłączonej grze) albo w grze: System → Ustawienia sterowania → Klawiatura i mysz. Przed pierwszą zmianą okno zostawia kopię ustawień gry: `DarkSoulsKeys_before_launcher.ini`.

## Presety i opcje {#opcje}

| Preset | Ruch z Elden Ringa | Bossowie z Dark Souls | Nowi przeciwnicy | Stamina i upadki |
|---|---|---|---|---|
| **Normal** | tak | przerobieni | tak | złagodzone |
| **Easy** | tak | jak w grze | nie | złagodzone |
| **Oryginalni bossowie** | tak | jak w grze | tak | złagodzone |
| **Tylko ruch** | tak | jak w grze | nie | jak w grze |

Każdą opcję włączysz i wyłączysz osobno: strona „Gra”, „Wszystkie opcje osobno”. Zmiany działają od następnego uruchomienia gry. Wyłączony boss nie cofa zapisu: pokonany zostaje pokonany, a zdobyte przedmioty zostają.

{OPTIONS}

## Inne mody {#mody}

- **Mody graficzne:** okno poleca kilka modów innych autorów i prowadzi do ich stron. Po pobraniu samo znajduje plik w Pobranych, rozpakowuje go i dodaje. Nie są częścią tej paczki i nie były jeszcze sprawdzone w grze razem z nią. Gdy gra przestanie się uruchamiać, wyłącz ostatnio dodany.
- **Własny mod:** strona „Inne mody”, folder z plikami gry albo plik DLL. Okno mówi, które pliki zmieniają oba mody. Wtedy działa plik z tego moda.

## Aktualizacja i usunięcie {#aktualizacja}

- **Windows:** przed każdym startem gry mod sprawdza na GitHubie, czy jest nowsza wersja, i pyta, czy ją zainstalować. Ustawienia zostają, a poprzednia wersja trafia do `_backup`. Sprawdzanie wyłączysz w Ustawieniach.
- **Linux:** okno pokazuje, że jest nowa wersja. Rozpakuj ją do nowego folderu, uruchom `Setup_Linux` i wklej w Steamie nową linię.
- **Po przeniesieniu folderu moda** uruchom okno jeszcze raz i kliknij „Zapisz”.
- **Usunięcie:** skasuj folder moda i skrót. Na Linuksie wyczyść też Opcje uruchamiania gry w Steamie. **Axe of Gwynfrey** zostaje w zapisie: w grze bez moda jego miejsce jest puste, a postać bije pięściami.

## Linux {#linux}

1. Rozpakuj mod poza folderem gry, np. do `~/Games/`. W ścieżce nie może być polskich liter.
2. Uruchom grę raz ze Steama przez Protona, żeby powstały jej pliki.
3. Uruchom `Setup_Linux`. Jeśli dwuklik nie działa, zaznacz we właściwościach pliku „wykonywalny” albo wpisz w terminalu `./Setup_Linux`.
4. Okno pokaże jedną linię. Wklej ją w Steamie: Dark Souls Remastered → Właściwości → Ogólne → Opcje uruchamiania.
5. Od teraz grę z modem uruchamia przycisk **GRAJ** w oknie i zwykły „Graj” w Steamie.

Potrzebny jest `python3` (jest w prawie każdej dystrybucji). Mod był uruchamiany na CachyOS z Protonem Experimental i 11.0. Steam Deck i Steam z Flatpaka: niesprawdzone.

**Bez okna:** `bash setup/Setup.sh` robi to samo w terminalu. Przydatne opcje: `--me2 FOLDER`, `--preset Easy`, `--off gwyn,estus`, `--on kaiden`, `--options` (lista), `--coop FOLDER`.

{COOP}

## Zgłaszanie błędów {#bledy}

Gdy coś działa źle (np. postać się zawiesza), uruchom grę z okna: **Ustawienia → Uruchom z logiem**. To ta sama wersja moda, tylko z zapisem tego, co się dzieje.
1. Graj normalnie. Gdy coś pójdzie nie tak, od razu naciśnij **F8** (zapisuje ostatnie zdarzenia).
2. Po wyjściu z gry wyślij plik **`bin\er_engine.log`** z folderu moda (np. w zgłoszeniu na GitHubie) i napisz, co się stało i mniej więcej kiedy. Poprzednie uruchomienie zostaje w `bin\er_engine.prev.log`.

Log zawiera tylko zdarzenia z gry (animacje, przyciski, pozycje postaci), bez danych osobistych.

### Panel testowy

Skróty do szybkiego sprawdzania rzeczy w grze. Działają tylko w grze uruchomionej z logiem i po włączeniu panelu w Ustawieniach okna. **Uwaga:** nieśmiertelność, zabijanie jednym ciosem, reset areny, dusze, materiały, bronie, poziom broni i teleport do ognisk zmieniają Twój zapis gry (np. pokonany boss wraca). Najlepiej używaj panelu na osobnej postaci.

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

## Znane ograniczenia {#ograniczenia}

- Ataki z wyskoku: przy bardzo długim upadku zamach kończy się w powietrzu i dalej leci zwykłe spadanie.
- Sprint w każdą stronę przy namierzeniu (work in progress): start jest jeszcze trochę sztywny, przy obrocie postać na chwilę zwalnia.
- Zawieszenie przy namierzeniu (postać stoi mimo wciśniętego kierunku) jest naprawione u źródła. Jeśli mimo to postać zawiśnie, zgłoś to z logiem (sekcja „Zgłaszanie błędów”).
- Przy zejściu z krawędzi (bez skoku) nogi na chwilę przeskakują do innej pozy. Przyczyna jest szukana.
- Artorias: balans sprawdzany tylko na NG+; wybuch przy skokach wygląda jeszcze skromnie (mechanika jest ważniejsza). Przejście do drugiej fazy czeka, aż Artorias dokończy cios, którego nie da się przerwać.
- Ślizganie przy lądowaniu po R1 i po skoku ze sprintu (patrz „Nowe w 0.5.2”); z bronią ręce przeskakują do innej pozy przy przejściu skok → spadanie.
- Unik kończący się na ścianie przy namierzeniu potrafi sporadycznie zawiesić postać w pozie do następnej akcji.

## Ruch i walka: szczegóły {#ruch}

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

## Bossowie i przeciwnicy: szczegóły {#bossowie}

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

### Artorias

- **Faza 1** — tylko ataki z Dark Souls, bez wzmocnienia; krótsza niż oryginalna walka.
- **Przejście** — gdy pasek HP spadnie do zera, Artorias nie ginie: klęka w animacji wzmocnienia (nie da się jej przerwać ani zadać obrażeń), odnawia całe HP i kończy wybuchem oraz dwoma pierścieniami mrocznych kul.
- **Faza 2** — wzmocnienie na stałe (mocniejsze ciosy) i nowe ataki przeniesione z Elden Ring Nightreign: długie combo, szarże z cięciem, dwa wielkie skoki pod rząd, salta zakończone skokiem z ciosem z góry. Na mieczu przez całą fazę mroczna aura; skoki zapowiadają iskry z końca miecza, a po wbiciu miecza w ziemię wybucha mały mroczny wybuch.
- Obie fazy mają razem ok. 1,2× HP oryginalnego Artoriasa. Po zabiciu w fazie 2 Artorias daje swoją duszę bossa; dusze pojawiają się z kilkusekundowym opóźnieniem.
- Wyłączenie drugiej fazy: `ArtoriasPhase2=0` w `bin\er_engine.ini` (domyślnie `2`, patrz „Ustawienia”). Ataki z Nightreign zostają w plikach, ale bez przejścia Artorias ginie przy 0 HP.

## Plik ustawień {#ustawienia}

Wszystko, co ważne, jest w oknie. Tu są dodatkowe wartości dla ciekawych. Plik otworzysz w oknie: Ustawienia → Plik ustawień.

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

{TESTERS}

## Historia zmian {#zmiany}

{CHANGES}

## Podziękowania {#podziekowania}

- **Player Animations Repository** (Nexus Mods, DSR #748) — animacje Elden Ringa przeniesione na szkielet DSR, użyte w plikach `files\movement\chr\*.anibnd.dcx`. **Nie publikuj tej paczki dalej bez zgody autorów tego repozytorium.**
- **DSROmniRoll** (Nexus Mods, DSR #1378) i **Simple Estus Walking** — pomysły, na których wzorowane są własne implementacje przewrotu we wszystkie strony i picia w ruchu. Ich pliki nie są częścią tej paczki.
- **Elden Ring Nightreign** (FromSoftware) — animacje ataków Artoriasa drugiej fazy przeniesione na jego szkielet z DSR (`files\bosses\artorias`); animacje ataków i logika AI Gaping Dragona z Nightreign jako wzór dla `files\bosses\gaping`.
- **Elden Ring** (FromSoftware) — animacje ataków Omen Killera przeniesione na szkielet Capra Demona (`files\bosses\capra`); modele, animacje, dźwięki i AI Kaidena, Godfreya i Crucible Knight Devonii (Elden Ring) przeniesione do DSR jako Kaiden, Gwynfrey i Devonia (`files\bosses\kaiden`, `gwynfrey`, `devonia`).
- **Dark Souls III** (FromSoftware) — model, animacje i dźwięki Dragonslayer Armour przeniesione do DSR (`files\bosses\dragonslayer`).
- **Elden Ring** (FromSoftware) — model i animacje Firesage'a przeniesione do DSR (`files\bosses\firesage`).
- **Dark Souls III** (FromSoftware) — animacje i przejście fazy Soul of Cinder przeniesione na szkielet Gwyna (`files\bosses\gwyn`); kombinacje ataków SoC jako wzór dla `files\bosses\_scripts\m18_00_gwyn`.
- **Mod Engine 2** (soulsmods; wersja z obsługą DSR od AltimorFP, z paczki Nikolay97) — ładowanie modów (nie jest dołączony).
- **MinHook** (Tsuda Kageyu) — biblioteka hooków wkompilowana w `er_engine.dll`.
- **Avalonia** (AvaloniaUI, licencja MIT), czcionki **Inter** i **Marcellus** (SIL Open Font License) — okno na Linuksa.

Narzędzia: SoulsFormats, soulstruct, Ghidra, DS Anim Studio (szablon TAE).
