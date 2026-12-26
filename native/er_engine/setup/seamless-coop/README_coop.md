# Seamless Co-op z ER-Inspired DSR Remake *(eksperymentalnie, od 0.5.9)*

Instrukcja poniżej jest dla Windowsa. Na Linuksie (bez sprawdzonej sesji we dwoje): sekcja „Linux” w README.

Gra we dwoje z tym modem przez **Seamless Co-op dla Dark Souls Remastered** (SC). Mod ani ta paczka nie zawierają plików SC: SC pobierasz osobno. Sprawdzone z SC w wersji **0.0.4**.

> **Uwaga: co-op wymaga Steama w trybie online.** Mod zmienia grę w pamięci, a zwykła rozgrywka z modem powinna być offline (sekcja „WAŻNE” w README). Nie wiemy, jak serwery gry traktują zmienione pliki w sesjach SC. Grasz na własne ryzyko. Ograniczysz je, jeśli grasz tylko ze znajomym, z hasłem sesji, z wyłączonymi najazdami i na osobnych zapisach SC (SC zapisuje postęp w osobnych plikach `.co2`).

## Wymagania

- Oboje macie **to samo wydanie moda** (ta sama wersja, widać ją w oknie), **ten sam preset** i **te same opcje** w oknie moda (`Setup.bat`). Najprościej: oboje Normal bez zmian. Różny zestaw bossów u każdego z Was to różni przeciwnicy na ekranie.
- Oboje macie **tę samą wersję SC** i te same ustawienia skalowania w `ds1sc_settings.ini`.
- Na pierwszą próbę: bez modów ze stron „Mody graficzne” i „Inne mody”.

## Instalacja

1. Rozpakuj mod i uruchom jego **`Setup.bat`** jak zwykle (okno samo szuka Mod Engine 2, Ty wybierasz preset i klikasz „Zapisz”).
2. Pobierz Seamless Co-op dla Dark Souls Remastered (<https://www.nexusmods.com/darksoulsremastered/mods/899>) i rozpakuj go do **osobnego** folderu (nie do folderu moda i nie do katalogu gry). Instalator SC i jego launcher nie są potrzebne.
3. W pliku `SeamlessCoop\ds1sc_settings.ini` wpiszcie oboje **to samo hasło sesji**. Na pierwszą prywatną próbę ustawcie też `allow_invaders = 0` i `serverless_features = 0`.
4. W oknie moda: **Ustawienia → Uruchom co-op** (to samo robi plik `Launch_SeamlessCoop.bat`). Za pierwszym razem wklej ścieżkę do rozpakowanego folderu SC (tego, w którym jest podfolder `SeamlessCoop`). Ścieżka zostaje zapamiętana w `seamless_coop_path.txt`.
5. W grze: najpierw każde z was sprawdza, że postać ma przedmioty SC. Host tworzy sesję przedmiotem **Blessed Eye Orb**, gość dołącza przez **Crystal Eye Orb**.

## Jak to działa

`Launch_SeamlessCoop.bat` przy każdym uruchomieniu tworzy `ER-Inspired_DSR_Remake_coop.toml` z aktualnej konfiguracji `Setup.bat` i dopisuje do niej `ds1sc.dll` (przed biblioteką moda), potem uruchamia grę przez Mod Engine 2. Po zmianie presetu albo opcji i kliknięciu „Zapisz” nic więcej nie trzeba robić.

- Zwykła gra bez co-opu: dotychczasowy `Launch_ER-Inspired_DSR_Remake.bat` (on też sprawdza aktualizacje; launcher co-opu tego nie robi).
- Zmiana folderu SC albo sprawdzenie konfiguracji bez uruchamiania gry, w PowerShell w folderze moda:

~~~powershell
.\Launch_SeamlessCoop.bat -SeamlessCoopPath 'D:\Mody\Seamless Co-op' -ConfigureOnly
~~~

- Jeśli `ds1sc.dll` jest już dodany na stronie „Inne mody”, launcher co-opu odmówi: usuń go stamtąd.
- **Wersja z logiem:** `Launch_SeamlessCoop_with_logs.bat` uruchamia co-op z tą samą biblioteką co `Launch_with_logs.bat`: log `bin\er_engine.log`, **F8** i panel testowy (`Panel=1` w sekcji `[Debug]` pliku `bin\er_engine.ini`, opis w README). Do zgłaszania błędów. Panelu nie używaj, gdy w sesji jest druga osoba: reset areny i latanie przez ściany zmieniają stan gry, o którym druga strona nie wie.

## Znane ograniczenia i co zgłaszać

- To pierwsza wersja: nie sprawdziliśmy jeszcze pełnej rozgrywki we dwoje. Szczególnie ciekawe są: walki z przerobionymi bossami u gościa (pasek HP, druga faza Gwyna, Gwynfrey i ściana światła, zapis pokonania), uniki i skok widziane przez drugą osobę oraz panel testowy używany w trakcie sesji (lepiej go nie używać).
- SC ma własne skalowanie HP i obrażeń wrogów. Nie wiemy jeszcze, jak łączy się z bossami moda.
- Błędy zgłaszaj jak zwykle (sekcja „Zgłaszanie błędów”), z dopiskiem, że to sesja co-op, kto był hostem, i z wersją SC.
