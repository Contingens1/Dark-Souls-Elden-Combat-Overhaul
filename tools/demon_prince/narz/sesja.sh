#!/bin/bash
# sesja.sh lab|LAUNCHER.bat "COMMAND" ... : waits for the game (gra.py), starts it, runs the commands one after another ($N = the work folder), closes its own game and frees the hold at once.
cd /c/DSMod/workspace/ds1-elden-port; export N=work/demon_prince/noc_2026-12-24 PYTHONIOENCODING=utf-8 PYTHONNET_CORECLR_RUNTIME_CONFIG='C:\DSMod\tools\net10.runtimeconfig.json'; W=$1; shift
for i in $(seq 1 30); do python work/log_tools/gra.py take demon-prince 20 && break; [ $i = 30 ] && exit 1; sleep 4; done
if [ "$W" = lab ]; then S=$(bash $N/narz/lab_start.sh); else S=$(bash $N/narz/start.sh "$W"); fi; echo "$S"; P=$(echo "$S" | grep -oE "in game.*pid [0-9]+" | grep -oE "[0-9]+$")
if [ -n "$P" ]; then for c in "$@"; do echo "## $(date +%H:%M:%S) $c"; bash -c "$c" 2>&1 | tail -12 | cut -c1-200; done; taskkill //PID $P //F; sleep 1; fi
python work/log_tools/gra.py free demon-prince; date +%H:%M:%S
