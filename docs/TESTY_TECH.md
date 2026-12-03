# Testy: notatki techniczne

Dla Claude i do wglądu. **To nie jest lista zadań:** co gracz ma zrobić, jest tylko w [TESTY.md](TESTY.md).
Tu: tło, oczekiwane wpisy logu, strojenie. Nowe notatki dopisywać pod numerem testu z `TESTY.md`.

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

## Opisy testów S i U (stan sprzed 03.12)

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

## Opisy testów czekających (L, Gwyn, Centipede, Linux)

L. **Launcher z przełącznikami „przywróć z oryginalnej gry” — paczka 0.5.8 (nie nocna, przebudowana 23.11 wieczorem).** Rozpakuj `dist\release\ER-Inspired_DSR_Remake_v0.5.8.zip` do NOWEGO folderu (stary z poprzedniej 0.5.8 usuń), uruchom `Setup.bat`. Zaliczone 23.11: gra startuje (Normal), wykrywanie wspólnych plików z innym modem działa.
   - Okno: trzy zakładki (Mod Engine 2, Rozgrywka, Inne mody). W „Rozgrywka”: Normal / Easy, 9 pól „Przywróć z oryginalnej gry” (opis po najechaniu), „Przenikanie przez ściany na początku skoku”, aktualizacje.
   - **Normal, nic nie zaznaczone:** `Launch_with_logs.bat`, F8. W logu `ArtoriasPhase2=1 (auto: ... loads "files/bosses")`, `[Original] Camera=0 Estus=0 ... WallClip=0`. Skok przy ścianie (np. przy zamkniętych drzwiach) już nie przenika.
   - **Przenikanie włączone:** skok przy ścianie przechodzi jak dawniej (`WallClip=1`).
   - **Wszystkie 9 pól zaznaczone:** Estus pity w miejscu całym ciałem, skok tylko ze sprintu (animacja z gry), kamera namierzania jak w grze, ataki w tempie gry, przewrót przy namierzeniu w 4 kierunkach od razu, sprint zużywa staminę, postać staje przy podnoszeniu, upadek z ok. 11 m zabiera ok. 360 przy 1500 HP. F8.
   - **Easy:** wybierz Easy (bez pól), F8: `ArtoriasPhase2=0 (... does not load "files/bosses")`; ruch z ER działa.
   - Na co uważać: czy po zaznaczeniu „Picie Estusa” / „Skok i lądowanie” nic się nie sypie (zawieszenie, T-poza, brak animacji) — wtedy od razu F8.

