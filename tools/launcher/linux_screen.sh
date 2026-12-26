#!/usr/bin/env bash
# The real window on a (virtual) screen: opened, clicked with the mouse, a key pressed; pictures of the screen into $2.
# Uses the made-up computer of test_linux.py --only-lab. Linux only (xvfb-run, xdotool, ImageMagick).
set -eu
launcher="$(realpath "$1")"; mkdir -p "$2"; shots="$(realpath "$2")"; work="$(mktemp -d)"
here="$(cd "$(dirname "$0")" && pwd)"
python3 "$here/test_linux.py" --launcher "$launcher" --work "$work/lab" --only-lab
export HOME="$work/lab/home" ER_PACKAGE="$work/lab/home/Games/ER-Inspired_DSR_Remake_v9.9.9" LANG=pl_PL.UTF-8 PATH="$work/lab/bin:$PATH"
"$launcher" & pid=$!
id="$(timeout 40 xdotool search --sync --onlyvisible --name 'ER-Inspired DSR Remake' | head -n 1)"
sleep 4
click() { xdotool mousemove --window "$id" "$1" "$2" click "${3:-1}"; sleep 1.2; }
import -window root "$shots/screen_1_start.png"
click 900 434                                        # "It is there"
import -window root "$shots/screen_2_keys.png"
click 343 414; xdotool key --window "$id" c; sleep 1      # roll: press C
import -window root "$shots/screen_3_key_c.png"
click 58 258                                         # settings
import -window root "$shots/screen_4_settings.png"
click 34 147; click 797 615; sleep 2                      # play page, Save
import -window root "$shots/screen_5_saved.png"
click 911 615; sleep 3                                    # Play
import -window root "$shots/screen_6_play.png"
keys="$HOME/.local/share/Steam/steamapps/compatdata/570940/pfx/drive_c/users/steamuser/AppData/Local/FromSoftware/NBGI/DarkSouls/DarkSoulsKeys.ini"
kill "$pid" 2>/dev/null || true
grep -m1 "ACTION_Action_BackStep = " "$keys"; ls -la "$ER_PACKAGE"; cat "$work/lab/steam.log" 2>/dev/null || echo "steam was not asked"
grep -q "ACTION_Action_BackStep = 46" "$keys" || { echo "the pressed key did not reach the game's settings"; exit 1; }
grep -q "steam://rungameid/570940" "$work/lab/steam.log" || { echo "Play did not reach Steam"; exit 1; }
