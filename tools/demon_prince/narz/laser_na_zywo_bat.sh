#!/bin/bash
# laser_na_zywo_bat.sh : runs the player's launcher GRACZ/uruchom/laser_na_zywo.bat once exactly like his double click (through Explorer), presses its keys, closes the game; the launcher must end by itself and free the hold
cd /c/DSMod/workspace/ds1-elden-port; export PYTHONIOENCODING=utf-8; N=work/demon_prince/noc_2026-12-24; R=$N/work/laser/na_zywo.txt
run(){ case "$(python work/log_tools/gra.py)" in *"running: True"*) return 0;; esac; return 1; }
case "$(python work/log_tools/gra.py)" in *"held by gracz"*) echo "NOT STARTED: the game is reserved for the player, ask first"; exit 1;; esac   # no waiting: the loop below would start the game by itself when the hold runs out
OK=; for i in $(seq 1 60); do if python work/log_tools/gra.py take demon-prince 15; then sleep 6; if ! run && timeout 100 python work/log_tools/idle.py ${IDLE:-60}; then OK=1; break; fi; python work/log_tools/gra.py free demon-prince; sleep 60; fi; sleep 3; done; [ -z "$OK" ] && exit 1
rm -f $R; explorer.exe 'GRACZ\uruchom\laser_na_zywo.bat'
for i in $(seq 1 75); do [ -f $R ] && break; sleep 2; done; [ -f $R ] && echo "viewer ready after $((i * 2)) s" || echo "NOT READY"; sleep 2
python - <<'P'
import sys, time; sys.path.insert(0, "work/log_tools"); import dsr_drive as d
k = lambda c: d.main(f"down CTRL;sleep 60;tap {c} 90;sleep 60;up CTRL"); d.VK["BACK"] = 8; O = "work/demon_prince/noc_2026-12-24/obrazy/film/bat"; s = lambda n: d.shot(d.window(), f"{O}{n}.jpg", 1280)
s(0); k("UP"); time.sleep(2.35); s(1); time.sleep(3); k("RIGHT"); time.sleep(.5); k("UP"); time.sleep(2.35); s(2); time.sleep(2); k("LEFT"); time.sleep(.4); s(3); k("BACK")
P
sleep 2; P=$(tasklist //FI "IMAGENAME eq DarkSoulsRemastered.exe" //FO CSV //NH | cut -d'"' -f4); echo "closing game pid $P"; taskkill //PID $P //F; sleep 9; python work/log_tools/gra.py; date +%H:%M:%S