2. **Gwyn: dwie fazy** (Kiln of the First Flame, nowe 15.11 w nocy). Faza 1 to Gwyn z DS1 (stare ruchy i stare AI), faza 2 to ruchy i AI z Soul of Cinder (te z testu 15.11).
   - Test 15.11 w nocy, pierwsza próba: faza 1 w porządku. Przy 0 HP Gwyn został na 1 HP, ale przejście się nie zaczęło (AI go nie zleciło), a po 20 s zginął. Poprawione.
   - Druga próba: **przejście działa** (klęk, wbicie miecza, fala, pełny pasek HP). Fala z bliska jeszcze nie sprawdzona.
   - Z logu (16.11): w fazie 2 grają ruchy SoC (inne czasy i zasięgi niż w fazie 1, takie same jak w teście paczki SoC). Na oko różnią się mało; wyraźna różnica przyjdzie z nowymi atakami.
   - Poprawione 16.11: przejście czekało 0–11 s, bo zwykła reakcja z fazy 1 (np. na łyk Estusa) wypychała je z kolejki. **Teraz ma ruszyć zaraz po ciosie, który właśnie trwa (1–2 s).**
   - **Test 3 (gracz, wynik zapisany 29.11; Gwyn jest już w wydaniu):** przejście rusza szybko (z logu: 2,3 s i 0 s po 0 HP), fala zadaje obrażenia, ogień na ostrzu trzyma się całą fazę 2. Poświaty z piersi gracz nie zauważył (nieistotne). Uwaga gracza: klęk wygląda jak reakcja na trafienie, więc gdy Gwyn kończy jeszcze cios albo odskakuje, przejście wygląda nie na miejscu. Ma przerywać to, co Gwyn właśnie robi. Faza 2 jest za mało inna od fazy 1 jak na finałowego bossa. Z logu: w fazie 2 grają kombinacje SoC, których nie ma w fazie 1 (po cięciu: cięcie oburącz 3014, cios od dołu 3016 i zakończenie 3015).
   - **Test 4 (29.11): nie zadziałało.** Gwyn skończył kombinację, postał, odsunął się i dopiero wtedy klęknął. Przyczyna: zdarzenie trafiło do skryptu złej mapy (Azyl Nieumarłych zamiast Kiln), więc przejście włączyło dopiero zapasowe AI po 4,5 s. Poprawione. Drugi problem: **przy wbiciu miecz był skierowany w górę**. W DS3 boss obraca miecz w dłoni ostrzem w dół, a ten obrót nie przeszedł przy porcie. Też poprawione (ostrze w chwili wbicia w dół).
   - **Nowe 29.11, do sprawdzenia najpierw: przejście natychmiast (druga próba) i miecz przy wbiciu.** Teraz klęk włącza skrypt mapy (jak w DS3), a nie AI: w chwili zejścia do 1% HP Gwyn przerywa to, co właśnie robi (cios, odskok, krok), i od razu opada na kolano. Potem unosi miecz, obraca go w dłoniach ostrzem w dół i wbija w ziemię. Sprawdzić:
     - czy miecz przy wbiciu wchodzi ostrzem w ziemię, a wybuch jest przy ziemi; czy obrót miecza w dłoniach (przed wbiciem i przy wstawaniu) wygląda naturalnie;
     - czy klęk rusza od razu, także w środku kombinacji i w trakcie odskoku;
     - czy wejście w klęk nie jest za ostre (ucięty cios, przeskok pozy); przejście jest z płynnym wtopieniem, da się je stroić;
     - czy po klęku zawsze przychodzi wbicie miecza, pasek HP wraca i faza 2 rusza normalnie (nie powtarza klęku);
     - czy w fazie 2 Gwyn normalnie ginie przy 0 HP, bez kilkunastu sekund na 1 HP;
     - (rzadki przypadek) zejście do 1% HP w trakcie chwytu, jeśli się zdarzy.
     - F8 po walce. Gdyby skrypt nie zadziałał, AI po 3 s samo zleci przejście (jak w teście 3).
   - **Przejście przy 0 HP:** Gwyn nie ginie. Cofa się i opada na kolano z lewą ręką na ziemi, wstaje, unosi miecz oburącz i wbija go w ziemię. W chwili wbicia: wybuch ognia przy mieczu, fala światła wokół niego (jak cud Wrath of the Gods, ok. 4 m), a pasek HP wraca do pełna w około sekundę.
   - Sprawdzić przejście:
     - startuje raz, przy 0 HP;
     - w trakcie boss nie traci HP i nie da się go przerwać;
     - fala trafia tylko w zasięgu widocznego efektu, a przewrót we właściwej chwili albo odejście ją omija (trafienie powala).
   - **Znak fazy 2 (nowe 16.11, decyzja gracza „dodaj znak”):** od wbicia miecza do końca walki:
     - ogień na całym ostrzu (dotąd Gwyn ma płomień tylko przy rękojeści; dochodzi ten sam płomień w połowie ostrza i na czubku);
     - czerwona poświata z piersi, jak z Red Tearstone Ring.
     - Ocenić każdą część osobno: widać, ładne, za mało, za dużo, zostawić czy usunąć. Jeśli którejś nie widać, też napisać.
   - Sprawdzić fazę 2:
     - reakcje na trafienie i śmierć wyglądają normalnie;
     - chwyt i rzut działają;
     - (przy okazji) włosy i broda.
   - Długość walki: każdy pasek ma teraz 900 HP zamiast jednego 1550. Czy razem nie wychodzi za długo albo za krótko?
   - Nowych ataków SoC (piorun, włócznia, burza, kombinacja z wybuchem) jeszcze nie ma: to kolejne etapy.
   - F8 po walce.
3. **Centipede Demon: test rozstrzygający** (Demon Ruins), z `launch_er_engine.bat`, **bez paczek bossów**.
   - Czy w oryginale da się trafić wyciągniętą mackę, zwłaszcza jej koniec z paszczą.
   - Od tego zależy, czy problem jest w naszych zmianach, czy w samej grze.
4. **Linux (nowe 16.11, paczka 0.5.5):** skrypt `setup/Setup.sh` (eksperymentalny, nigdy nie uruchomiony na Linuksie).
   - Kroki:
     1. Rozpakuj paczkę poza folderem gry, np. `~/Games/`. Mod Engine 2 z obsługą DSR rozpakuj obok, np. `~/Games/ModEngine2`.
     2. W Steamie wymuś Proton dla gry i uruchom ją raz do menu.
     3. `bash ~/Games/ER-Inspired_DSR_Remake_v0.5.5/setup/Setup.sh` (albo z `--me2 <folder>`); skrypt wypisze linię do Opcji uruchamiania: `"/ścieżka/Launch_ER-Inspired_DSR_Remake.sh" %command%`.
     4. Graj. Mod działa, jeśli przy namierzeniu przewrót idzie w każdą stronę.
   - Kontrola bez gry: `Launch_ER-Inspired_DSR_Remake.sh --dry-run <coś> .../DarkSoulsRemastered.exe` wypisze przepisaną komendę.
   - Wariant z logiem: `--logs` przed `%command%`; F8 zapisuje `bin/er_engine.log`.
   - Gdy gra startuje bez moda albo jest błąd `Couldn't create process: 2e4`: spróbuj też z `--no-game-path`, a wyjście Steama uruchomionego z terminala (`steam`) zachowaj dla mnie.
   - Największa niewiadoma: czy launcher ME2 pod Protonem przyjmie ścieżkę gry (`-p`). Dlatego jest opcja `--no-game-path`.

