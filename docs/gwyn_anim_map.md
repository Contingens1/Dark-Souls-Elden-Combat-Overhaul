# Mapa animacji Gwyna (DSR c5370)

Stan 2026-11-14 (noc). Źródła danych:
- TAE `c5370` (czasy trafień);
- nazwy wierszy BehaviorParam (oryginalne japońskie, przetłumaczone);
- długość i root motion z HKX;
- AI `537000` (`FirewoodKing537000`, `work\boss_ai\dsr_m18_00\537000_battle.lua`).

Narzędzia: `tools\dsr_anim_map.py --chr c5370 --variation 53700`, `tools\boss_clip_summary.py --dsr c5370`, `tools\ai_act_chains.py`. Opisy są „z nazw i liczb”; żadnej animacji nie oglądałem.

**Dane walki:** HP 1550, wytrzymałość postawy (`superArmorDurability`) 100. Każde trafienie miecza ma dwa dodatkowe zachowania „płomień miecza: czubek” i „płomień miecza: całość”, czyli obrażenia od ognia z ostrza.

Długość = długość klipu HKX (wszystkie TAE Gwyna mają zdarzenie do 10 s, więc długość z TAE nie mówi nic). Przesunięcie = o ile metrów animacja przesuwa Gwyna w przód.

| ID | długość | trafienie | przesunięcie | co robi | AI |
|---|---|---|---|---|---|
| 3000 | 2,17 s | 0,37 s | 2,4 m | cięcie jedną ręką (1) | otwiera combo jednoręczne (Act01) |
| 3001 | 2,17 s | 0,40 s | 2,6 m | cięcie jedną ręką (2) | 2. cios |
| 3002 | 2,33 s | 0,47 s | 2,5 m | cięcie jedną ręką (3) | 3. cios |
| 3003 | 2,33 s | 0,63 s | 3,3 m | cios oburącz z góry | koniec 3000 > 3001 > 3002 > 3003 |
| 3004 | 2,50 s | 0,60 s | 2,6 m | silne cięcie jedną ręką (w combo) | koniec combo albo przed 3005 |
| 3005 | 2,50 s | 0,63 s | 3,7 m | zamach poziomy jedną ręką | koniec 3000 > 3001 > 3004 > 3005 |
| 3006 | 3,33 s | 1,23 s | 4,8 m | **chwyt lewą ręką** (doskok z łapaniem) | Act02: 3006, potem 3023 |
| 3008 | 2,33 s | 0,80 s | 5,9 m | pchnięcie jedną ręką z wypadem | Act03: 3008 > 3009 |
| 3009 | 2,33 s | 0,57 s | 2,6 m | zamach po pchnięciu | po 3008 |
| 3010 | 2,17 s | 0,73 s | **9,2 m** | cięcie jedną ręką z długim wypadem | Act04: 3010 > 3011 |
| 3011 | 2,83 s | 0,90 s | 3,3 m | silne cięcie oburącz po wypadzie | po 3010 |
| 3012 | 2,50 s | 0,87 s | 3,0 m | cięcie oburącz (1) | otwiera combo oburęczne (Act05) |
| 3013 | 2,50 s | 0,50 s | 2,1 m | cięcie oburącz (2) | 2. cios |
| 3014 | 2,67 s | 1,00 s | 3,3 m | silne cięcie oburącz | koniec combo |
| 3015 | 2,17 s | 0,57 s | 3,2 m | pchnięcie oburącz | 3012 > 3015 |
| 3016 | 2,67 s | 0,67 s | 2,4 m | cios oburącz od dołu w górę | koniec combo |
| 3017 | 4,33 s | — | 2,2 m | bez trafień (prawdopodobnie nieużywany) | — |
| 3018 | 3,17 s | 0,87 s | **13,2 m** | cięcie oburącz z wypadem (bliższy cel) | Act06 |
| 3019 | 3,33 s | 1,03 s | **17,0 m** | cięcie oburącz z wypadem i wyskokiem (dalszy cel; miednica 3,3 m w górę) | Act07 |
| 3020 | 2,80 s | — | −5,0 m | odskok w tył | Act08 |
| 3021 | 2,83 s | 0,77 s | 2,6 m | kopnięcie w przód | Act09 |
| 3023 | — | 1,23 s | — | chwyt lewą ręką z przejściem do rzutu (wiersz „przejście do 5371”); własnego klipu nie ma | Act02 |
| 3300 | 8,67 s | 6,77 s | 7,6 m | dobicie po rzucie (1); miednica 2,4 m w górę | po udanym chwycie |
| 3310 | 8,67 s | 7,20 s | 7,0 m | dobicie po rzucie (2) | po udanym chwycie |
| 3500 | 1,67 s | — | −0,8 m | bez trafień (krok w tył albo reakcja) | — |

