# Testy: co masz zrobić

Stan: 2026-12-03. **Jedyna lista testów.** Tu jest tylko to, czego potrzeba od Ciebie.
Tło i wpisy logu (dla Claude): [TESTY_TECH.md](TESTY_TECH.md). Zaliczone i dawne: [TESTY_HISTORIA.md](TESTY_HISTORIA.md).

| Nr | Co | Czas | Kiedy |
|---|---|---|---|
| 1 | Pomiar skoku w Elden Ringu | 30–40 min | teraz, to jedyne pilne |
| 2 | Gwyn: przejście do fazy 2 | 10–15 min | kiedy chcesz |
| 3 | Centipede: czy mackę da się trafić | 5 min | kiedy chcesz |
| – | Paczka wydania 0.5.8, Linux | – | później, nic teraz nie rób |

Obecnego skoku w DSR już nie testujemy ani nie stroimy (03.12): następny test skoku będzie po nowym module lotu.

## TERAZ

### 1. Pomiar skoku w Elden Ringu
- **Instrukcja krok po kroku:** `GRACZ\modele\pomiar_skoku_er\URUCHOM.md`.
- **Skrót:** gra offline → `1_kalibracja.bat` → `2_pomiar.bat` i seria skoków.
- **Oddajesz:** wiadomość „zrobiłem pomiar”. Jeśli kalibracja nie pokaże `OK`, wyślij komunikat zamiast mierzyć.

### 1b. Jedna wersja zamiast nocnej (po zakończeniu automatu modeli)
- **Najpierw:** `GRACZ\uruchom\po_automacie_scalenie.bat` (raz; sam odmówi, jeśli automat jeszcze pracuje).
- **Uruchom:** `GRACZ\uruchom\normal.bat` (zastępuje `test_nocny.bat`), zwykła gra przez kilka minut: bieg, przewroty,
  skok, atak, namierzenie, Estus. Potem krótko `GRACZ\uruchom\easy.bat` (zastępuje `glowny_mod.bat`).
- **Odpowiedz:** czy coś działa inaczej niż w dotychczasowym teście nocnym? Czy log powstaje w
  `dist\mods\c0000_er_engine\bin\er_engine.log`, a F8 dopisuje znacznik?

## Później (bez pośpiechu)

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
- Postać stoi mimo wciśniętego kierunku: **F8 od razu**.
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
