#!/bin/bash
# start.sh LAUNCHER.bat : starts the game only while this session holds it (gra.py). On 24 Dec a start sent beside a refused "take" ran a second copy over another session's test.
cd /c/DSMod/workspace/ds1-elden-port; export PYTHONIOENCODING=utf-8
case "$(python work/log_tools/gra.py)" in *"held by demon-prince"*"running: False"*) exec python work/log_tools/dsr_start.py "$1";; *) echo "NOT STARTED: $(python work/log_tools/gra.py)"; exit 1;; esac
