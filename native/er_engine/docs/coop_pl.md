Gra we dwoje z tym modem przez **Seamless Co-op dla Dark Souls Remastered** (SC). Mod ani ta paczka nie zawierają plików SC: SC pobierasz osobno. Sprawdzone z SC w wersji **0.0.4**.

> **Uwaga: co-op wymaga Steama w trybie online.** Mod zmienia grę w pamięci, a zwykła rozgrywka z modem powinna być offline (rozdział „Start”). Nie wiemy, jak serwery gry traktują zmienione pliki w sesjach SC. Grasz na własne ryzyko. Ograniczysz je, jeśli grasz tylko ze znajomym, z hasłem sesji, z wyłączonymi najazdami i na osobnych zapisach SC (SC zapisuje postęp w osobnych plikach `.co2`).

## Wymagania

- Oboje macie **to samo wydanie moda** (ta sama wersja, widać ją w oknie), **ten sam preset** i **te same opcje** w oknie moda. Najprościej: oboje Normal bez zmian. Różny zestaw bossów u każdego z Was to różni przeciwnicy na ekranie.
- Oboje macie **tę samą wersję SC** i te same ustawienia skalowania w `ds1sc_settings.ini`.
- Na pierwszą próbę: bez modów ze stron „Mody graficzne” i „Inne mody”.

## Instalacja

1. Ustaw mod jak zwykle: wybierz preset i kliknij „Zapisz”.
2. Pobierz Seamless Co-op dla Dark Souls Remastered (<https://www.nexusmods.com/darksoulsremastered/mods/899>) i rozpakuj go do **osobnego** folderu (nie do folderu moda i nie do katalogu gry). Instalator SC i jego launcher nie są potrzebne.
3. W pliku `SeamlessCoop\ds1sc_settings.ini` wpiszcie oboje **to samo hasło sesji**. Na pierwszą prywatną próbę ustawcie też `allow_invaders = 0` i `serverless_features = 0`.
4. W oknie moda: **Ustawienia → Uruchom co-op**. Za pierwszym razem wskaż rozpakowany folder SC (ten, w którym jest podfolder `SeamlessCoop`).
5. W grze: najpierw każde z was sprawdza, że postać ma przedmioty SC. Host tworzy sesję przedmiotem **Blessed Eye Orb**, gość dołącza przez **Crystal Eye Orb**.

## Dobrze wiedzieć

- Zwykłą grę bez co-opu uruchamia jak zawsze **GRAJ**.
- Po zmianie presetu albo opcji wystarczy „Zapisz”.
- Jeśli `ds1sc.dll` jest dodany na stronie „Inne mody”, usuń go stamtąd.
- **Linux:** start, menu i świat solo działają, sesja we dwoje jest niesprawdzona.
- **Co-op z logiem** (do zgłaszania błędów): `setup\Launch_SeamlessCoop_with_logs.bat`, na Linuksie `--coop --logs` przed `%command%` w Steamie. Panelu testowego nie używaj, gdy w sesji jest druga osoba.
- **Zmiana folderu SC** na Windowsie: usuń plik `custom\seamless_coop_path.txt` i uruchom co-op jeszcze raz.

## Znane ograniczenia i co zgłaszać

- To pierwsza wersja: nie sprawdziliśmy jeszcze pełnej rozgrywki we dwoje. Szczególnie ciekawe są: walki z przerobionymi bossami u gościa (pasek HP, druga faza Gwyna, Gwynfrey i ściana światła, zapis pokonania), uniki i skok widziane przez drugą osobę oraz panel testowy używany w trakcie sesji (lepiej go nie używać).
- SC ma własne skalowanie HP i obrażeń wrogów. Nie wiemy jeszcze, jak łączy się z bossami moda.
- Błędy zgłaszaj jak zwykle (sekcja „Zgłaszanie błędów”), z dopiskiem, że to sesja co-op, kto był hostem, i z wersją SC.
