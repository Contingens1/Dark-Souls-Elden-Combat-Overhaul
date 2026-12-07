# Testy: co masz zrobić

Stan: 2026-12-07. **Jedyna lista testów.** Tu jest tylko to, czego potrzeba od Ciebie.
Tło i wpisy logu (dla Claude): [TESTY_TECH.md](TESTY_TECH.md). Zaliczone i dawne: [TESTY_HISTORIA.md](TESTY_HISTORIA.md).

| Nr | Co | Czas | Kiedy |
|---|---|---|---|
| 9 | **Paczka 0.5.9: Seamless Co-op we dwoje** | 30 min | teraz |
| 1k | **Kamera: nagrać próby w obu grach** | 25 min | teraz |
| 1e | Gdy pad znowu przestanie działać: sprawdzenie przed restartem | 2 min | kiedy się zdarzy |
| 5 | **Godfrey w Anor Londo i Devonia na dachu Twierdzy Sena** | 15 min | po wcieleniu przez główny |
| 8 | Asylum i Stray Demon w zwykłym zestawie testowym | 10 min | kiedy chcesz |
| 4 | Panel debugowy: reset areny z bossem (Ctrl+Alt+9) | 3 min | kiedy chcesz |
| 3 | Centipede: czy mackę da się trafić | 5 min | kiedy chcesz |
| – | Paczka wydania 0.5.8, Linux | – | później, nic teraz nie rób |

## TERAZ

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
  kto był hostem. Logi: jeśli coś się zawiesi, następnym razem uruchomcie `Launch_with_logs.bat` (bez co-opu) albo napisz.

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

### 5. Godfrey (Anor Londo) i Devonia (dach Twierdzy Sena): triggery
Bez łupu (nic nie wypada), dusze 2000, bez muzyki. Bossowie startują dopiero po wejściu w strefę, którą zapisałeś.
- **Uruchom:** `dist\mods\bossy_nightreign\launch_test_all.bat`, wczytaj zapis sprzed pierwszego wejścia do Anor Londo.
- **Godfrey (poprawka 07.12):** po wejściu do Anor Londo ognisko ma być rozpalone i dać się zapalić. Mgły w przejściu do windy
  nie ma. Nie siadaj jeszcze przy ognisku i idź do windy: nic się nie dzieje. Wróć, zapal ognisko (usiądź, wstań), idź do
  windy: ok. 3 m przed wejściem do windy ma się pojawić Godfrey (ok. 15 m za Tobą, na podłodze, nie w powietrzu), z paskiem
  HP, i światło-ściana w przejściu.
- **Devonia:** idź na dach schodami; pasek HP ma się pojawić dopiero na schodach przed dachem (tam, gdzie zapisałeś miejsce),
  a nie wcześniej.
- **Odpowiedz (tak/nie, osobno dla każdego):** nic się nie dzieje przed triggerem? po triggerze pasek HP z nazwą (`Godfrey,
  First Elden Lord` / `Crucible Knight Devonia`) i boss rusza na Ciebie? (Godfrey) ściana pojawia się w przejściu do windy,
  blokuje windę i znika po jego śmierci? patrzy na Ciebie, nie plecami? walczy ruchami z portu? po zabiciu jest napis
  zwycięstwa, a po odpoczynku bossa nie ma? Czy HP i obrażenia pasują do tej części gry (za łatwy / w sam raz / za mocny)?
- **Powtórka walki:** reset areny (Ctrl+Alt+9) przywraca tych dwóch dopiero po nowej wersji DLL; do tego czasu wczytaj zapis
  sprzed walki.
- **Oddajesz:** odpowiedzi i godzinę testu (log sprawdzi Claude).

## Później (bez pośpiechu)

### 8. Asylum i Stray Demon w zwykłym zestawie testowym
Wersja zaakceptowana u Codexa (kurz 25% / 40%) jest teraz w łańcuchu portów, pliki bit w bit te same. Sprawdzamy tylko,
czy działa razem z resztą bossów.
- **Uruchom:** `dist\mods\bossy_nightreign\launch_test_all.bat`, zapis przed walką z Asylum Demonem w Azylu.
- **Stray Demon** (ten sam Azyl, powrót): nowe AI z kombinacjami, wersja zbudowana z tego, co sprawdzałeś u Codexa.
- **Odpowiedz:** walka wygląda tak jak w wariancie u Codexa (te same ataki, mniej kurzu)? Stray: kombinacje i daleki skok
  się pojawiają, gra się nie wysypuje przy wczytaniu? Coś innego: godzina.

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

### 3. Centipede: czy mackę da się trafić
- **Uruchom:** `GRACZ\uruchom\easy.bat` (bez przeróbek bossów), Demon Ruins.
- **Odpowiedz:** czy w grze bez naszych zmian bossa da się trafić wyciągniętą mackę, zwłaszcza koniec z paszczą?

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
