#!/bin/bash
# lab_start.sh : starts the lab build, drains the lava, warps to the arena, AI off, Prince skin
cd /c/DSMod/workspace/ds1-elden-port; N=work/demon_prince/noc_2026-12-24; export PYTHONIOENCODING=utf-8
python work/log_tools/dsr_start.py demon_prince_noc_lab.bat; python $N/narz/mem.py flag 11410801 >/dev/null; timeout 40 python work/log_tools/warp.py "Demon Ruins: Bonfire" 1 >/dev/null; for f in 11415994 11415998; do python $N/narz/mem.py flag $f >/dev/null; done; sleep 1
