#!/bin/bash
# walki_wybor.sh NAME FIRST [BAT] : a whole fight of the pack, filmed: the pair (45 s, poison), then FIRST falls (502001 = laser, 502002 = meteors), the second phase to the victory. The game must be running.
cd /c/DSMod/workspace/ds1-elden-port; N=work/demon_prince/noc_2026-12-24; export PYTHONIOENCODING=utf-8; O=$N/obrazy; other=$((502001+502002-$2)); n=$1
python $N/narz/mem.py flag 11410801 >/dev/null; timeout 40 python work/log_tools/warp.py "Demon Ruins: Bonfire" 1 >/dev/null
python $N/narz/walka_film.py film ${n}p 62 & timeout 90 python $N/narz/faza1.py $O/${n}p 55 | tail -1; wait; python $N/narz/mem.py flag 11410801 >/dev/null; timeout 40 python work/log_tools/warp.py "Demon Ruins: Bonfire" 1 >/dev/null; rm -rf $O/${n}w ${O}/${n}w_koniec
python $N/narz/walka_film.py film ${n}w 150 & timeout 180 python $N/narz/faza2.py $2 $O/${n}w 118 > $O/${n}w.txt 2>&1; tail -3 $O/${n}w.txt | cut -c1-150; touch $O/film/w_${n}w.STOP; wait
timeout 80 python $N/narz/zwyciestwo.py $other $O/${n}w_koniec 45 | tail -4 | cut -c1-200
