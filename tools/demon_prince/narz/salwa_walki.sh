#!/bin/bash
# salwa_walki.sh NAME:MODE ... : for every pair one second phase in the meteor order, comets followed by salwa_bitwa.py (MODE = stand, run, rollD150, mash ...), filmed; the game must be running
cd /c/DSMod/workspace/ds1-elden-port; N=work/demon_prince/noc_2026-12-24; export PYTHONIOENCODING=utf-8; O=$N/obrazy
for v in "$@"; do n=${v%%:*}; python $N/narz/mem.py flag 11410801 >/dev/null; timeout 40 python work/log_tools/warp.py "Demon Ruins: Bonfire" 1 >/dev/null; rm -rf $O/$n
  python $N/narz/walka_film.py film $n 128 & timeout 145 python $N/narz/salwa_bitwa.py ${v#*:} 112 > $N/work/salwa/$n.txt 2>&1 & timeout 160 python $N/narz/faza2.py 502002 $O/$n 104 > $O/$n.txt 2>&1; touch $O/film/w_$n.STOP; wait; echo "== $n"; cut -c1-230 $N/work/salwa/$n.txt; done
