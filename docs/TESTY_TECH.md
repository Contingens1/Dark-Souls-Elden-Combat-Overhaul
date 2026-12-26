# Testy: notatki techniczne

Dla Claude i do wglądu. **To nie jest lista zadań:** co gracz ma zrobić, jest tylko w [TESTY.md](TESTY.md).
Tu: tło, oczekiwane wpisy logu, strojenie. Nowe notatki dopisywać pod numerem testu z `TESTY.md`.

## 50. Przejście we dwoje na 0.7.2 (2026-12-26)
- Log testera: `bin\er_engine_diag.dll` z paczki (`ER_DIAG=2`), sonda lotu jak w punkcie 9 (`air own`, `air other`, `air own near`), więc `GRACZ\coop_sonda` nie jest potrzebna. Czytać log obu osób z tej samej sesji.
- Z samego kodu wiadomo o dwóch ryzykach u gościa (bez objawu): druga faza bossa nie sprawdza, kto jest hostem (`BossPhaseTick`), a ograniczenie prędkości spadania zmienia się dla całej gry (`SetFallClamp`).
- Pomiar przełączników: `work\analizy\launcher\przelaczniki*.py`; przejazd po bossach: `work\log_tools\bossy_przejazd.py` (`OUT_DIR`, warstwa `abyss_lab` dla Four Kings bez pierścienia).

## Wspólny start wersji 0.7 (2026-12-26)
- `GRACZ\uruchom\wersja_07_test.bat`: rozpakowana paczka 0.7.0 (`dist\mods\wydanie07_proba`), konfiguracja `wersja_07_test.toml`, deweloperska DLL i log w `dist\mods\wersja_07_test\bin` (źródła jak `main`; klawisz `9` czyści też 11010880, 11010867, 11410889).
- `work\analizy\wydanie07\test_paczki.py` kasuje i odtwarza `wydanie07_proba`; po nim trzeba odtworzyć `wersja_07_test.toml`.

## 41-43. Kaiden, Devonia, ognisko przed Bed of Chaos (2026-12-25, W-170)
- Paczka `dist\mods\kaiden_proba` (na `wszystko_proba`), DLL i log z `wszystko_proba\bin`.
- Kaiden: numer `1010450`, `think` c4050, (-34; -34,1; -65,5), 770 HP. Druga wersja miejsca: `move_kaiden.py --spot parish`. Strojenie: `apply_balans.py --only c4050`.
- Devonia: ściany `1500262` / `1500265` (z 299,75), miejsca w `porty_m15.py`, `walls`.
- Ognisko: obiekt `1411965`, postać `1410965`, flaga `11410952`, rozmowa `141005`, (421,4; -359,1; 359,6). Po dalekim teleporcie panelem `E` nie działa przy żadnym ognisku: najpierw odpocząć obok miejsca wczytania.

## 44. Pinwheel, próba (2026-12-25)
- `dist\mods\pinwheel_proba`, `tools\pinwheel_tempo.py`; tempo przez `ER_ENEMY_TEMPO` (332000 i 332001 = 1.35), tylko w wersji deweloperskiej DLL. Pomiar: `work\analizy\pinwheel\test.sh`, `licz.py`; wynik w `PROPOZYCJE_BOSSOWIE_2026-12-26.md`.

## 33. Bossowie: fale i tempo (2026-12-24, W-139, W-140)
- Paczka `dist\mods\bossy_proba`, budowa `work\analizy\aoe\bossy_proba.py`: 9 wierszy `Bullet` (bez Artoriasa, decyzja gracza 24.12), AI `236001` i `527100` w `m15_01_00_00.luabnd`, tempo ze zmiennej `ER_ENEMY_TEMPO` w `.bat` (tylko DLL deweloperska, `enemy_tempo.h`).
- W logu: `config: ER_ENEMY_TEMPO=...` i po jednym wierszu `enemy tempo: think ID ... x1.15` na bossa.
- Strojenie: `RING` (zasięg, prędkość fali), `DOME` (kopuła ognia i pierścień pocisków o tej samej prędkości), `BLAST` (czas wybuchu), `TEMPO`, `AI` w `bossy_proba.py`, potem uruchomić skrypt przy zamkniętej grze.
- Fale (W-166, zasada gracza z 25.12): Quelaag, Stray, Four Kings, Smough i wielki Ornstein mają jedną prędkość i grubość, `WAVE_V` 12 m/s i `WAVE_R` 1,0 m w `bossy_proba.py`; strojenie najpierw w `fala_model.py` (okienka przewrotu do bossa / w bok / od bossa), potem w grze `unik_do.py`. `RING_N` = 20 piorunów, promień 1,2 m. Wersja `bossy_proba_b` (krótki błysk) odrzucona 25.12, folder zostaje.
- Ceaseless (W-141): `chr\c5250.anibnd.dcx`, skrócone okna ciosów 3024 / 3025 / 13022 / 13023 i 13010 / 13025 (`CLIPS` w `bossy_proba.py`); 13012, 13013, 13027, 13028 nie zmierzone i bez zmian.
- Nito i Seath (W-167, ta sama zasada): prędkość zostaje z obrazu (13 i 14 m/s), grubość 1,25 m (`SPLIT`) i 1,3 m (`GROW`), start później o przyrost grubości (`TAE_SHIFT`). Stojące kryształy Seatha (pocisk 52911, 6 s) ranią dalej jak w zwykłej grze (decyzja gracza 25.12).
- Bez zmian zostają: kałuże Quelaag, długie zamachy Łoża Chaosu.

## 32. Własne ognisko (2026-12-23, W-138)
- Nowe ognisko `1011967` w m10_01 (`o0200_0008`, `c1000_0009`, punkt odrodzenia `1012967`, flaga `11010968`, rozmowa `100103`) w osobnym folderze `dist\mods\ognisko_proba`; zwykła paczka nietknięta.
- Test własny: rozpalenie, odpoczynek, powrót, śmierć, restart gry i wczytanie zapisu bez tego ogniska. Nie sprawdzone: co-op, NG+, wyższy stopień rozpalenia.

