#!/bin/bash
# pelny.sh FIRST NAME END [SEC] : one whole run of the shipped fight. FIRST 502001 (laser) / 502002 (meteors); END = win | die. The game must be running, character in the world.
cd /c/DSMod/workspace/ds1-elden-port; N=work/demon_prince/noc_2026-12-24; export PYTHONIOENCODING=utf-8; O=$N/obrazy/$2; S=${4:-120}; other=$((502001+502002-$1)); L=${ER_BIN:-dist/mods/c0000_er_engine/bin}/er_engine.log
alive(){ case "$(python work/log_tools/gra.py)" in *"running: True"*) return 0;; esac; echo "GAME GONE"; grep -a "CRASH" $L | tail -2 | cut -c1-200; exit 1; }
rm -rf "$O" "$O"_koniec; python $N/narz/mem.py flag 11410801 >/dev/null; timeout 40 python work/log_tools/warp.py "Demon Ruins: Bonfire" 1 >/dev/null; alive; python $N/narz/mem.py
timeout $((S+60)) python $N/narz/faza2.py $1 $O $S; alive; echo "--- hits"; cut -c1-150 $O/trafienia.txt | head -40
if [ "$3" = win ]; then timeout 80 python $N/narz/zwyciestwo.py $other ${O}_koniec 45; else timeout 110 python $N/narz/smierc.py ${O}_koniec 95; fi; alive; date
