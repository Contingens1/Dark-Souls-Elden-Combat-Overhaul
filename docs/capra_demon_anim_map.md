# Mapa animacji: Capra Demon (DSR c2240)

Stan 2026-12-07. Opisy wygenerował lokalny model z nazw trafień (BehaviorParam, po japońsku), czasów i przesunięcia
(`tools\dsr_anim_map.py`); **żadnej animacji nie oglądano**, opis ruchu to domysł z liczb (niepewne oznaczone).
Dane: oryginalne animacje DSR. Stan w modzie: w modzie to Omen Killer (c3070) z NR; ta mapa opisuje oryginalnego Caprę DSR.
ID 3000–3999 to ataki i ruchy, 7000+ i 8000+ to zwykle reakcje, obroty i śmierć. Surowe tabele: `GRACZ\modele\zrobione\mapy_bossow\raw_c2240.md`.

| ID | co to jest | trafienia (start s: nazwa przetłumaczona) | uwagi |
|---|---|---|---|
| 3000 | Zamach z góry prawą maczetą z krokiem 2,7 m w przód | 1.17: prawy zamach z góry | |
| 3001 | Zamach z góry lewą maczetą z krokiem 2,4 m w przód | 1.17: lewy zamach z góry | |
| 3002 | Zamach z góry prawą maczetą po zatrzymaniu z krokiem 3,5 m w przód | 1.97: prawy zamach z góry po zatrzymaniu | |
| 3003 | Cięcie lewą maczetą z krokiem 2,1 m w przód | 1.17: lewe cięcie | |
| 3004 | Zamach z góry prawą maczetą z wyskokiem 5,0 m w przód | 1.27: prawy zamach z góry z wyskokiem | |
| 3005 | Dwa ciągłe cięcia maczetą z krokiem 3,3 m w przód | 1.23: pierwsze cięcie; 2.47: drugie cięcie | multi-hit |
| 3500 | Ruch bez trafienia (0,8 m w tył) | — | |
| 3501 | Ruch bez trafienia (0,7 m w tył) | — | |

## Wygląd ruchów (z obrazu szkieletu, model lokalny)

Orientacyjnie: dobrze widać unoszenie i opuszczanie broni, ruch w przód / tył i skoki; kierunek zamachu i szczegóły bywają błędne, a broń w lewej ręce nie jest rysowana. Przy sprzeczności wierzyć tabeli z danych powyżej i grze.

| ID | wygląd |
|---|---|
| 3000 | Prawa dłoń (czerwone ramię) unosi broń nad głowę, a potem gwałtownie opuszcza ją w dół w kierunku ziemi, przy czym nogi rozchodzą się w szeroki rozkrok. Demon nie zmienia kierunku, tylko robi krok do przodu (około 2,7 m), a zamach kończy się uderzeniem w ziemię mniej więcej w trzeciej lub czwartej klatce. |
| 3001 | Capra Demon unosi prawą rękę z machetą nad głowę, podczas gdy lewa ręka idzie w górę, po czym z impetem opuszcza broń w dół przed siebie. Potwór robi krok naprzód (przesuwa się o 2,4 m do przodu), nie obraca się, a cioće w dół kończy się około 3–4. panelu. |
| 3002 | Capra Demon unosi prawą rękę (czerwoną) z bronią nad głowę, a następnie wykonuje zamach w dół, kończąc uderzenie o ziemię w okolicach czwartego kadru; podczas ataku podskakuje lub robi krok do przodu, pokonując 3,5 m, bez wyraźnego obrotu w bok. |
| 3003 | Boss wykonuje szeroki poziomy zamach (cięcie) lewą ręką, prowadząc broń od góry w bok i w dół, przy czym robi krok do przodu i nieznacznie się obraca (obrót niepewne). Ruch nie jest skokiem ani cofnięciem – postać przesuwa się do przodu po siatce, a zamach kończy się uderzeniem w trzecim panelu. |
| 3004 | Capra Demon unosi prawą ramię z machetą nad głowę, po czym skacze/wykrokuje do przodu i z góry opuszcza broń w dół, uderzając w ziemię mniej więcej w 4.–5. panelu; w całym klipie przemieszcza się on do przodu o 5 m i nie zmienia kierunku. Ruch nogami to skok/wykrok w przód (bez cofania się), a zamach to ciose z góry. |
| 3005 | Boss unosi broń w prawej dłoni ku górze i wykonuje dwa szybkie cięcia naprzemienne, jednocześnie nogami robiąc krok w przód (cały clip przemieszcza się o 3,3 m do przodu), bez obrotu tułowia; pierwsze cięcie przypada na panel 3, drugie na panel 4, po czym wraca do pozycji wyjściowej. |
| 3500 | Capra Demon unosi prawą rękę z pomarańczową machietą nad głowę i opuszcza ją w dół-bok, wykonując krótki krok w tył (cofa się o 0,8 m), bez skoku ani kroku do przodu. Klip jest krótki i bez trafienia, więc wygląda raczej na cofnięcie się lub reakcję; zamach kończy się w okolicach 4–5. panelu, a obrót (niepewne) trudno jednoznacznie określić. |
| 3501 | Boss unosi prawą rękę z bronią nad głowę, a potem opuszcza ją w dół i do przodu, kończąc zamach w okolicach czwartego kadru, gdy broń opada nisko przed siebie (lewa ręka jest na starcie też uniesiona). Nogi wykonują tylko mały krok w tył (cofanie się o 0,7 m), bez skoku ani obrotu, więc cały ruch wygląda jak krótki krok w tył z opuszczeniem broni. |
