# Testy: co masz zrobić

Stan: 2026-12-06. **Jedyna lista testów.** Tu jest tylko to, czego potrzeba od Ciebie.
Tło i wpisy logu (dla Claude): [TESTY_TECH.md](TESTY_TECH.md). Zaliczone i dawne: [TESTY_HISTORIA.md](TESTY_HISTORIA.md).

| Nr | Co | Czas | Kiedy |
|---|---|---|---|
| 1x | **Skok z miejsca: czy przeskok nóg zniknął (eksperyment A)** | 5 min | teraz |
| 1k | **Kamera: nagrać próby w obu grach** | 25 min | teraz |
| 1e | Gdy pad znowu przestanie działać: sprawdzenie przed restartem | 2 min | kiedy się zdarzy |
| 2 | Gwyn: przejście do fazy 2 | 10–15 min | kiedy chcesz |
| 4 | Panel debugowy: reset areny z bossem (Ctrl+Alt+9) | 3 min | kiedy chcesz |
| 3 | Centipede: czy mackę da się trafić | 5 min | kiedy chcesz |
| – | Paczka wydania 0.5.8, Linux | – | później, nic teraz nie rób |

## TERAZ

### 1x. Skok z miejsca: przeskok nóg przy szczycie
Zmienione tylko w skoku z miejsca: przesunąłem jedno zdarzenie animacji, które wypadało dokładnie w chwili przeskoku.
- **Uruchom:** zamknij grę, jeśli jest włączona, potem `GRACZ\uruchom\normal.bat`. Płaskie miejsce.
- **Zrób:** 3 skoki z miejsca, najlepiej nagrane z boku (OBS 60 kl./s). Potem 2 skoki w biegu i jedno zejście z
  krawędzi (np. schodek albo murek).
- **Odpowiedz:**
  - przeskok nóg przy szczycie skoku z miejsca: jest taki sam / mniejszy / zniknął / przesunął się na później?
  - zejście z krawędzi i lądowanie wyglądają jak wcześniej?
- **Oddajesz:** odpowiedzi i, jeśli nagrywałeś, godzinę nagrania. Na koniec F8.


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

### 4. Panel debugowy: reset areny z bossem
Panel jest sprawdzony (06.12), skróty poniżej do użytku. Został tylko jeden punkt.
- **Uruchom:** `GRACZ\uruchom\normal.bat`, pokonaj dowolnego bossa, potem Ctrl+Alt+9.
- **Odpowiedz:** czy po warpie do ogniska boss jest z powrotem na arenie?

Skróty: **Ctrl+Alt+cyfra**, okno gry ma mieć fokus. Sygnał dźwiękowy: wysoki = włączone / zrobione, niski = wyłączone,
długi bardzo niski = nie udało się lub niedostępne. Ekranu panel nie ma.

| Skrót | Co robi |
|---|---|
| Ctrl+Alt+1 | noclip; `PageUp` w górę, `PageDown` w dół, `Home` szybciej, `End` wolniej (x1, x2, x4, x8, x16) |
| Ctrl+Alt+3 / 4 | gracz nie umiera / każdy cios zabija |
| Ctrl+Alt+5 / 6 | AI wrogów zamrożone / wrogowie nie atakują |
| Ctrl+Alt+7 / 8 | zapisz pozycję / teleport na zapisaną pozycję (ta sama mapa) |
| Ctrl+Alt+9 | reset areny: boss wraca, warp do ostatniego ogniska |
| Ctrl+Alt+0 | zapisz stan panelu w logu |

Ctrl+Alt+2 (hitboxy) jest wyłączony: daje tylko długi niski sygnał.

### 2. Gwyn: przejście do fazy 2
- **Uruchom:** `GRACZ\uruchom\normal.bat`, walka w Kiln of the First Flame.
- **Odpowiedz tak / nie:**
  - Klęk rusza od razu, także w środku kombinacji i w trakcie odskoku?
  - Miecz wchodzi w ziemię ostrzem w dół, a wybuch jest przy ziemi?
  - Obracanie miecza w dłoniach wygląda naturalnie?
  - Wejście w klęk wygląda płynnie (bez przeskoku pozy)?
  - Po klęku zawsze jest wbicie miecza, pełny pasek HP i faza 2, bez powtórki klęku?
  - W fazie 2 Gwyn normalnie ginie przy 0 HP?
- **Jeśli zauważysz:** czy fala przy wbiciu rani tylko w zasięgu efektu; czy chwyt działa; czy walka nie jest za długa.
- **Na koniec:** F8.

### 3. Centipede: czy mackę da się trafić
- **Uruchom:** `GRACZ\uruchom\easy.bat` (bez przeróbek bossów), Demon Ruins.
- **Odpowiedz:** czy w grze bez naszych zmian bossa da się trafić wyciągniętą mackę, zwłaszcza koniec z paszczą?

### Paczka wydania 0.5.8 (launcher)
Czeka do zamknięcia tematu skoku (decyzja 03.12). Nową paczkę i kroki testu dostaniesz wtedy.

### Linux
Tylko gdy będziesz mieć Linuksa pod ręką: rozpakuj paczkę poza folderem gry, uruchom `setup/Setup.sh` i sprawdź, czy
mod działa (przy namierzeniu przewrót w każdą stronę). Pełne kroki: [TESTY_TECH.md](TESTY_TECH.md).

## Przy zwykłej grze
- Postać stoi mimo wciśniętego kierunku: **przytrzymaj gałkę jeszcze ok. 2 s, potem F8**, dopiero potem unik
  (przy trzymanej gałce log sam zapisuje stan postaci).
- Coś innego jest nie tak: F8 i napisz mniej więcej godzinę.
- F8 działa w `normal.bat` / `easy.bat` i w paczce wydania przez `Launch_with_logs.bat`.

## Nie zgłaszaj (znane)
- Zawieszenia w arenie Stray Demona; Stray ma tylko 2 ataki.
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
