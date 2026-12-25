#!/bin/bash
# salwa_walki.sh ANGLE ... : for every value one second phase in the meteor order with homingAngle of the volley set in memory (salwa_walka.py); the game must be running
cd /c/DSMod/workspace/ds1-elden-port; N=work/demon_prince/noc_2026-12-24; export PYTHONIOENCODING=utf-8; O=$N/obrazy
for v in "$@"; do python $N/narz/mem.py flag 11410801 >/dev/null; timeout 40 python work/log_tools/warp.py "Demon Ruins: Bonfire" 1 >/dev/null; rm -rf $O/sal$v
  python $N/narz/walka_film.py film sal$v 118 & timeout 130 python $N/narz/salwa_walka.py $v 104 & timeout 150 python $N/narz/faza2.py 502002 $O/sal$v 92 > $O/sal$v.txt 2>&1; touch $O/film/w_sal$v.STOP; wait; done
