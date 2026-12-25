#!/bin/bash
# laser_na_zywo_bat.sh : runs the player's launcher GRACZ/uruchom/laser_na_zywo.bat once as he would, presses its keys, closes the game it started; the launcher must end by itself and free the hold
cd /c/DSMod/workspace/ds1-elden-port; export PYTHONIOENCODING=utf-8; N=work/demon_prince/noc_2026-12-24; L=$N/work/laser/bat.log; : > $L
run(){ case "$(python work/log_tools/gra.py)" in *"running: True"*) return 0;; esac; return 1; }
OK=; for i in $(seq 1 40); do if python work/log_tools/gra.py take demon-prince 25; then sleep 8; if ! run && timeout 340 python work/log_tools/idle.py 300; then OK=1; break; fi; python work/log_tools/gra.py free demon-prince; sleep 90; fi; sleep 3; done; [ -z "$OK" ] && exit 1
MSYS_NO_PATHCONV=1 cmd /c "GRACZ\\uruchom\\laser_na_zywo.bat" > $L 2>&1 < /dev/null & B=$!
for i in $(seq 1 75); do grep -q gotowe $L && break; sleep 2; done; sleep 2; cat $L
python - <<'P'
import sys, time; sys.path.insert(0, "work/log_tools"); import dsr_drive as d
k = lambda c: d.main(f"down CTRL;sleep 60;tap {c} 90;sleep 60;up CTRL"); d.VK["BACK"] = 8
k("RIGHT"); time.sleep(.5); k("UP"); time.sleep(2.5); d.shot(d.window(), "work/demon_prince/noc_2026-12-24/obrazy/film/bat.jpg", 1280); k("BACK")
P
sleep 2; P=$(tasklist //FI "IMAGENAME eq DarkSoulsRemastered.exe" //FO CSV //NH | cut -d'"' -f4); echo "closing game pid $P"; taskkill //PID $P //F; for i in 1 2 3 4 5 6 7 8; do kill -0 $B 2>/dev/null || break; sleep 2; done; kill -0 $B 2>/dev/null && echo "LAUNCHER STILL RUNNING" || echo "launcher ended"; python work/log_tools/gra.py; date +%H:%M:%S