## 31. Przewrót przy namierzeniu jak w ER (2026-12-23, W-137)
- Log: `omniroll: direction N, stick X deg from the target, facing Y deg off it` (0 przód, 1 tył, 2 lewo, 3 prawo; |Y| najwyżej 65), po przewrocie `face target reached`. `L7 anim=700` w logu to jeszcze prośba gry, podmiana na 701-703 jest po tej linii.
- Test własny: `work\log_tools\roll_dir_cases.py [OUT.jpg] S A+h SA+h S+s ...` (kierunek lotu, odległość, zwrot co 0,1 s, zdjęcia). Lekki, średni i ciężki sprawdzone; za ciężka postać (730) nie.
- Prędkość końcowego zwrotu: 360°/s (skrypt ER, gdy przewrót szedł ponad 90° od celu), inaczej 240 (zdarzenie 224 ciężkich przewrotów ER; dla lekkich i średnich ER bierze domyślną, nieznaną). W praktyce kończy go sama gra w 0,1-0,2 s.

## 30. Blok tarczą w biegu i sprincie (2026-12-23)
- `tools\upper_root_upright.py` zmienia `c0000_a00_lo`, `c0000_a0x`, `c0000_a1x` (135 klipów `050x`, `055x`, `056x`, `0510`, `0760`, `0770`): pochylenie z `Upper_Root` na `Spine`. DLL bez zmian.
- W sprincie z tarczą tułów 36° (było 72°), w biegu 14° (było 31°), jak w oryginalnych klipach. Chód bez zmian (nadmiar 5-17° zostaje).
- Cofnięcie: przywrócić te trzy pliki z `work\snapshots\PRZED_blok_sprint_2026-12-23`.

## 28. Zawieszenie przy namierzeniu (2026-12-23)
- `[Fixes] LockTurnLoop=1` (0 = zachowanie gry). Log: `lock turn loop: turn clip cut by movement, no new one` = pętla przerwana (ok. 4 na minutę losowej gry); `HANG probe: frozen` nie powinno się pojawić.
- Zostaje: do ok. 0,35 s postoju, gdy kierunek zostaje wciśnięty w chwili startu klipu obrotu (okno przerwania z TAE gry).
- Do rozważenia po teście: `[Roll] LockOnRollFaceTarget=0` (zwrot 720°/s po przewrocie był obejściem tego samego błędu; z nową poprawką pętli nie ma także bez niego, zostaje krótki postój).

## 27. Kaiden: parowanie, riposta, cios w plecy (2026-12-23)
- Od 23.12 w łańcuchu portów (gałąź `wip/kaiden-pary`): klipy, okna i odzyskanie kontroli w `build_kaiden_stage.py`, wiersze ThrowParam w `apply_kaiden_gameparam.py`; `files_porty` ma je już wdrożone.
- W logu: PlayAnim `a3=2100` (sparowany), `2510` / `2511` (riposta / śmierć), `2500` / `2501` (cios w plecy / śmierć). Automat: `work\log_tools\auto_parry.py`.
- Bez próby w grze: ataki 3005, 3008, 3010; Hornet Ring (wiersze 114050, 124050).

## 26. Skok na schody, ataki z wyskoku, przewrót po lądowaniu (2026-12-23)
- Tło: W-126, W-127, W-128 (gałąź `wip/ladowanie`, `6fdeef1`, `3fbfbb8`). Przełączniki w `er_engine.ini`: `[Jump] GroundFollow`, `LandInputQueue`
  (wersja dev czyta je przy każdym skoku, bez restartu).
- W logu: `jump ground follow: 1, land input queue: 1`; `jump attack landing: roll pressed at N ms of the clip, waits`, potem `comes out at N ms`
  (topór 1200, katana 900, pałka 1033); przy toporze `landing 323702 started` w chwili przyziemienia. Brak `pressed` = klawisz przed `landInputMs`.
- Test własny: R1 i R2 jedną ręką we wszystkich 15 grupach broni (`work\log_tools\weapon_sweep.py`), oburącz tylko grupa 32 (R1).
- Za ciężka broń (× na ikonie): żądanie GG3030 / GG4030, atak i lądowanie z ER, obrażenia śladowe z samej gry (kamienny topór 2 jedną ręką, 196 oburącz).
- Znane braki: bicze (grupa 43) nie rozwijają się w skoku, bo model bicza nie ma animacji dla numerów ER.
- Przyziemienie w trakcie ciosu: zawsze lądowanie xx1 (z ciosem). W logu `air blow: hooks ... MH_OK / MH_OK`, potem `swing hit` albo `landing hit`,
  `landing blow at N ms (row, part), targets already hit K`. Obrażenia takie jak na ziemi, nigdy 0 z bliska ani podwójne. Kosa Życia lekkim z 1,7 m może przejść ostrzem za celem.

## 25. Przeskok stóp: same skoki (2026-12-19, zastępuje 1zh)
- Tło: W-111 (`work\analizy\przeskok_nog\reports\przyczyna_1zh.md`). Analiza: `jumps_1zh.py`, `f8_context_1zh.py` (ten folder) na nowej sesji.
- Odczyt: płaskie skoki bez F8 → wariant C (1550 z DSR, pętla ER pod nowym ID tylko po skoku DLL); F8 tylko przy skokach z miejsca →
  otwarty punkt 901; F8 przy skokach z półki → B zawężone do ścieżki skoku; F8 przy wszystkich → przyczyna skoków gdzie indziej.

## 24. Teleport w trakcie walki (2026-12-19)
- Sprawdza W-110 (commit `6ae50c6`). W logu: brak `read failed` / crasha po `bonfire warp`; `stamina: out of combat - sprint free` po wczytaniu.

