#!/bin/bash
# po_zgodzie.sh : everything of the Demon Prince pack that still has to run in the game, one command, about 7 minutes. Start it only after the player said yes; while the game is reserved for him it stops at once.
# 1. the whole fight with the final "dragon fire" laser to the victory, filmed (the recording wybE of 25 December was lost in the power cut), 2. what the demons did and every hit, 3. new crashes in the engine log.
cd /c/DSMod/workspace/ds1-elden-port; N=work/demon_prince/noc_2026-12-24; L=dist/mods/c0000_er_engine/bin/er_engine.log; export PYTHONIOENCODING=utf-8
case "$(python work/log_tools/gra.py)" in *"held by gracz"*) echo "NOT STARTED: the game is reserved for the player, ask first"; exit 1;; esac
a=$(grep -ac CRASH $L); IDLE=${IDLE:-60} bash $N/narz/sesja.sh demon_prince_noc.bat "bash $N/narz/walki_wybor.sh wybE 502001" 2>&1 | tee $N/work/laser/walkaE.log
python $N/narz/walka_film.py spis wybEw wybEw | cut -c1-900; echo "crashes in the log before $a, after $(grep -ac CRASH $L)"
