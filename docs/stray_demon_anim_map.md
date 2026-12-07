# Mapa animacji: Stray Demon (DSR c2230)

Stan 2026-12-07. Opisy wygenerował lokalny model z nazw trafień (BehaviorParam, po japońsku), czasów i przesunięcia
(`tools\dsr_anim_map.py`); **żadnej animacji nie oglądano**, opis ruchu to domysł z liczb (niepewne oznaczone).
Dane: oryginalne animacje DSR. Stan w modzie: w modzie ma ciosy Avatara z ER (paczka `files_c2230_night`); mapa opisuje oryginał DSR.
ID 3000–3999 to ataki i ruchy, 7000+ i 8000+ to zwykle reakcje, obroty i śmierć. Surowe tabele: `GRACZ\modele\zrobione\mapy_bossow\raw_c2230.md`.

| ID | co to jest | trafienia (start s: nazwa przetłumaczona) | uwagi |
|---|---|---|---|
| 3000 | Cięcie (podstawa i końcówka) z krokiem 4,6 m w przód | 1.00: cięcie (podstawa i końcówka) | |
| 3001 | Cięcie (podstawa i końcówka) z krokiem 4,9 m w przód i 0,1 m w bok | 1.03: cięcie (podstawa i końcówka) | |
| 3002 | Zamach z góry z krokiem 0,1 m w przód i 0,1 m w bok | 1.37: zamach z góry | |
| 3003 | Ciągłe zamachy z góry z krokiem 1,2 m w tył i 0,4 m w bok | 2.03: ciągłe zamachy z góry | |
| 3004 | Atak ze skoku z krokiem 14,7 m w przód i 0,2 m w bok | 1.87: atak ze skoku | |
| 3005 | Atak biodrem (bez ruchu) | 3.23: bezpośrednie trafienie atakiem biodrem; 3.53: podmuch atakiem biodrem | multi-hit |
| 3006 | Rzut czarem (przód) z przesunięciem 0,1 m w bok | 1.67: rzut czarem (przód) | pociski |
| 3007 | Rzut czarem (część włóczni) i (wokół siebie) | 3.17: rzut czarem (część włóczni); 3.50: rzut czarem (wokół siebie) | pociski |
| 3500 | Ruch bez trafienia (1,6 m w tył) | — | |

## Wygląd ruchów (z obrazu szkieletu, model lokalny)

Orientacyjnie: dobrze widać unoszenie i opuszczanie broni, ruch w przód / tył i skoki; kierunek zamachu i szczegóły bywają błędne, a broń w lewej ręce nie jest rysowana. Przy sprzeczności wierzyć tabeli z danych powyżej i grze.

| ID | wygląd |
|---|---|
| 3000 | Wielki demon unosi broń prawą ręką nad głowę, a następnie wykonuje szeroki, poziomy zamach w bok, trafiając w okolicach 3. panelu. Nogi wypychają go do przodu o kilka metrów (krok/wypad), bez skoku w tył i bez obrotu (niepewne), a sam zamach kończy się mniej więcej w 3–4. panelu. |
| 3001 | Boss wykonuje szeroki zamach prawą ręką z bronią, zadzierając ją w górę i wymachując w bok w dół, przy czym uderzenie kończy się około 3. panelu. Podczas zamachu wykrokuje się nogami i przejdzie kilka metrów do przodu, nie wykonując obrotu w miejscu. |
| 3002 | Boss unosi prawą rękę z młotem wysoko nad głowę, a potem gwałtownie opuszcza ją w dół, wykonując cioch z góry, który uderza w ziemię w trzeciej klatce. Nogi lekko się uginają w kucnięciu podczas zamachu i odzysku, ale demon nie robi kroku do przodu ani do tyłu i pozostaje w miejscu, praktycznie bez obrotu. |
| 3003 | Demon unosi broń prawą ręką ponad głową, a potem gwałtownie opuszcza ją w dół, wykonując zamach z góry, który kończy się uderzeniem w czwartym panelu. Nogi ugierają się i wyprostowują, a Demon podskakuje do tyłu (cofając się o ok. 1,2 m), lekko zmieniając kierunek (obrót niepewne), bez kroku do przodu. |
| 3004 | Stray Demon unosi prawą rękę z bronią nad głowę, a następnie gwałtownie sprowadza ją w dół i do przodu, simultaneously mocno zgina nogi i dużym wykrokiem/skokiem pokonuje duży dystans do przodu (14,7 m), bez obrotu tułowia. Zamach kończy się ciosem w ziemię mniej więcej w czwartym panelu. |
| 3005 | Boss unosi prawą rękę z bronią nad głowę, a następnie opuszcza ją w dół w stronę ziemi, jednocześnie mocno schylając zgięte nogi; wykonuje krótki podskok w miejscu, nie przemieszczając się do przodu ani do tyłu. Ruch kończy się uderzeniem (szarpnięcie ciałem/biodrem) w panelu 5, przy niejednoznacznym obrocie tułowia (niepewne). |
| 3006 | Boss unosi prawe ramię z bronią wysoko nad głowę (panele 2–3), a potem zamachuje nią w dół po swojej prawej stronie w kierunku ziemi (panele 4–6), przy czym nogi się ugierają i prostują, ale nie robi kroku do przodu ani w tył i nie skacze – pozostaje w miejscu, prawdopodobnie lekko się obracając. Zamach kończy uderzenie w przybliżeniu na panelu 5–6, choć na ostatnich klatkach broń znów jest uniesiona (niepewne). |
| 3007 | Stray Demon unosi prawą rękę z bronią ponad głową, po czym opuszcza ją w dół i do przodu, kończąc zamach w 5. panelu. Nogi są ugięte i prostują się, a boss robi niewielki krok do przodu (ok. 0,4 m), nie obracając się w żadną stronę. |
| 3500 | Stray Demon unosi prawą rękę z młotem od dołu za plecami, przez poziom nad głową i opuszcza broń w dół przed siebie, przy mocno zgiętych nogach wykrokiem cofając się w tył (bez skoku i bez obrotu). Zamach kończy się w okolicach 5–6. panelu; ze względu na krótki klip i brak trafień wygląda to raczej na krótki krok w tył z zamachem/reakcją niż pełny atak. |