## 9. Zawis w co-opie: sonda lotu (2026-12-19)
- Plik testera `GRACZ\coop_sonda\er_engine_diag.dll` (DIAG=2) = kod z main po 0.5.10 (19.12) + sonda lotu (`native\er_engine\air_probe.h`).
- Linie logu: `air own|other: start (jump|left the ground)`, potem `air own|other +ms: gnd ... | pos ...` co klatkę do 0,7 s na ziemi;
  przy pierwszej klatce na ziemi `air own near: N within 6 m at x y z: list <chr> dx dy dz; player <chr> dx dy dz age ms;`.
  `list` = postacie z listy wrogów i NPC (świeży odczyt), `players N:` = lista graczy `WorldChrMan+0x38/+0x40` (świeży odczyt,
  w grze jeszcze nie oglądana), `player` = kopia pozycji innego gracza z jego ostatniego `PlayAnim` (`age` = jej wiek).
- Koniec każdej linii klatki: `on <wsk> <tag> p<n>` = `PosData+0x1E8` (właściciel ciała pod stopami, tylko mapa / obiekt; postać
  zostawia 0), `+0x1D8`, `+0x6D` (0 = test podłoża promieniem, inaczej kontakty kapsuły). Zawis z `gnd 1` i `on 0000000000000000`
  przy `p` ≠ 0 wskazuje na postać pod stopami; `on` taki sam jak na zwykłych schodach = ciało mapy (kolizja, której nie ma w plikach).
- Analiza: `work\log_tools\phantom_floor.py m15_01_00_00 <log>` (gdzie stał bez podłogi), `air_probe_sum.py <log>`, potem linie `near` z tych chwil.
  Zawis z `player` w ok. 1 m w poziomie i ok. 1,8 m niżej = kapsuła drugiego gracza; pusto = ciało spoza postaci (W-109).

