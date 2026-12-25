# Demon Prince (c5020) test pack: effects, bullets and in-game checks

Saved copy of the scripts written on 2026-12-24. They are **not** part of the port chain yet: the pack itself (game files, effects, pictures) lives only on the
author's computer in `work/demon_prince/noc_2026-12-24/`, which git ignores. The scripts find their data relative to that folder, so to run them put
`narz/`, `scripts/` and `build.py` back there; `port_scripts.patch` is the difference against `work/demon_prince/scripts/` (the port before that night).

| Group | Files |
|---|---|
| Effects (FXR1 written from our own layer descriptions) | `narz/fxr.py` (builder), `narz/efekty.py` (all effects; `ship`, `lab`, `swap`, `kand`), `narz/pakuj.py` (binder), `narz/ds3_lista.py` (what a DS3 effect consists of) |
| Bullets, attacks, effect cues | `scripts/c5020_noc.py`, `scripts/step4d_noc_tae.py` |
| Dry checks before starting the game | `narz/kontrola.py`, `narz/flagi_kont.py`, `narz/zgodnosc2.py`, `narz/tae_lista.py`, `narz/wolne_id.py` |
| Whole fight, hands off | `narz/start.sh` (starts the game only while this session holds it), `narz/kolejka.sh` (waits for the game, two fights), `narz/pelny.sh` (order of kills, victory or death), `narz/faza1.py`, `narz/faza2.py`, `narz/zwyciestwo.py`, `narz/smierc.py`, `narz/odruch.py` (a player who answers every attack with one roll) |
| Lab build, one attack at a time | `narz/lab_build.py`, `narz/lab_start.sh`, `narz/lab.py`, `narz/przewrot.py` (does one roll avoid it), `narz/zasieg.py` (reach), `narz/trucizna.py`, `narz/plomien_ciala.py` |
| Dodging a meteor | `narz/meteor_punkt.py`: reads the flying bullets from memory, finds the fixed landing points of a demon without a target, puts the player there: standing and one roll with four leads |
| Comets of the hanging orbs, meteors under rock | `narz/salwa_tor.py` (every comet read from memory: start, path, distance from the player, HP lost; player stands / runs / rolls with a given lead / keeps pressing roll), `salwa_bitwa.py` + `salwa_walki.sh` (the same in the shipped fight), `salwa_podsumowanie.py` (totals), `meteor_tor.py` (both legs of every meteor), `wiersz.py` (any param row in memory). They replace `salwa_test.py` / `salwa_walka.py` |
| A lab with a real target | `lab_build.py walka` + `sesja.sh walka` (launcher `GRACZ/uruchom/demon_prince_noc_lab_walka.bat`): the shipped fight plus clips on demand. In the plain lab the demon never takes a target and aimed bullets fly straight ahead of him |
| Combined test pack | `narz/wspolna.py` (`kolizje` lists ID collisions, `buduj` puts our steps on top of the other packs' files, `sprawdz` proves nothing of theirs changed), `narz/inni.py` (Firesage and Kaiden in the same pack), `narz/test7b.py` |
| Finding the effect that paints the screen | `narz/kolory.py` (false colours), `narz/zolte.py`, `narz/zolte2.py`, `narz/podmien.py` (swap in the running game) |
| Stronger looks of the laser | `narz/laser_warianty.py` (looks A-D, eight effects each under their own IDs, all in one lab pack), `narz/laser_plansza.py` (switches them in the running game, same three cameras), `narz/plansza_lasera.py` (boards), `narz/siatka2.py` |
| `narz/laser_warstwy.py`, `tekstury_wlasne.py`, `laser_film.py`, `plansza_warstw.py`, `podglad_wiazek.py`, `laser_na_zywo.py`, `efekty_warstwy.py`, `efekty_film.py`, `klatki_podglad.py` | layered lasers E-L with own textures, 60 fps lab films, preview board, offline beam preview, live viewer, richer meteor / claws / poison, frames for the player's page |
| `narz/wybor.py` | puts the chosen version of laser / meteor / claws / poison into any CommonEffects binder and is the way back to every earlier version; `lab_sfx.py` rebuilds the lab, `walki_wybor.sh` + `walka_film.py` film whole fights, `na_sucho.py` = dry run of the live viewer, `salwa_walka.py` = where the volley of the orbs goes in a real fight |
| `narz/sprawdz_paczke.py`, `wspolna_na_sucho.py`, `po_zgodzie.sh` | is the pack whole and equal to its sources (after a crash or a power cut); dry build of the combined pack in a scratch folder; everything that still has to run in the game, one command |
| Pictures | `narz/nagraj.py`, `narz/arkusz.py`, `narz/siatka.py`, `narz/zestaw.py` (DS3 beside ours), `narz/klipy.py` (which clip when), `narz/obok.py` |

Rebuild: `python build.py step4b step4d step5 step4c step8`, `python narz/efekty.py ship`, `python narz/efekty.py swap`, then `python build.py step9a step9b`.
Values marked GUESS in the code were chosen by eye.
