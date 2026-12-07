# Mapa animacji: Asylum Demon (DSR c2232)

Stan 2026-12-07. Opisy wygenerował lokalny model z nazw trafień (BehaviorParam, po japońsku), czasów i przesunięcia
(`tools\dsr_anim_map.py`); **żadnej animacji nie oglądano**, opis ruchu to domysł z liczb (niepewne oznaczone).
Dane: oryginalne animacje DSR. Stan w modzie: w produkcji bez zmian; wersja z ER (3008, 3010–3012) czeka na Codexa, patrz `DO_WYSLANIA_CODEX_asylum_demon.md`.
ID 3000–3999 to ataki i ruchy, 7000+ i 8000+ to zwykle reakcje, obroty i śmierć. Surowe tabele: `GRACZ\modele\zrobione\mapy_bossow\raw_c2232.md`.

| ID | co to jest | trafienia (start s: nazwa przetłumaczona) | uwagi |
|---|---|---|---|
| 3000 | Uderzenie z prawej góry z krokiem 4,5 m w przód i 0,2 m w bok | 1.70: uderzenie z prawej góry; 1.77: podmuch uderzenia z prawej góry | multi-hit |
| 3001 | Uderzenie z lewej góry z krokiem 3,8 m w przód i 0,5 m w bok | 2.23: uderzenie z lewej góry; 2.40: podmuch uderzenia z lewej góry | multi-hit |
| 3002 | Cięcie od prawej z krokiem 2,9 m w przód | 1.17: cięcie od prawej | |
| 3003 | Cięcie od lewej z krokiem 4,1 m w przód i 0,1 m w bok | 1.50: cięcie od lewej | |
| 3004 | Odkopnięcie prawą nogą z krokiem 3,0 m w tył | 1.07: odkopnięcie prawą nogą | |
| 3005 | Odkopnięcie lewą nogą z krokiem 2,9 m w tył | 1.40: odkopnięcie lewą nogą | |
| 3006 | Silne uderzenie z zamachem z krokiem 0,3 m w przód | 1.50: silne uderzenie z zamachem; 1.73: podmuch uderzenia | multi-hit |
| 3007 | Atak ze skoku z krokiem 7,4 m w przód i 0,1 m w bok | 1.60: atak ze skoku; 1.67: podmuch ataku ze skoku | multi-hit |
| 3008 | Lądowanie/uderzenie z wyskoku (bez ruchu) | 3.70: bezpośrednie trafienie lądowaniem; 3.87: podmuch lądowania | multi-hit |
| 3009 | Magia z przodu | 2.00: magia przodu | pociski |
| 3010 | Ciągły atak A-2 z krokiem 3,8 m w przód i 0,1 m w bok | 2.57: ciągły atak A-2; 2.73: podmuch ataku A-2 | multi-hit |
| 3011 | Ciągły atak B-2 z krokiem 2,2 m w przód i 0,7 m w bok | 1.03: ciągły atak B-2 | multi-hit |
| 3012 | Ciągły atak B-3 z krokiem 0,3 m w tył i 0,4 m w bok | 1.70: ciągły atak B-3; 1.93: podmuch ataku B-3 | multi-hit |
| 3013 | Ciągły atak C-2 z krokiem 0,3 m w tył i 0,4 m w bok | 1.70: ciągły atak C-2; 1.93: podmuch ataku C-2 | multi-hit |
| 3014 | Skok/ataki specjalne z krokiem 4,5 m w przód i 0,2 m w bok | 1.63: atak specjalny (niepewne); 1.70: bezpośrednie trafienie lądowania (stopa); 1.97: podmuch lądowania (prawa stopa); 1.97: podmuch lądowania (lewa stopa) | multi-hit |
| 3020 | Ruch bez trafienia | — | |
| 3021 | Ruch bez trafienia | — | |
| 3022 | Ruch bez trafienia | — | |
| 3023 | Skok/uderzenie z wyskoku (bez ruchu) | 1.90: skok; 2.80: bezpośrednie trafienie lądowania (stopa); 3.17: podmuch lądowania (prawa stopa); 3.17: podmuch lądowania (lewa stopa) | multi-hit |
| 3500 | Ruch bez trafienia (1,4 m w tył) | — | |

