#!/bin/bash
# start.sh LAUNCHER.bat : starts the game only while this session holds it (gra.py). On 24 Dec a start sent beside a refused "take" ran a second copy over another session's test.
# HOLD=gracz: started by the player himself while the game is reserved for him (GRACZ/uruchom/laser_na_zywo.bat)
cd /c/DSMod/workspace/ds1-elden-port; export PYTHONIOENCODING=utf-8
case "$(python work/log_tools/gra.py)" in *"held by ${HOLD:-demon-prince}"*"running: False"*) [ -n "$DRY" ] && { echo "would start $1"; exit 0; }; exec python work/log_tools/dsr_start.py "$1";; *) echo "NOT STARTED: $(python work/log_tools/gra.py)"; exit 1;; esac
