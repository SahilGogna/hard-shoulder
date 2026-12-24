#!/bin/bash
# Finds Blender and Godot 4.4.x. Override with BLENDER=... GODOT=... if yours live somewhere else.
first() { for f in "$@"; do [ -x "$f" ] && { echo "$f"; return; }; done; }
export BLENDER="${BLENDER:-$(first /Applications/Blender.app/Contents/MacOS/Blender /private/tmp/rrtools/Blender.app/Contents/MacOS/Blender)}"
export GODOT="${GODOT:-$(first /Applications/Godot.app/Contents/MacOS/Godot /private/tmp/tarmac-tools/Godot.app/Contents/MacOS/Godot /private/tmp/lightbuild/Godot.app/Contents/MacOS/Godot)}"