## Uruchamianie

- **Prawie wszystko:** `dist\mods\bossy_nightreign\launch_test_all.bat`.
  - F8 działa tylko tu i w paczce wydania przez `Launch_with_logs.bat` (od 0.5.5). Zwykłe launchery wydań nie zapisują logu.
  - Zawiera wszystkich przerobionych bossów: Artoriasa, Capra, Gaping, Centipede, Stray i Gwyna.
- **Wyjątek, punkt 3 (Centipede):** `dist\mods\c0000_er_engine\launch_er_engine.bat` (sam mod, bez bossów).
- Gdy coś jest nie tak: **F8** od razu (zapisuje log). W wiadomości napisz mniej więcej godzinę.

## Na bieżąco

- **Zawieszenie postaci** (stoi w miejscu mimo wciśniętego kierunku): F8 od razu.
- **Paczka 0.5.5:** jeśli zagrasz z zainstalowanej paczki (launcher wydania zaproponuje aktualizację), napisz, czy wszystko działa jak w wersji testowej. Nowe w niej: sprint w każdą stronę przy namierzeniu (v3.1), Gwyn z dwiema fazami (w fazie testów), `Launch_with_logs.bat` (log i F8 dla testerów), skrypt pod Linuksa. Przy okazji sprawdź raz `Launch_with_logs.bat`: F8 w grze, potem czy `bin\er_engine.log` powstał i ma wpisy z gry.

## Znane problemy, pełny opis

- **Zawieszenie w arenie Stray Demona** (test 15.11: wiele razy, gdzie indziej rzadko). Przyczyna jest w logu do zbadania; na razie odłożone.
- **Stray Demon ma tylko 2 ataki:** paczka zmienia tylko animacje, AI jest z gry. Nowe ataki wymagają pracy nad AI (na później).
- **Lądowanie po ataku z wyskoku: przeskok pozy** (biodra i nogi w dół, przy katanie też ręce), poza R2 młota. Próba z 15.11 w nocy (szybsze opadanie, żeby ziemia przyszła przed uderzeniem) wyłączona: łuk wyglądał na ściągnięty w dół. Druga próba (wolniejszy zamach w powietrzu) też wyłączona: lądowanie wypadało we właściwej chwili, a przeskok przy R2 katany został i doszło mignięcie na początku zamachu. Temat odłożony.
- Broń wchodzi w teren przy R2 ze sprintu i z wyskoku (koszt tego, że się nie odbija; w ER tak samo).
- Przedmiot, którego masz już 99, zostaje na ziemi bez komunikatu (tak działa gra).

## Decyzje bez gry, tło

- **Gwyn, faza 2** (gracz 15.11: „jak najbardziej za”): nowe ataki SoC (piorun w ziemię, włócznia pioruna, burza piorunów, kombinacja z wybuchem).
  - Decyzje 15.11: faza 1 = Gwyn z DS1, faza 2 = cały SoC, przejście przy 0 HP z odnowieniem paska.
  - Etap 0 zrobiony bez gry. Launcher bierze parametry bossów ze wspólnego pliku `files_bosses_param`.
  - Etap 1 (dwie fazy, przejście, bez nowych ataków) jest w teście: punkt 2.
  - Otwarte pytania:
    - kolor piorunów (złoty Sunlight Spear czy niebieski);
    - rozmiar wybuchów (11,5 m jak w DS3 czy dopasowany do efektu);
    - burza: 12 czy 24 pioruny;
    - dodatki (doskok, ciosy z opóźnieniem, buff po chwycie);
    - czy Gwyn ma wejść do wydania.
- **Postura i cios krytyczny po przełamaniu** (jak w ER): czy zaczynamy od Black Knighta? Wynik analizy: animacja 2100 Black Knighta ma w TAE zdarzenia JumpTable 41 i typ 67, których zwykłe animacje nie mają. Hipoteza: „można wykonać ripostę”. Test: przełącznik w nocnej DLL, który po kilku trafieniach zleca 2100 najbliższemu Black Knightowi.
