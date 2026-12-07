# AGENTS.md — ds1-elden-port

**Zakres:** instrukcje w tym pliku obowiązują wyłącznie OpenAI Codex. Claude Code korzysta z `CLAUDE.md`, a Gemini CLI z `gemini/GEMINI.md` i własnej konfiguracji.

## Rola i Git

Claude Code prowadzi projekt, odpowiada za architekturę, integrację z `main`, kompilacje używane przez projekt i wydania. Codex wykonuje przydzielone zadanie od rozpoznania po weryfikację i przekazanie. Obowiązują globalne instrukcje Codexa dotyczące języka, podagentów, modeli lokalnych i kompakcji.

- `ROOT` to `G:\Projekty\workspace\ds1-elden-port`. Dla każdego zadania zmieniającego repozytorium utwórz z `main` gałąź `codex/<zadanie>` i osobny worktree w `C:\Users\nemos\.codex\worktrees\<zadanie>\ds1-elden-port`. Używaj krótkiej nazwy zadania w kebab-case.
- Wersjonowane pliki edytuj i commituj we własnym worktree. Komunikaty commitów pisz po angielsku. Integrację i publikację pozostaw Claude Code.
- Lokalne zasoby projektu czytaj z `ROOT`. Raporty, skrypty pomocnicze, logi, rendery i inne artefakty Codexa zapisuj w `ROOT\codex\<zadanie>\`. Mod testowy umieszczaj w `poc_mod\`, pliki Blendera w `blender\`, a kompilacje w `bin\` pod tym katalogiem. Katalog `gemini\` zawiera materiały robocze Gemini i wcześniejsze handoffy.
- Zapisz przekazanie w `ROOT\codex\<zadanie>\HANDOFF.md`. Podaj gałąź, commity, zakres zmian, wynik weryfikacji, polecenia i kroki odtworzenia testów oraz pozostałe ograniczenia. Zostaw worktree do przeglądu i integracji.

## Gdzie szukać

- Stan projektu znajdziesz w `docs\PLAN_PROJEKTU.md`. Zacznij od nagłówków `##` i czytaj potrzebne sekcje. Bieżące testy są w `docs\TESTY.md` w sekcji `TERAZ`, szczegóły w `docs\TESTY_TECH.md`, zakończone testy w `docs\TESTY_HISTORIA.md`.
- Uzasadnienia wcześniejszych decyzji sprawdzaj w `ROOT\docs\nieoficjalne\DZIENNIK_WNIOSKOW.md`. Duże pliki, w tym `docs\er_anim_a000.md`, przeszukuj po konkretnych frazach. Do `docs\archive\` sięgaj na życzenie.
- Numery animacji: gracz rozpoznaje ruchy z wyglądu, nie z numerów. Przy każdym numerze animacji sprawdź `ROOT\docs\ANIM_MAPY_INDEKS.md` (indeks `docs\*_anim_map.md`) i opisz ruch po polsku zwykłymi słowami; gdy brakuje mapy lub wpisu, powiedz to wprost (mapy powstały z danych i nazw modelem, bez oglądania; domysły oznaczaj).
- Źródła DLL są w `native\er_engine\`, narzędzia w `tools\`, analizy w `analysis\`. Lokalne dane są w `ROOT\data\`, narzędzia filtrujące logi w `ROOT\work\log_tools\`, a materiały dla gracza w `ROOT\GRACZ\`. Archiwum poza repozytorium jest w `G:\Projekty\archiwum\ds1-elden-port\`.
- Dodatkowe narzędzia są w `G:\Projekty\workspace\toolsy\`, obok `ROOT`. Szukaj tam m.in. Ghidry (`ghidra_12.2_PUBLIC\`), Nuxe (`Nuxe.1.2.1\`), UXM (`UXM 2.4\`), Smithbox, WitchyBND i soulstruct-havok. Kopie biblioteki SoulsFormats są m.in. w `DSAS_4.9.9_HOTFIX_b\`.
- Log gry jest w `ROOT\dist\mods\c0000_er_engine\bin\er_engine.log`. Znajdź sesję po wierszu `config:`, policz dopasowania i odczytaj ograniczony wycinek. Launcher projektu jest w `ROOT\dist\mods\bossy_nightreign\launch_test_all.bat`.

## Kod, kompilacje i dane gry

- Katalog `F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\` jest tylko do odczytu. Zmiany uruchamiaj przez Mod Engine 2 w katalogu własnego moda testowego. Główny `ROOT\dist\` jest dla Codexa źródłem do odczytu.
- `native\er_engine\build.bat <katalog-wyjściowy>` kompiluje wariant deweloperski z `/DER_DIAG=1`. Zamykanie gry skoordynuj z graczem, jeśli wymaga tego test lub kompilacja. Wydanie używa `build_release.ps1` i `/DER_DIAG=0`, a tester DLL używa `/DER_DIAG=2`. Przy zmianie DLL uwzględnij wszystkie trzy warianty.
- Używaj SoulsFormats przez `tools\sfbridge.py` do TAE, ESD, BND, DCX i parametrów oraz soulstruct-havok do HKX. W razie potrzeby narzędzi pisz skrypty w plikach `.py`. Ghidra headless uruchamiaj z `JAVA_TOOL_OPTIONS=-Duser.name=nemos` i `-readOnly`.
- Przed poprawką ustal przyczynę na podstawie kodu, pomiaru lub logu i zaplanuj test, który ją izoluje. Wartości odwzorowujące Elden Ring opieraj na nagraniu, danych lub pomiarze. Jawnie oznacz szacunki.
- Przy testowaniu konkretnego ataku bossa przygotuj lokalny wariant AI, który w walce powtarza ten jeden ruch. Przy porównaniu A/B użyj tego samego testowego AI w obu wariantach. Nazwij opcje wyglądem ruchu.
- Przed ryzykowną zmianą przygotuj kopię roboczą we własnym katalogu zadania. W Blenderze uzgodnij edycję sceny z graczem i zachowaj kopię przed eksportem. Blender MCP działa pod `127.0.0.1:9876`.
- Sekrety i ich lokalne pliki pozostaw poza odczytem i repozytorium. Pliki gry, gotowe binaria i logi trzymaj poza commitami. Zdekompilowane skrypty gry i wyniki Ghidry pozostają poza materiałami dla modeli zewnętrznych. Lokalne modele obsługuj zgodnie z globalnymi instrukcjami i `G:\tools\llama.cpp\JAK_UZYWAC.md`.

## Współdzielone pliki i porty przeciwników

- Mod Engine 2 wybiera cały plik z pierwszego pasującego katalogu moda. Dotyczy to m.in. `GameParam.parambnd.dcx`, mapowych `*.luabnd.dcx`, `*.emevd.dcx`, `*.msb`, `FRPG_SfxBnd_*.ffxbnd.dcx` oraz współdzielonych archiwów animacji, TAE i banków dźwięku.
- Każdą zmianę dostarczaj jako skrypt z `--in` i `--out`, który modyfikuje wyłącznie wpisy swojego zadania. Ponowne uruchomienie na własnym wyniku ma być bezpieczne. Konflikt ID lub nazwy ma kończyć się błędem.
- Bazą jest plik używany przez konfigurację testową, np. z `ROOT\dist\mods\c0000_er_engine\files\`, `ROOT\dist\mods\bossy_nightreign\files_*\` lub katalogu `files_porty\`. Zasoby używane przez inny pakiet klonuj pod własnym ID. Pozycje spawnu ustala gracz.
- Skrypty portu umieszczaj w `tools\porty\<przeciwnik>\` i dodaj krok w `tools\porty\build_porty_all.py`. To łańcuch wydania: buduje `files_porty`, który wchodzi do paczki (`build_release.ps1` sprawdza liczbę jego plików). Krok w `scal_wszystko.py run` nie trafia ani do gry, ani do paczki. W handoffie podaj nowe pliki `files_porty` i dokładne wejścia kroku. Dostępność ID sprawdzaj przez `python -B tools\porty\scal_wszystko.py check` i aktualne handoffy. Wynik powinien być wolny od blokujących kolizji i ostrzeżeń wprowadzonych przez zadanie.
- Jeżeli zadanie zmienia współdzielone pliki, dodaj w handoffie sekcję `Shared files touched`. Dla każdego pliku podaj ścieżkę bazy, skrypt i komendę, zajęte ID, krok scalania i skutki wspólnego ładowania z innym pakietem.