## 14. Firesage w łańcuchu portów (wgrane 2026-12-13)
- `tools\porty\c3910\apply_c3910.py`; wejścia: eksport `gemini\firesage-remo-v5` (wariant `bogaty`) i baza S27. `files_porty` = 66 plików.
- Zdarzenie 11415342: scena 140199, flaga 11410099 (obejrzana albo pominięta), obiekty 1411420-1411471 wyłączane zaraz po scenie i przy każdym wczytaniu. NPC 391010, encja 1410400.
- Powrót: `work\snapshots\PRZED_PORTY_M15_2026-12-13_213029\files_porty` (60 plików, bez Firesage'a).
- Gdy scena się nie uruchamia: najpierw sprawdzić, czy zapis nie ma już flagi 11410099.

## 1fs. Firesage: zestaw maga (zaliczony 2026-12-13)
- Paczka `gemini\c3910_port\poc_mod`, skrypty `_strata\scripts\firesage_mage\`. Ataki TAE: 3000 kula, 3001 fala, 3002 erupcja
  (3009 szersza, HP <= 60%), 3003 deszcz (HP <= 60%, pierwszy po 12 s), 3004 odskok, 3005 wybuch z dłoni, 3006 + 3008 zamach, 3007 ciężki.
- Strojenie: czasy, obrażenia i promienie w `mage_package.py` (`ATTACKS`, `ATKS`, `BULLETS`), zasięgi i przerwy w `391000_battle.lua`.
- **Zaliczony stan:** `work\snapshots\firesage_poc_mod_S19_STABLE_2026-12-13` (pliki, skrypty, klipy). Nie ma go w łańcuchu portów.
- Powrót: `work\snapshots\firesage_poc_mod_S17_2026-12-13` (runda 2, ze skryptami), `..._S15_przed_magiem_2026-12-13` (przed magiem).
- Runda 4 (S19): erupcja = pierścień 20 / 24 pocisków `391024/25` (10 m/s, promień 0,7), obraz `391021/23` startuje w tej samej chwili; `3005` w 1,20 s.
  Powrót: `work\snapshots\firesage_poc_mod_S18_2026-12-13`. W logu po `Ctrl+Alt+H` ma być `attack hitboxes ON`.
- Runda 3 (S18): erupcja rani 0,25 s (osobny pocisk `391024/25`, judge 123/124), `3005` strzela w 1,30 s; unik średni = `a00_710` JT8 0,433 s.

## Opisy testów czekających (6, 1zc, 1za, 1zb, 1y, 1z, 1s, L, Gwyn, Centipede, Linux)

11. **Skok przy namierzeniu (13.12).** Klipy 906 / 907 / 908 (tył / lewo / prawo, ER 202021-023) i lądowania 916 / 917 /
918 (ER 202116-118) z `tools\add_jump_dirs.py`; `[Jump] LockOnDirections`. Reguły z ER: `ExecJump` (progi 45 / 100 stopni,
obrót o resztę kąta), JT7 i TAE 224 klipów. W logu: `lock-on jump: direction N, stick … deg from the facing, turned by …
deg; stick frame check … deg`. „Check” to różnica między kierunkiem gałki z gry a liczonym od celu; ma być mała (do ok. 10
stopni). Duża albo odwrócony znak = zła oś `g_axis` w `LockedStickYaw` (wpływa na lądowania i dryf skoku z miejsca).
Lądowanie: `land-to-run: 916/917/918 from …`. Skok z miejsca ma tylko neutralny klip ER (202000), kierunkowy jest
sam dryf. Cofnięcie: `LockOnDirections=0` albo `work\snapshots\przed_skoki_i_devonia_2026-12-13\`.

10d. **Wstrząs Tygla (11.12), dla testerów wydania.** Spec `MIRACLE` w `tools\porty\porty_m15.py`, kroki
`apply_cud.py`. Magic / Goods 5920 (typ ruchu 16: a00 6215/6315, rzut TAE 64 w 6415/6515 przy 0,73 s), Bullet 12900,
AtkParam_Pc 592000, lot 5920, flaga 11500881, FFX 200000201 i 20096 (sfxVariationId 96), ikona `EquIcon_3073`.
Niesprawdzone: `FollowType 2` jako pozycja fali (przy fali w złym miejscu: carrier na wzór Bullet 6400), dźwięk
SoundID 8000, wielkość poświaty (`cast_scale`), balans (liczby projektowe, nie z ER). Przy wyłączonych bossach w
wydaniu cud działa bez efektów (CommonEffects jest w module bossów).

10c. **Pierścień Tygla (11.12).** Spec `RING` w `tools\porty\porty_m15.py`, kroki `apply_ring.py`. Akcesorium 151,
SpEffect 2400 (+60 / −5, ikona HUD 5025) i 2401 (−20, nakładany zdarzeniem 8750 w `common.emevd`, gdy są 2400 i 2090),
lot 5810, flaga otrzymania 11200881, ikona `EquIcon_4044`. Z oboma: +100 = zdarzenie nie działa albo ekran nie liczy
efektu ze zdarzenia (sprawdzić zachwianiem w walce); +40 = silnik sam nie sumuje efektów o stateInfo 155 i zdarzenie
trzeba przerobić.

10b. **Ordovis c5810 w Darkroot (11.12).** Wpis `c5810` w `tools\porty\porty_m15.py` (m12_00, (212,99, −10,17, −61,47),
rot 179,85°, kolizja `h0041B0` z `probe_kolizja_pod.py`, entity 1200880, zdarzenie / flaga 11200880). Zdarzenie
`field_enemy` w `apply_portevent.py`: skip gdy flaga OFF / wyłącz + śmierć bez dusz / koniec, potem IF dead → flaga.
Bez obszaru startu, bez paska, AI od początku. GameParam: `apply_balans.py` daje spEffectID4 7011 (sąsiedzi w 23–34 m
i cała grupa do Sifa, `work\analizy\ordovis_scalenie\scaling_groups.py`); hp 520, dusze 2000, poise 280 z wiersza Gemini.
Wiersze Ordovisa (50) dochodzą przez `build_ordovis.py` na GameParam / CommonEffects łańcucha; poza GameParam każdy
dotychczasowy plik `files_porty` bajt w bajt jak przed zmianą, w GameParam nie zmienił się żaden istniejący wiersz
(`diff_gameparam.py`). Reset panelu (Ctrl+Alt+9) czyści też 11200880 (`debug_panel.h`). Cofnięcie:
`work\snapshots\PRZED_PORTY_M15_2026-12-11_152715\files_porty`. W logu: brak osobnej sondy Ordovisa.

10. **Porty Godfrey / Devonia po scaleniu (11.12, `main` `78c5f21`).** `files_porty` wgrane 11.12 14:09 (10 plików:
anibnd `c4720` / `c5800`, emevd `m15_01`, msb `m15_00`, GameParam, luabnd `m15_00` / `m15_01`, CommonEffects ffxbnd,
fsb obu bossów). Offline: AI, mapa i zdarzenia identyczne z testowaną paczką `porty-ai`, efekty i dźwięk z paczką
`files_3b`; `verify_porty_all.py` daje tylko znany FAIL luabnd Kaidena. Hitbox topora i dźwięk gracz potwierdził w
osobnych testach. Cofnięcie: `work\snapshots\PRZED_PORTY_M15_2026-12-11_140912\files_porty`.

1zk. **Sonda lokomocji (10.12, DLL dev, `LocoProbeTick`).** Co klatkę czyta `mc = ChrCtrl+0x1A8`: `+0x160` (włączony),
`+0x140` (klasa: 0 marsz, 1 bieg, -1 brak), `+0x13C` (kierunek), `+0x28C` (rampa skali gałki), `+0x1B8` (rampa
sprintu) oraz `exe+0x1C7966C` (czas rampy, raz przy zmianie). Log: `loco probe: stick scale ramp time ...`, `loco: on
X class X dir X stick scale X sprint ramp X | stick X speed X m/s [RESET] (+N ms)`: linia przy każdej zmianie on /
klasy / resecie rampy, co klatkę przez 1,2 s po włączeniu albo resecie. Teza (W-89) potwierdzona, jeśli: w locie
`on 0` (albo reset przy przyziemieniu), po przyziemieniu `stick scale` rośnie od 0 przez ~0,4 s z `class 0`, potem
`class 1`, a sprint ramp od 0. Porównać z przewrotem (ten sam reset?). Przy 905 `sprint ramp` jest zapisywany przez
DLL (`LandRunSprintRamp(true)`).

1zj. **Koniec klipu lądowania (10.12).** Ten sam launcher: runda 1 = 0 / 0 / 200 (zwykłe od 1zi), runda 2 = 0 / 0 /
-1000 (od 10.12 wieczorem czytane ze znakiem; wcześniej `GetPrivateProfileIntA` dawał 4294966,5 s, log
`blend in 0.35 out 4294966.50 s` = runda 3 z 1zi nieważna). Analiza: `work\log_tools\land_speed.py <log> <od> <do>`
(prędkość xz krok po kroku od -150 do +1300 ms wokół startu 904 / 905, znaczniki END / F8 / wall). Oczekiwane przy
działającym końcu: w rundzie 2 po `END@500` prędkość schodzi do lokomocji (~6,06) zamiast rosnąć do 6,9, brak 2,42 ok.
+1047 ms. Wzorzec ER: `work\analizy\ladowanie\er_land_speed.py`.

1zi. **Lądowanie po skoku (10.12).** Launcher `GRACZ\uruchom\test_ladowanie.ps1` ustawia w `[Jump]` (`LandRunRootHold`,
`LandDropBridge`, `LandRunBlendOut`): runda 1 = 0 / 1 / 200, runda 2 = 0 / 0 / 200, runda 3 = 0 / 0 / -1000 (koniec
warstw 7/23 z `a6 = -1.0f`, jak żądania samej gry), po grze 350 / 1 / 200. Wspólne: `LandSmoothRate=0`, klipy 904 / 905
przycięte w `tools\add_land_anims.py` (start 0,367 s, `LandRunStart` / `LandDashStart` = 0), filtr postaci w
`PlayAnimDetour`, `JumpWallDescent` wyłączony po przyziemieniu profilu. Log: `land-to-run: 905 from 0.00 s`; ślizg
z pominiętego początku widać w `fiz +` jako prędkość xz > 8 m/s w pierwszych ~100 ms po starcie 904 / 905 (przed
przycięciem do 51 m/s); dołek przy końcu klipu: 2 kroki ~2,4 m/s ok. 1,0 s po starcie 905 (klip trwa teraz 1,00 s).
Fałszywa ściana: `jump wall: wall at` w tej samej ms co `ladowanie wykryte ... fall held` znika; zamiast tego może być
`jump wall: off at the touchdown`. Filtr: w sesjach z wrogami `jump air mode: off (anim X after N ms)` tylko po
animacjach z dopiskiem `(gracz)`.

6. **Kto kasuje flagę ruchu (DLL dev, sonda `InstallMoveClearProbe`, W-70).** Hook na `exe+0x38A5E0`
(`FUN_14038a5e0`, `AND [ActionCtrl+0x1DC],0xffcfefff`), tylko `ER_DIAG=1`, tylko odczyt. Gdy kasuje bit 0x100000
gracza, log: `move clear: FUN_14038a5e0 ActionCtrl+0x1DC X -> Y (main anim, hit anim, stack exe+RVA...)`. Przy
starcie: `move clear probe: hook @0x38A5E0: MH_OK`. Analiza: dla każdego `move flag: ... 00100000 -> 00000000`
w oknie zawieszenia (344–360 ms po końcu animacji) wziąć najbliższy wcześniejszy `move clear` i jego stos. Pierwsza
ramka exe = adres powrotu: `387212` (z `FUN_1403871e0`) albo `3886AE` (reset animacji `FUN_140388670`); dalsze ramki wskażą jedną z 6 funkcji
wołających `FUN_14037a490` (`39f3f0`, `39c400`, `39c850`, `39fcc0` obrót w miejscu, `3a0440`, `3a0900`).
Zwykłe ataki też wołają reset (`3886AE`), więc wpisów będzie dużo; liczy się ścieżka przy zawieszeniach.

1ze. **Powtórka masek (10.12, W-85).** `work\log_tools\mask_sessions.py <log> <od> <do>` liczy na sesję (linia `config:
[Debug] JumpOffMask=N`; runda 1 nie ma tej linii, runda 3 ma `[Original] ... Jump=1`) zejścia (`NOWA animacja 1550
warstwa 8`), skoki i znaczniki F8. Oczekiwane: 5 zejść na rundę. Jeśli przeskok jest w rundach 2 lub 3, maski nic nie
rozstrzygają i przyczyny trzeba szukać poza kodem skoku (sonda warstw animacji per klatka po 1550). Jeśli w rundzie 1 jest
zawsze, a w 2 i 3 nigdy, szukać kodu poza grupami (raport W-85, „Niesprawdzone”).

1zd. **Wynik 1zc (07.12, gracz):** przeskoku nie ma tylko przy 7; przy 1, 2 i 4 jest. Więc przeskok robi więcej niż
jedna grupa (każda z dwóch zostawionych wystarcza) albo ich połączenie. 1zd: maski 3 (włączona tylko grupa 4), 5
(tylko 2), 6 (tylko 1) pokażą, które grupy same z siebie dają przeskok. Jeśli żadna, to przeskok wymaga połączenia
dwóch grup.

1zc. **Przeskok nóg: `[Debug] JumpOffMask` (DLL dev, W-62).** Maska wyłącza przy `Jump=0` części tego, co wyłącza
`[Original] Jump=1`:
- **1:** tiki `GroundSpeedSample`, `AirControlTick`, `AirMomentumTick`, `LandRunTick`, `AirAttackTick` i
  `CancelLandingRollIfIdle`;
- **2:** gałęzie hooka PlayAnim: `LandRunOnPlayAnim`, `AirAttackSubstitute`, zamiana 900 na 901/902,
  `AirControlOnPlayAnim` i `AirAttackAfterPlayAnim`;
- **4:** brak hooków ChrVel i trybu lotu.

Wariant 7 to kontrola: powinien dać to samo co 1z (bez przeskoku). Jeśli przeskok jest przy 7, maska czegoś nie
obejmuje (wejście skoku `InjectStandingJump` / `AirAttackBuffer` jest poza maską; pliki gry są te same). Log
startu: `config: [Debug] JumpOffMask=N (off: ...)`. Klucz działa tylko w buildzie `ER_DIAG=1`.

1za. **Przyziemienie w oknie lotu (DLL dev 06.12 19:51, W-61).**
- **Przyczyna 1y:** w trybie lotu proxy stoi ok. 5 cm nad ziemią (otulina), a wykrycie lądowania w `AirControlTick`
  wymagało wysokości ≤ start + 0,05 m, więc łapało przypadkiem (skok o 146563 ms tak, o 147047 ms nie).
- **Zmiana:** `JumpProfileVy` porównuje zadaną prędkość pionową z wykonanym ruchem. Gdy przez 2 kroki postać ruszy
  się o mniej niż 20% zadanej (przy |vy| > 1 m/s), to:
  - przy wznoszeniu jest to sufit (ogon od razu);
  - przy opadaniu jest to przyziemienie: profil oddaje pion grze, a `JumpLandedInAir` (wspólne z `AirControlTick`)
    ustawia `g_jumpLanded`, więc klip kończy `CancelLandingRollIfIdle` jak przy skoku o 146563 ms.
- **Log:**
  - `jump profile: ceiling (rise held) at +N ms` (sufit);
  - `ladowanie wykryte po N ms (..., jump profile: fall held)` (przyziemienie);
  - w podsumowaniu `touchdown held at +N ms` albo `touchdown by the game`.
- **Ryzyko:** fałszywe przyziemienie przy ścianie, która podeprze postać w opadaniu. Wtedy klip kończy się w
  powietrzu i dalej spada gra z grawitacją `AirMomentumTick`, bez wiszenia.

1zb. **Przeskok nóg, bisekcja A (W-60).** Wariant `tools\ini_variant.py` (kopia `er_engine.ini.przed_wariantem`):
`LandStartTime`, `LandBlend`, `LandSpeedCap`, `LandToRun`, `LandDropBridge`, `LandSmoothRate`, `LandKeepOnGameEnd` i
`FallSpeedFromGround` mają 0, a `LandEndBlend` ma -1.
- **Przeskoku brak:** dzielić tę grupę na pół (B: `LandToRun` i `LandDropBridge` z `LandSmoothRate`; C: reszta).
- **Przeskok jest:** zostaje kod bez klucza (`GroundSpeedSample`, `AirControlTick`, `AirMomentumTick` przy zejściu bez
  skoku, `g_lsFloor`), czyli izolowany rollback DLL ze starego commita.
- **Log:** sprawdzić `config:` z wartościami wariantu.

1y. **Skok: profil pionu z klipu (DLL dev 06.12 19:26, W-59; plan `PLAN_KRZYWA_OPADANIA_2026-12-06.md`).**
- **Log, start:** `config: [Jump] ... FallCurve=1 ... TakeoffDip=1`.
- **Log, przy każdym skoku:**
  - `jump takeoff dip: lift-off at +N ms` (bez zmian);
  - `jump profile: clip fall ends at +N ms` (900 ok. 700, 901 ok. 800, 902 ok. 767; potem ogon g 16);
  - na końcu jedna linia `jump profile: anim A curve, lift-off +…, apex +… (h m), tail, end +… (ladowanie), apex to
    end … ms, vy …, max dvy/step …`.
- **Oczekiwane z symulacji** (`work\analizy\opadanie_er\sym_profil_wynik.txt`, płasko):
  - szczyt jak dotąd (900/902 +467 ms, 1,16 m; 901 +500 ms, 1,13 m);
  - od szczytu do ziemi 275–350 ms (ER w grze ok. 300; dawna parabola 370–390);
  - vy przy ziemi −7,4 do −8,3;
  - max dvy/step w opadaniu ok. 1,0–1,3 przy 60 kl./s (to przyspieszenie z klipu ER, nie szarpnięcie; wznoszenie
    bez zmian).
- **`blocked`** = postać została 0,35 m za tabelą (sufit, półka) i od tej chwili spada balistycznie.
- **Wyciąg z logu:** `grep "jump profile" er_engine.log`.
- **Powrót bez nowego DLL:** `FallCurve=0`, czyli tabela do szczytu i parabola `FallGravity` jak przed 06.12.
- Wpisy `jump fall gravity: apex` i `rise by the clip ends` już nie występują.

1z. **Przeskok nóg przy zejściu z krawędzi, `[Original] Jump=1` (W-58, wskazówka gracza 06.12).**
- `Jump=1` w zwykłym `normal.bat` wyłącza w DLL cały kod skoku i lądowania:
  - `GroundSpeedSample`, `AirMomentumTick`, `LandRunTick`;
  - hooki `ChrVel` i trybu lotu;
  - most lądowania i wygładzanie (`g_landDropBridge`, `g_landSmoothStep`).
- Pliki gry zostają moda, bo `Setup.bat` nie jest uruchamiany.
- **Przeskok zniknie:** winny jest kod DLL wspólny dla każdego spadania (dalej: bisekcja kluczami `[Jump]`).
- **Przeskok zostanie:** to gra albo klipy ruchu (chód/bieg ER 20000/20100 vs sprint 20200).
- Gracz pamięta, że przeskok pojawił się przy pracach nad przenikaniem w skoku (TakeoffDip `d6c764b`, Master
  `a9dbb83`). `diff_anibnd.py`: od migawki `PRZED_MASTER_SKOK` różnią się tylko `a00_0900–0902.hkx`, a zejście z
  krawędzi ich nie gra, więc sama zmiana klipów tego nie tłumaczy.

1s. **Skok: TakeoffDip (DLL dev 06.12, W-29).** Log: `config: ... TakeoffDip=1`; przy każdym skoku
`jump takeoff dip: lift-off at +N ms` (oczekiwane N ok. 210-240, `sum` mały dodatni) i potem `jump fall gravity: apex`.
Wysokość: `work\log_tools\jump_summary.py <log> <od> <do>`, oczekiwane ok. 1,13-1,16 m dla 900 / 901 / 902
(pierwsza próba: 901 0,64 m, 900/902 1,08 m, W-39). Druga wersja: od oderwania do 0,5 s pion z tabeli klipu
(`kJumpClipY`); wpis `rise by the clip ends at +N ms` normalnie ok. 500 ms; wcześniej = zablokowane (sufit). Jeśli stopy wiszą w
przysiadzie (W-29, `work\analizy\wybicie_stopy\reports\stopy.md`): następny krok to spadek na miednicę w klipach
900-902 (migawka i zgoda gracza). Wycofanie: `TakeoffDip=0` w ini.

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
   - **Test 5 (6.12):** klęk natychmiast, wbicie ostrzem w dół — dobrze. Dwa problemy: (1) w fazie 2 Gwyn nie ginął przy 0 HP. Log: brak `transition 3028 started` (wymuszenie skryptem mapy nie idzie przez PlayAnim warstwy 7), DLL została w fazie 0 z NoDead, po odnowieniu paska wyzerowała `lowSince` i przy 0 HP w fazie 2 znowu `end of phase 1, waiting for 3028` (np. 407,5 s i 471 s) → 20 s czekania. Poprawka w `BossPhaseTick`: w fazie 0 po końcu fazy 1 powrót HP powyżej połowy = przejście → faza 2, NoDead off; w logu `hp refilled to …/… without a layer-7 transition (map script) -> phase 2, NoDead off`. DLL zbudowana 6.12 (`build.bat`, główny mod). (2) Miecz trzymany po obrocie (0,7–2,8 s klipu 3029) odchylony ~23° do tyłu, w spódnicy (Blender, `work\blender\gwyn_3029_skirt\reports\skirt.md`). `tools\gwyn_sword_grip.py --tilt 35` (domyślnie): czubek do przodu w modelu, wtopienie 0,6–1,0 s i 2,8–3,4 s, wbicie bez zmian; pomiar po: ostrze ~12° do przodu, przy rękojeści bez przecięć spódnicy. Trzecia walka testu 5 (noclip do areny) nie liczy się.
   - **Test 6 (6.12):** brak fazy 2. Log: przy 1 % HP (227,05 s) skrypt wymusił 3028 (warstwy 25/10), ale w tej samej klatce cios gracza (354001) dał reakcję 2012 (warstwy 11/26), która ucięła 3028 po 15 ms; skrypt uznał to za koniec i wymusił 3029 (też ucięte). AI: 3005 ×4, zapasowe 3028 dopiero 236,9 s, potem 3015 zamiast 3029 → DLL `transition over` → NoDead off przy 1 HP → śmierć. Poprawki: (1) `tools\gwyn_event.py`: `1001[0]` 0,1 s między warunkiem HP a 3028 (reakcja startuje pierwsza, klęk ją przerywa; potem JT24 z 3028). (2) DLL: w fazie 1 przed startem 3029 inna animacja nie kończy przejścia (log `anim … before transition 3029 started … NoDead stays`); odnowienie HP kończy przejście także w fazie 1, gdy 3029 nie było na warstwie 7. Fail-safe 30 s bez zmian. Migawki: `work\snapshots\m18_00_00_00.emevd.p2_PRE_DELAY_2026-12-06.dcx`, `work\snapshots\er_engine.cpp.PRE_GWYN_REFILL_2026-12-06`. Do wyjaśnienia, jeśli wróci: czemu AI po zapasowym 3028 zagrało 3015, a nie 3029.
   - **Test 7 (6.12):** przejście (zapasowe AI 3028 po 7,2 s, potem 3029) i śmierć w fazie 2 OK. Klęk późno: wymuszone 3028 o 325,33 s anulowane w tej samej klatce (warstwy 25/10 → -1), bo trwała reakcja na trafienie z poprzedniego ciosu (warstwa 11 do 325,86 s); gra odrzuca wymuszenie w trakcie reakcji, pauza 0,1 s nie wystarczała. Poprawka: zdarzenie 11805800 = czyść 53700 → wymuś 3028 → 0,15 s → `4[5]` ma 53700? nie: restart (`1000[2]` restart if FAIL) → tak: 3,78 s → wymuś 3029; 3028 daje 53700 od 0,1 s (`gwyn_phase2.py` `KNEEL_MARK_S`), więc klęk ucięty w pierwszej klatce go nie nada. Miecz: `--tilt 40`, trzymany do 5,4 s (też przy wbiciu; przy 35° wracał do 23° w tył przed wbiciem). Pomiar Blender: 16–17° do przodu w 1–4 s, zero przecięć spódnicy. Log do sprawdzenia: brak L7 3028 od AI, `hp refilled … (map script) -> phase 2`.
   - **Test 8 (6.12): zaliczony** (gracz: wszystko działa; klęk leciutko spóźniony, do przyjęcia). Po teście `gwyn_sword_grip.py`: łuk do pionu przy wbiciu (`PLUNGE_DEG` 24°, 3,2–3,73 s); Blender: pion przy 3,73 s, bez przecięć spódnicy od 1,25 s. Nie sprawdzony w grze (gracz: dopisane w „Przy zwykłej grze”).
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
3. **Centipede Demon: test rozstrzygający** (Demon Ruins), z `easy.bat` (**bez paczek bossów**).
   - Czy w oryginale da się trafić wyciągniętą mackę, zwłaszcza jej koniec z paszczą.
   - Od tego zależy, czy problem jest w naszych zmianach, czy w samej grze.
4. **Linux (nowe 16.11, paczka 0.5.5):** skrypt `setup/Setup.sh` (eksperymentalny).
   - Kroki:
     1. Rozpakuj paczkę poza folderem gry, np. `~/Games/`. Mod Engine 2 z obsługą DSR rozpakuj obok, np. `~/Games/ModEngine2`.
     2. W Steamie wymuś Proton dla gry i uruchom ją raz do menu.
     3. `bash ~/Games/ER-Inspired_DSR_Remake_v0.5.5/setup/Setup.sh` (albo z `--me2 <folder>`); skrypt wypisze linię do Opcji uruchamiania: `"/ścieżka/Launch_ER-Inspired_DSR_Remake.sh" %command%`.
     4. Graj. Mod działa, jeśli przy namierzeniu przewrót idzie w każdą stronę.
   - Kontrola bez gry: `Launch_ER-Inspired_DSR_Remake.sh --dry-run <coś> .../DarkSoulsRemastered.exe` wypisze przepisaną komendę.
   - Wariant z logiem: `--logs` przed `%command%`; F8 zapisuje `bin/er_engine.log`.
   - **Wynik 2026-12-13 (Claude, Proton Experimental i 11.0):** mod startuje po usunięciu `-p` ze skryptu; launcher ME2 szukał z nim gry katalog za wysoko.
   - Start przyciskiem Graj działa. Zostaje dla gracza: skok, walka, pad. Gdy gra nie wstanie: opcje uruchamiania z `PROTON_LOG=1` na początku i plik `~/steam-570940.log`.

### Test 1x: eksperyment A, JT66 w skoku z miejsca (2026-12-06) — WYNIK: bez zmian, cofnięte
- Wynik (gracz, 18:4x): przeskok bez zmian; jest też przy zejściu z krawędzi w chodzie / biegu, nie ma go ze sprintu.
  JT66 wykluczone; plik przywrócony z migawki. Log: `work\analizy\wybicie_stopy\log_1x_2026-12-06.txt`.
- Zmiana: `c0000.anibnd.dcx` TAE anim 901, okno JT66 (Special Transition) 0,567–0,600 s -> 1,000–1,033 s (po
  lądowaniu, czyli poza lotem); drugie JT66 (1,733–2,667) i JT51 (0–0,567) bez zmian. Narzędzie:
  `python tools/jump_jt51_end.py --jt 66 --only-start 0.567 --start 1.0 --end 1.033 --anims 901`.
- Hipoteza: przeskok nóg (ok. +0,50…+0,62 s) to krótki blend gry w pozę spadania przy JT66. Prawdziwa: przeskok
  znika albo przesuwa się. Fałszywa: bez zmian, wtedy eksperyment B (dojście 901 do pozy 1550). Ryzyko: zejście z
  krawędzi / lądowanie (archiwum 11.11 wiązało JT51/JT66 z przejściem w 1550).
- Cofnięcie: `work\snapshots\PRZED_JT66_2026-12-06\c0000.anibnd.dcx` -> `dist\mods\c0000_er_engine\files\chr\`.
- Log: sesja od `config:`, `jump_summary.py` dla skoków 901 (czas lądowania i animacja po lądowaniu jak wcześniej).

### Test 4: panel debugowy (`native\er_engine\debug_panel.h`, tylko ER_DIAG=1)
- Log (`er_engine.log`, grep `PANEL:`): każdy przełącznik zapisuje surowe słowa flag (`ChrFlags1 chr+0x294`, `MapFlags map+0x104`,
  `ChrFlags2 chr+0x524`) i bajt `ChrDbg.<nazwa>`. Reset areny loguje flagi bossów niezerowe przed i po zdjęciu oraz wynik `BonfireWarp`.
- Jeśli noclip nie działa: czy `flags1 |= 0x4000` w ogóle zostaje (odczyt w `PANEL: noclip ON`)? Jeśli teleport nie działa: zapas to
  zapis wprost do `ChrPosData` (+0x10..+0x18). Jeśli hitboxy się nie rysują: retail DSR prawdopodobnie nie ma debug-draw, nie pisać
  własnego renderera bez pytania. Jeśli reset areny nie przywraca bossa w tej samej mapie: potrzebna inna droga niż samo ognisko.
- Hitboxy (Ctrl+Alt+2): gra ma własny debug-draw (W-47): bajt `*(exe+0x1C77E88)+0x39` "All Draw Hit" + ChrFlags2 `0x4`. Log `PANEL: hitbox probe #1..#6` co 0,4 s: `one-shot bit 0x1 cleared` = funkcja debug-draw per postać jest wołana (bit czyści jej koniec); `cursor-base` zmieniający się = bufor komend dostaje polecenia rysowania. Brak rysunku przy `cleared` + ruszającym się kursorze = zawodzi odtwarzanie bufora (następny trop: FUN_1401dba40 i pass renderu); `still set` = funkcja nie jest wołana (brama przed nią, wejście 0x1403140E9, `test [chr+0x525],0x10`).
- Dekompilacja: `work\ghidra\decomp_panel\` (BonfireWarp = `FUN_1404867e0`, SetEventFlag = `FUN_1404f22b0`).

## Uruchamianie

- `GRACZ\uruchom\normal.bat` (ruch + przerobieni bossowie) i `easy.bat` (sam ruch; punkt 3, Centipede).
- F8 działa w obu i w paczce wydania przez `Launch_with_logs.bat`. Log: `dist\mods\c0000_er_engine\bin\er_engine.log`.
- Zawieszenie (stoi mimo kierunku): trzymać gałkę ok. 2 s, potem F8 (sonda `HANG probe` wymaga wychylonej gałki).

## Znane problemy, pełny opis

- **Zawieszenie w arenie Stray Demona** (test 15.11: wiele razy, gdzie indziej rzadko). Przyczyna jest w logu do zbadania; na razie odłożone.
- **Stray Demon ma tylko 2 ataki:** paczka zmienia tylko animacje, AI jest z gry. Nowe ataki wymagają pracy nad AI (na później).
- **Lądowanie po ataku z wyskoku: przeskok pozy** (biodra i nogi w dół, przy katanie też ręce), poza R2 młota. Próba z 15.11 w nocy (szybsze opadanie, żeby ziemia przyszła przed uderzeniem) wyłączona: łuk wyglądał na ściągnięty w dół. Druga próba (wolniejszy zamach w powietrzu) też wyłączona: lądowanie wypadało we właściwej chwili, a przeskok przy R2 katany został i doszło mignięcie na początku zamachu. Temat odłożony. **19.12 (Claude, nagrania w grze):** poślizg / „teleport” przy katanie dawał start lądowania przez rekord warstwy (+0x5C, `LandStartTime=1`); domyślnie znów skok prędkości (`LandStartTime=0`), a `LandBlend` idzie w PlayAnim, więc poza przechodzi płynnie przez ok. 150 ms (prosty miecz, katana, Great Club, R1 / R2, też ze sprintu). Limit prędkości lądowania i strażnik kroku usunięte. Oceny gracza brak.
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
