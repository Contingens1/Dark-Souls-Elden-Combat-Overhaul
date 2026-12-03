# Skok w ER: co mówi HKS (c0000.hks, 2026-12-01)

Źródło: `work\er_hks\c0000.dec.lua` (21 089 linii), dekompilacja forkiem nex3/DSLuaDecompiler z `c0000.hks` instalacji ER
(`toolsy\nowe\DSLuaDecompiler-nex3`, uruchomienie: `DOTNET_ROLL_FORWARD=Major dotnet ...\net5.0\DSLuaDecompiler.dll -o <wyjście> <wejście>`;
bez `-o` pisze do `<katalog wejścia>/decompiled/`, a przy ścieżce względnej na `\decompiled\` w korzeniu dysku).
Numery linii dotyczą tego pliku. Dekompilat nie ma śladów błędów (0 trafień `unimplemented`), ale ostrzeżenia dla funkcji 1316.
Wysokość = `env(ESD_ENV_GetFallHeight) / 100` (metry, liczona od początku spadania, jak `f224()` w DSR).

## Wybór lądowania (pytanie 2): ODPOWIEDŹ Z HKS

`GetLandIndex(height, is_jump)` (l. 4653):
- `height > 8` → LAND_HEAVY
- `height > 4` → LAND_MIDDLE
- `is_jump == TRUE` i `height > 0` → LAND_JUMP
- w pozostałych przypadkach LAND_DEFAULT

Inne progi:
- `FallCommonFunction` (spadanie bez skoku, l. 4665): lądowanie z indeksem dopiero od `height > 1.3`; `IsLandDead` (l. 4164): śmierć przy `height > 20` (lub HP ≤ 0); śmierć w powietrzu przy `height >= 60`.
- `DISABLEJUMP_FALLDIST = 20` (l. 18612): przy `height > 20` albo stamina ≤ 0 nie da się skoczyć (l. 15864, 18630).
- Skok (`Jump_Loop_onUpdate`, l. 20324): lądowanie rusza, gdy aktywny jest SpEffect 98 i `env(ESD_ENV_IsTruelyLanding)`; indeks liczony przez `GetLandIndex(height, FALSE)`.

Porównanie z DSR (`c0000.esd`, `f224()`): vanilla 2 / 6 / 12 m (lekkie / średnie / ciężkie), u nas po zmianie 3,5 / 6 / 12. ER: 4 / 8 m (średnie / ciężkie), a lekkie lądowanie ze skoku od > 0 m.

## Lądowanie w bieg / sprint (pytanie 5, część)

W `Jump_Loop_onUpdate` (l. 20415-20457), po lądowaniu:
- `JumpMoveLevel` zależy od zmiennej grafu `MoveSpeedLevel` (stan wejścia w chwili lądowania): `> 1.1` → 2 (sprint), `> 0.6` → 1 (bieg), inaczej 0.
- Tylko gdy `landIndex == 0` (czyli spadek ≤ 4 m) i `JumpAttackForm == 0` (bez ataku z wyskoku). Przy średnim i ciężkim lądowaniu zwykłe lądowanie bez ruchu.
- Wyzerowanie `JumpMoveLevel` przy SpEffectach 503520, 5520, 425, 4101, 4100, 19670.
- 2 → zdarzenie `W_Jump_Land_To_Dash`, 1 → `W_Jump_Land_To_Run` (zapamiętuje `JumpLandMoveDirection`), 0 → `W_Jump_Land_N/F/D` zależnie od rodzaju skoku (PROTO1/2/3).
- `Jump_Land_To_Run_onUpdate` (l. 20549): `act(101, TRUE)`, `MoveSpeedLevelReal = 1`; wyjście do ruchu po `ESD_ENV_DS3IsMoveCancelPossible` (okno z TAE), do uniku / ataków przez `EvasionCommonFunction`. `Jump_Land_To_Dash` (l. 20562): `act(2018)`, `MoveSpeedLevelReal = 2`.
- Czasy przenikania i miejsce startu klipu są w grafie (XML), nie w HKS: do wyciągnięcia skryptem (wątek DS).

## Wybicie i sterowanie w locie (pytania 1, 3, 4): HKS NIE ROZSTRZYGA

- `Jump_N/F/D_onUpdate` (l. 20223-20291) wołają `JumpCommonFunction(0/1/2)` (l. 19637): `act(4002)`, `act(129, TRUE)`; po `Act_Jump()` lub braku SpEffectu 145 przechodzą na `W_Jump_Loop`. `Jump_F` ma `act(2001, 1 + 0,4·|sin(2·JumpAngle)|)` (mnożnik ruchu zależny od kąta). `Jump_*_onDeactivate`: `act(129, FALSE)`.
- Grawitacja, prędkość pionowa i sterowanie w powietrzu nie występują w skrypcie jako liczby. Nazwy `act()` z dekompilatu społeczności ([ividyon/EldenRingHKS](https://github.com/ividyon/EldenRingHKS), `c0000.hks`, odczytane 2026-12-01, lokalna kopia: `work\ref\ividyon_c0000.hks`, poza repo): `act(129)` = `DisallowAdditiveTurning` (bool; w skoku TRUE, czyli zakaz dodatkowego obrotu postaci, NIE grawitacja), `act(4002)` = `AIJumpState` (tylko powiadomienie AI), `act(2001)` = `SetMovementScaleMult` (mnożnik ruchu, w `Jump_F` 1 + 0,4·|sin(2·JumpAngle)|), `act(2018)` = `LockonFixedAngleCancel`, `act(147)` = `SetCanChangeEquipmentOn`, `act(2050)` = `NotifyAIOfBehaviourState`, `act(9101)` = `ResetInputQueue`. Żadna z nich nie ustawia grawitacji ani prędkości w powietrzu. Zostaje klip (root motion, okna TAE) i kod w `eldenring.exe` (analiza Ghidry w toku). `act(101)` w `Jump_Land_To_Run` nie zidentyfikowane (w tym pliku 101 to nazwa `env`, nie `act`).

## Pliki
- `work\er_hks\c0000.hks`: kopia wejścia; `work\er_hks\c0000.dec.lua`: dekompilat.
