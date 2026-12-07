# Seamless Co-op dla ER-Inspired DSR Remake

Dodatek do testów na Windows z wydaniem ER-Inspired DSR Remake v0.5.8 i Seamless Co-op dla Dark Souls Remastered v0.0.4. Na obu komputerach użyjcie tego samego wydania moda, tej samej wersji SC, takiego samego presetu, ustawień rozgrywki i skalowania SC. Pierwszą próbę wykonajcie bez dodatkowych modów.

1. Rozpakuj wydanie ER-Inspired DSR Remake. Uruchom jego `Setup.bat`, wskaż folder Mod Engine 2 i zapisz wspólnie wybrany preset. Do próby z Godfreyem wybierz **Normal**.
2. Pobierz i rozpakuj Seamless Co-op osobno. Na obu komputerach wpisz lokalnie to samo hasło sesji do `SeamlessCoop/ds1sc_settings.ini`. Do pierwszej prywatnej próby możecie ustawić `allow_invaders = 0` i `serverless_features = 0` u obu graczy.
3. Skopiuj `Launch_SeamlessCoop.bat` i `Setup-SeamlessCoop.ps1` obok `Setup.bat` w wydaniu moda. Uruchom `Launch_SeamlessCoop.bat` i przy pierwszym starcie wklej ścieżkę do rozpakowanej paczki SC.
4. Najpierw każde z was sprawdza start i przedmioty SC na postaci testowej. Do próby dwuosobowej użyjcie Steam online. Host tworzy sesję przez **Blessed Eye Orb**, a gość dołącza przez **Crystal Eye Orb**.

Dodatek przy każdym uruchomieniu tworzy `ER-Inspired_DSR_Remake_coop.toml` na podstawie bieżącego presetu z `Setup.bat` i dodaje `ds1sc.dll` przed `er_engine.dll`. Zapamiętuje ścieżkę paczki SC w `seamless_coop_path.txt`. Do zmiany ścieżki albo sprawdzenia konfiguracji bez uruchamiania gry użyj z PowerShell polecenia poniżej.

~~~powershell
.\Launch_SeamlessCoop.bat -SeamlessCoopPath 'D:\Mods\Seamless Co-op v0.0.4' -ConfigureOnly
~~~

Zwykły tryb gry uruchamia się przez dotychczasowy launcher wydania. Dodatek korzysta z osobno pobranego SC i nie zawiera żadnych plików SC, gry ani zapisów.