## Wygląd ruchów (z obrazu szkieletu, model lokalny)

Orientacyjnie: dobrze widać unoszenie i opuszczanie broni, ruch w przód / tył i skoki; kierunek zamachu i szczegóły bywają błędne, a broń w lewej ręce nie jest rysowana. Przy sprzeczności wierzyć tabeli z danych powyżej i grze.

| ID | wygląd |
|---|---|
| 3000 | Boss unosi broń prawą ręką ponad głową, a potem zamaszyście spuściw ją w dół, uderzając w ziemię ciosem z góry; podczas zamachu robi krok nogami do przodu i przemieszcza się naprzód o około 4,5 m, bez obrotu w miejscu. Cios kończy się i trafia w podłoże w trzeciej klatce animacji. |
| 3001 | Boss unosi broń prawą ręką wysoko nad głowę, a następnie gwałtownie opuszcza ją w dół, uderzając w ziemię przed sobą; zamach kończy się i trafia w ziemię w 4. panelu. Podczas tego ruchu rozkłada szeroko nogi i wykrokuje się do przodu (o około 3,8 m), nie wykonując obrotu w bok. |
| 3002 | Demon unosi broń prawą ręką nad głowę, a potem robi szeroki zamach w bok, kończąc ruch w trzecim kadrze; jednocześnie szeroko rozstawia i ugina nogi, robiąc krok do przodu (około 2,9 m korzenia), bez obrotu w końcowej fazie. |
| 3003 | Prawe ramię (czerwień) z bronią (pomarańcz) wykonuje szeroki, siekający zamach z góry na bok, opuszczając broń w dół i trafiając w ziemię w okolicach 3. panelu; nogi (zieleń) robią krok i demon rusza do przodu o kilka metrów, przy czym ewentualny obrót jest niepewny. |
| 3004 | Demon machnie prawym ramieniem (czerwień) z młotem od góry głowy w dół i do przodu, ku ziemi, wykonując szeroki zamach nisko przy nogach, podczas gdy lewe ramię (niebieskie) jest rozłożone na boku dla równowagi. Nogi zgina się i demon podskakuje, cofając się do tyłu po siatce (ok. 3 m w tył), bez obrotu, a zamach kończy się / trafia w ziemię w panelu 3. |
| 3005 | Odskakuje ok. 2,9 m w tył i zamiata młotem w bok, celując w nogi gracza. (poprawione po obejrzeniu obrazka) |
| 3006 | Boss unosi prawą rękę z bronią wysoko nad głowę, a potem gwałtownie opuszcza ją w dół, uderzając w ziemię; nogi lekko się uginają, lecz postać nie robi kroku do przodu ani do tyłu i nie wykonuje obrotu w miejscu. Zamach kończy się uderzeniem w podłoże w okolicach 4. panelu. |
| 3007 | Boss unosi broń prawą ręką nad głowę, a potem gwałtownie opuszcza ją w dół, uderzając w ziemię, przy mocno zgiętych nogach, wykonując przy tym skok do przodu (o 7,4 m). Zamach kończy się uderzeniem o podłoże w czwartym panelu; obrót tuła nie jest widoczny (niepewne). |
| 3008 | Boss unosi prawą rękę z bronią nad głowę, po czym podskakuje w górę (wychodząc poza górę kadru) i gwałtownie opada, uderzając bronią w ziemię przed sobą, przy czym nogi mocno się zginają i prostują przy lądowaniu. Nie robi kroku w przód ani tył i nie obraca się (kierunek strzałki się nie zmienia), a cios kończy się i trafia w ziemię w panelu 5. |
| 3009 | Prawa ręka (czerwona) unosi pomarańczowy młot z niskiej pozycji ponad głowę, podczas gdy lewa (niebieska) pozostaje wyciągnięta na boku, a zielone nogi tylko lekko się uginały bez kroku, skoku czy obrotu w miejscu. Zamach nie trafia w ziemię w trakcie klipu i broń opada dopiero pod koniec (około 7–8. panelu), więc wygląda to raczej na krótki zamach lub reakcję. |
| 3010 | Boss unosi prawą rękę z bronią nad głowę, a potem gwałtownie opuszcza ją w dół, wykonując ciosek z góry w ziemię; nogi są zgięte i boss przesuwa się do przodu krokami/skokami o 3,8 m, bez wyraźnego obrotu. Zamach kończy się uderzeniem w ziemię w panelu 4. |
| 3011 | Prawa ręka (czerwona) z uniesioną previously nad głową bronią wykonuje szeroki zamach opuszczający się w dół i w bok, a uderzenie kończy się w okolicach 3. panelu. Zielone nogi robią krok do przodu (i nieznacznie w bok), przy czym cała postać w trakcie ruchu dodatkowo skręca w stronę zamachu. |
| 3012 | Demon unosi prawą rękę z bronią nad głowę, a potem gwałtownie opuszcza ją w dół w stronę ziemi, kończąc zamach w czwartym panelu. Nogi wykonują jedynie obrót w miejscu, bez kroku do przodu ani do tyłu (tylko minimalny ruch w bok), więc jest to atak z góry zadany w miejscu. |
| 3013 | Wielki demon unosi prawą rękę z młotem nad głowę (panele 1–3), a potem gwałtownie opuszcza ją w dół i w bok, uderzając bronią o ziemię mniej więcej w panelu 4, przy jednoczesnym ugięciu i rozszerzeniu nóg. Stwór nie robi kroku do przodu ani do tyłu, jedynie nieznacznie przesuwa się w boku i nie odwraca się, więc wygląd to atak z góry wykonany w miejscu. |
| 3014 | Boss unosi broń w prawej dłoni ponad głową, po czym skacze do przodu i z góry uderza nią w ziemię, lądując i kończąc zamach w trzecim kadrze; następnie prostuje się i opuszcza broń. Nie wykonuje obrotu, tylko wyraźnie przemieszcza się do przodu skokiem. |
| 3020 | Prawa ręka z uniesioną pomarańczową bronią unosi się z pozycji za plecami wyprostowując ramię w górę, nad głowę, podczas gdy nogi lekko się prostują ze zgięciu; boss nie robi kroku, nie skacze ani się nie obraca (root motion 0.0), więc wygląda to na krótki zamach/wznieśnięcie broni nad głowę kończące się w okolicach panelu 3–4 bez uderzenia w ziemię. |
| 3021 | Ruch wygląda na krótką reakcję lub ledwo zauważalny zamach: uniesione prawe ramię trzymające broń jest uniesione w górę i na bok, a nogi pozostają zgięte i nieruchome. Demon nie robi kroku do przodu ani do tyłu, nie skręca, a w żadnej z klatek zamach nie kończy się uderzeniem w ziemię (niepewne, czy jest to zamach, czy tylko bezruch). |
| 3022 | Czerwone prawe ramię z bronią, początkowo uniesione nad głowę, opada w dół w stronę ziemi, a wraz z nim pochyla się tors i głowa, przy czym nogi lekko się uginają. Boss nie wykonuje kroku w przód ani tył i nie obraca się, a zamach kończy się w okolicach 7–8. panelu; ze względu na krótkość klipu i brak ruchu wygląda to na krótki zamach w dół lub reakcję. |
| 3023 | Boss unosi prawe ramię z bronią w górę i wykonuje wysoki skok w miejscu, podwijając zielone nogi, przy czym nie przemieszcza się ani do przodu, ani do tyłu i nie obraca się. Na dole klipu lądkuje i opuszcza ramiona w dół ku ziemi, a uderzenie kończy się w okolicach panelu 6–7. |
| 3500 | Prawa ręka unosi broń nad głowę i za siebie, a potem opuszcza ją w dół wzdłuż tułowia, podczas gdy nogi są zgięte i boss cofa się drobnym krokiem/podskokiem do tyłu o około 1,4 m, bez odwracania się. Ponieważ klip jest krótki i nie ma trafienia, wygląda to raczej na krok w tył lub reakcję przygotowniczą niż pełne uderzenie, a opuszczenie broni kończy się około 7–8. panelu (niepewne). |
