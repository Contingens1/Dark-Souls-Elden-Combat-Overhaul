#!/bin/bash
# sesja.sh lab|walka|LAUNCHER.bat "COMMAND" ... : waits for the game (gra.py), starts it, runs the commands one after another ($N = the work folder), closes its own game and frees the hold at once.
cd /c/DSMod/workspace/ds1-elden-port; export N=work/demon_prince/noc_2026-12-24 PYTHONIOENCODING=utf-8 PYTHONNET_CORECLR_RUNTIME_CONFIG='C:\DSMod\tools\net10.runtimeconfig.json'; W=$1; shift
case "$W" in wszystko_proba*) export ER_BIN=dist/mods/wszystko_proba/bin;; esac   # the combined pack has its own log; dsr_start.py waits for its line there
game(){ case "$(python work/log_tools/gra.py)" in *"running: True"*) return 0;; esac; return 1; }
case "$(python work/log_tools/gra.py)" in *"held by gracz"*) echo "NOT STARTED: the game is reserved for the player, ask first"; exit 1;; esac   # no waiting: the loop below would start the game by itself when the hold runs out
OK=; for i in $(seq 1 60); do   # Hold first, then look for a person: key presses simulated by other sessions reset the idle time too, so waiting for it beside their running games never ends (12-25). With the hold taken and no game running only a person is left.
  if python work/log_tools/gra.py take demon-prince 28; then for k in 1 2 3 4 5; do game || { OK=1; break; }; sleep 4; done   # a game still running after 20 s belongs to somebody
    if [ -n "$OK" ]; then timeout $((${IDLE:-300} + 40)) python work/log_tools/idle.py ${IDLE:-300} && break; OK=; echo "$(date +%H:%M:%S) somebody is at the keyboard"; fi
    python work/log_tools/gra.py free demon-prince; sleep 90; fi; sleep 3; done; [ -z "$OK" ] && exit 1
if [ "$W" = lab ]; then S=$(bash $N/narz/lab_start.sh); elif [ "$W" = walka ]; then S=$(bash $N/narz/start.sh demon_prince_noc_lab_walka.bat); python $N/narz/mem.py flag 11410801 >/dev/null; timeout 40 python work/log_tools/warp.py "Demon Ruins: Bonfire" 1 >/dev/null; sleep 1; else S=$(bash $N/narz/start.sh "$W"); fi; echo "$S"; P=$(echo "$S" | grep -oE "in game.*pid [0-9]+" | grep -oE "[0-9]+$")
if [ -n "$P" ]; then for c in "$@"; do echo "## $(date +%H:%M:%S) $c"; bash -c "$c" 2>&1 | tail -12 | cut -c1-200; done; taskkill //PID $P //F; sleep 1; fi
python work/log_tools/gra.py free demon-prince; date +%H:%M:%S