**Combo z AI:**
- Act01, jedną ręką: 3000 > 3001 | 3000 > 3001 > 3002 | 3000 > 3001 > 3004 | 3000 > 3001 > 3002 > 3003 | 3000 > 3001 > 3004 > 3005.
- Act05, oburącz: 3012 > 3013 > (3016 | 3014) | 3012 > 3015.
- Act03: 3008 > 3009. Act04: 3010 > 3011.
- Reakcja na akcję gracza (Interupt): combo jednoręczne albo pojedyncze 3010, 3008 lub 3012.

**Nieataki:**
- **2100** (oszołomienie po parowaniu; Gwyna da się sparować w DS1) i **2510** (ofiara riposty, ThrowParam 25370; 2200 to zwykła śmierć): baza pod posturę, raport nocy §9.
- 2000–2083: reakcje na trafienie; 2510/2511: śmierć.

## Pod rework (`nie_czytaj-na_pozniej.md`)
- Combo Gwyna mają do 4 ciosów. Trafienia są wcześnie (0,37–1,03 s), animacje krótkie (2,2–3,3 s). Jest już szybszy niż Artorias z DS1; „drewniany” jest raczej przez przewidywalne łańcuchy i brak opóźnień, nie przez tempo.
- Wypady 3010/3018/3019 (9–17 m) już zamykają dystans.
- Brakuje:
  - ataków obszarowych wymuszających skok (np. fala ognia przy 3003 albo 3014);
  - zamachów z opóźnieniem;
  - wieloetapowych combo z ER.
- Postura: 2100 i 2200 już są, więc droga 1 z §9 (DLL zleca 2100 po przełamaniu) powinna działać jak na Black Knighcie.

## Wygląd ruchów (z obrazu szkieletu, model lokalny)

Orientacyjnie: dobrze widać unoszenie i opuszczanie broni, ruch w przód / tył i skoki; kierunek zamachu i szczegóły bywają błędne, a broń w lewej ręce nie jest rysowana. Przy sprzeczności wierzyć tabeli z danych powyżej i grze.

