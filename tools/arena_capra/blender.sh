#!/bin/sh
# blender.sh NAME PREFIX "cams" [options] : podglad.py in Blender with a throw-away profile. Never start Blender with --factory-startup on the user's profile: it removes the add-on packages in extensions/.local.
export BLENDER_USER_RESOURCES="${TMPDIR:-/tmp}/arena_blender_profile"; mkdir -p "$BLENDER_USER_RESOURCES"
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P "$(dirname "$0")/podglad.py" -- "$@" 2>&1 | grep "RENDER\|Error\|error"
