#!/bin/bash
# kolejka.sh NAME : waits for the game (gra.py), then two meteor fights of the shipped build: NAMEg = player stands, NAMEo = player answers with one roll / sprint; closes its own game and frees the hold.
cd /c/DSMod/workspace/ds1-elden-port; N=work/demon_prince/noc_2026-12-24; export PYTHONIOENCODING=utf-8; O=$N/obrazy
for i in $(seq 1 25); do python work/log_tools/gra.py take demon-prince 20 && break; [ $i = 25 ] && exit 1; sleep 5; done
date; S=$(bash $N/narz/start.sh demon_prince_noc.bat) || { echo "$S"; python work/log_tools/gra.py free demon-prince; exit 1; }; echo "$S"; P=$(echo "$S" | grep -oE "pid [0-9]+" | grep -oE "[0-9]+")
bash $N/narz/pelny.sh 502002 ${1}g win 80 > $O/${1}g.txt 2>&1; tail -1 $O/${1}g.txt
python $N/narz/mem.py flag 11410801 >/dev/null; timeout 40 python work/log_tools/warp.py "Demon Ruins: Bonfire" 1 >/dev/null
timeout 150 python $N/narz/faza2.py 502002 $O/${1}o 88 > $O/${1}o.txt 2>&1 & timeout 105 python $N/narz/odruch.py 502001 92 > $O/${1}o_klawisze.txt 2>&1; wait
timeout 60 python $N/narz/zwyciestwo.py 502001 $O/${1}o_koniec 20 > $O/${1}o_koniec.txt 2>&1; tail -1 $O/${1}o_koniec.txt
taskkill //PID $P //F; sleep 1; python work/log_tools/gra.py free demon-prince; date