| ID | wygląd |
|---|---|
| 3000 | Gwyn unosi prawą rękę z mieczem ponad głową, po czym wykonuje szerokie cięcie w dół na ukos, jednocześnie krocząc nogami i przemieszczając się do przodu; uderowanie przypada na okolice 2–3. panelu. W trakcie ruchu nie odwraca się w inną stronę. |
| 3001 | Boss wykonuje cięcie prawą ręką (z mieczem), zamachując bronią od góry głowy w dół na bok, przy czym robi krok nogami i rusza do naprzodu o kilka metrów. Uderzenie/mach kończy się w okolicach 2.–3. panelu, bez obrotu tułowia w stronę. |
| 3002 | Prawą ręką (czerwoną) Gwyn unosi miecz ponad głowę i wykonuje zamach w dół i do przodu, robiąc przy tym krok naprzód (porusza się o 2,5 m do przodu, bez skoku); cięcie/uderzenie przypada w panelu 2, a kolejne panele to powrót po zamachu. Obrót tułowia w stronę wroga jest niezbyt wyraźny (niepewne). |
| 3003 | Gwyn unosi prawą rękę z mieczem nad głowę, a potem gwałtownie opuszcza broń w dół, uderzając nią o ziemię w okolicach 3. panelu. Nogi robią krok naprzód i boss przemieszcza się do przodu o około 3,3 m, bez zawracania ani cofania się. |
| 3004 | Boss unosi miecz prawą ręką nad głowę, a potem wykonuje zamach w dół, robiąc krok do przodu (w całym klipie przesuwa się on do przodu o 2,6 m); zamach trafia w ziemię/utrzymuje cios w 3. panelu. Nie odwraca się — żółta strzałka kierunku stoi przez cały clip w lewo. |
| 3005 | Boss unosi broń w prawej dłoni i wykonuje szerokie cięcie (zamach) na bok, kończąc uderzenie w trzeciej klatce, gdy ostrze opada nisko przy ziemi. Podczas zamachu rozstawia nogi szeroko, robi krok i przez cały klip przemieszcza się do przodu po planszy, nie odwracając się; na końcu prostuje się i dochodzi do pozycji wyjściowej. |
| 3006 | Postać wykonuje ruch lewą (niebieską) ręką, sięgającą do przodu jak chwyt, podczas gdy prawą ręką z mieczem opuszcza broń w dół wzdłuż tułowia; nogi stawiają krok i cała figura przemieszcza się do przodu bez obrotu w stronę celu. Ruch kończy się uderzeniem w czwartym panelu. |
| 3008 | Boss wykonuje pchnięcie mieczem prawą ręką, wyprowadzając broń od siebie do przodu, przy czym robi krok (wypad) do przodu o ok. 5,9 m i lekko się obraca, po czym wraca do wyprostowanej postawy. Pchnienie kończy się (trafia) w panelu 3. |
| 3009 | Prawa ręka (czerwona) z mieczem wykonuje szeroki zamach na boki w dół ku ziemi (połknięcie/odmiatnięcie wychodzące z pchnięcia), podczas gdy zielone nogi stawiają krok i cała postać przemieszcza się do przodu o około 2,6 m, bez obrotu i bez skoku. Zamach kończy się uderzeniem w ziemię w panelu 3, po czym miecz jest powoli opuszczany, a boss wraca do pionu. |
| 3010 | Prawa ręka (czerwona) z miechem zamachuje się od nisko za plecami przez górę głowy i opada w dół, wykonując szerokie cięcie, podczas gdy nogi robią długi krok naprzód; boss wykrokowuje się do przodu po siatce i trafia w trzecim panelu, przy lekkiej zmianie kierunku (niepewne). |
| 3011 | Boss wykonuje mocne cięcie oburęczne: prawa ręka (czerwona, trzymająca miecz) zamachuje bronią od góry głowy w dół i do przodu, a nogi (zielone) robią szeroki krok naprzód, przez co cała postać przemieszcza się do przodu (wykop/krok w przód), bez obrotu w bok. Cięcie kończy się i trafia w ziemię w okolicach 3. panelu. |
| 3012 | Gwyn unosi miecz prawą ręką (z wsparciem lewej) ponad głowę, a potem wykonuje szerokie cięcie w dół z rozkrokiem nóg i wykrokiem do przodu; przez cały klip boss rusza do przodu (ok. 3 m) i nie odwraca się, a atak trafia w okolicach 3. panelu. |
| 3013 | Boss unosi miecz (prawa, czerwona ręka) nad głowę, a potem wykonuje szerokie cięcie w dół i w bok, kończąc zamach przy uderzeniu w panelu 2. Zielone nogi robią krok i cała postać przemieszcza się do przodu po planszy, bez skoku i bez zmiany kierunku. |
| 3014 | Gwyn prawą ręką unosi miecz nad głowę, a potem wykonuje oburącz mocne cięcie w dół, kończąc zamach w czwartym kadrze. Nogi robią krok naprzód i cała postać przemieszcza się do przodu o 3,3 m, bez wyraźnego obrotu (obrót niepewny). |
| 3015 | Boss unosi broń prawą ręką nad głowę, a następnie obiema dłońmi wypychają ją do przodu wykonując wypad; uderzenie kończy się na trzecim kadrze. Nogi stawiają krok wypadowy i cała postać przemieszcza się do przodu o około 3 metry, bez obrotu w bok. |
| 3016 | Boss unosi broń prawą (czerwoną) ręką z niskiej pozycji w górę, wykonując szeroki zamach nad głową (sweep w górę), a następnie opuszcza ją w dół; nogi (zielone) robią krok i cała postać przemieszcza się do przodu, bez skoku czy cofania. Zamach kończy się uderzeniem w trzecim kadru, a obrót postaci jest niepewny. |
| 3017 | Prawa ręka (czerwona) wykonuje zamach mieczem od góry nad głową w dół, ku ziemi, przy szeroko rozstawionych nogach; nogi robią krok i cała postać przemieszcza się do przodu o ok. 2,2 m, bez obrotu w bok. Zamach kończy się opuszczeniem ostrza do ziemi mniej więcej w 3.–4. panelu, po czym boss prostuje się i wypoczywa z mieczem przy boku. |
| 3018 | Boss unosi prawą rękę z mieczem nad głowę, a potem wykonuje szerokie cięcie w dół, robiąc przy tym wyraźny krok w przód (cały clip przemieszcza go do przodu o 13,2 m). Cios kończy się i trafia w okolicach 3. panelu; boss nie skacze ani nie odwraca się, jedynie wypada naprzód. |
| 3019 | Prawa (czerwona) ręka unosi miecz nad głowę podczas skoku z wykrokiem do przodu (o 17 m), a następnie gwałtownie opuszcza go w dół, wykonując szerokie cięcie; nogi są zgięte w locie i rozstawiane na szeroko przy lądowaniu, bez obrotu tułowia. Zamach kończy się i trafia w okolicy panelu 3, tuż przed lądowaniem w panelu 4. |
| 3020 | Boss unosi prawą rękę z mieczem nad głowę, a następnie gwałtownie opuszcza ją w dół i w bok, pochylając tułów i mocno zginając nogi; w trakcie tego ruchu wykonuje podskok/krok w tył, cofając się o około 5 m, bez obrotu w miejscu. Zamach kończy się mniej więcej na 4.–5. kadrze, po czym postawa wraca do pionu (dokładny moment niepewne). |
| 3021 | Boss robi krok do przodu (o 2,6 m) i wykonuje kopnięcie przednią nogą wybicaną do przodu, podczas gdy prawa ręka z bronią unosi się i opuszcza w dół wzdłuż tułowia; nie obraca się. Kopnięcie/uderzenie kończy się około 3. panelu. |
| 3300 | Boss wykonuje skok do przodu (przemieszcza się o 7,6 m do przodu), unosząc prawą ręką z bronią miecz nad głowę, a w panelu 6, będąc w powietrzu, opuszcza go w dół w kierunku ziemi. Ląduje w panelu 7 z szeroko rozstawionymi nogami, po czym w panelu 8 prostuje się; obrót tu jest niepewny. |
| 3310 | Prawa ręka (czerwona) z mieczem (pomarańczowym) unosi broń nad głowę i wykonuje zamach w dół, ku ziemi, podczas gdy lewa ręka (niebieska) unosi się w górę dla równowagi; nogi (zielone) wykonują krok do przodu, więc postać przemieszcza się naprzód po siatce (ok. 7 m), bez wyraźnego obrotu w bok. Zamach kończy się i trafia w siódmym panelu. |
| 3500 | Boss unosi miecz w prawej dłoni nad głowę (panele 1–3), a potem gwałtownie opuszcza go w dół, kończąc zamach w przybliżeniu na panelu 5–6; podczas tego robi krok w tył (cofa się o około metr), nie skacząc ani nie skręcając w stronę. Całość wygląda więc jako krótkie cofnięcie się po zamachu mieczem z góry. |
