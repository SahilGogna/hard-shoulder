#!/bin/bash
# Rebuilds the game from source.
#   tools/build.sh           the game: import, export, pack into web/
#   tools/build.sh all       everything from nothing: models, roads, sound, then the game
#   tools/build.sh models    or roads, sound, shaders, game: just that part
# Needs Blender 4.5 and Godot 4.4.1 (see tools/env.sh), Node 22 or later, and Google Chrome for the list of shaders.  Your own Blender and Godot settings are not touched.
cd "$(dirname "$0")/.." || exit 1
export ROOT=$PWD B=$PWD/build; source tools/env.sh
mkdir -p "$B/log" "$B/home/Library/Application Support/Godot"
JOBS=${JOBS:-6}; T0=$SECONDS

blend() {      # one Blender job, with a log
	local log="$B/log/$(echo "$*" | sed "s#$ROOT/##g" | tr ' /:' '___').txt"
	(cd "$(dirname "$1")" && HOME="$B/home" "$BLENDER" -b --factory-startup -P "$@" > "$log" 2>&1)
	if grep -q "^Traceback\|^Error" "$log"; then echo "  FAILED  $*   see $log"; return 1; fi
	echo "  $(basename "$1") ${*:3}"
}
export -f blend
crew() { xargs -P "$JOBS" -I{} bash -c 'blend {}'; }      # a list of jobs on stdin, several at a time

models() {
	echo "models"
	{
		for n in p_garage; do echo "$ROOT/blender/garage.py"; done
		for n in ironmonger kestrel wraith warden vandal stray; do echo "$ROOT/blender/bikes.py -- $n"; done
		for n in heads body:race body:race_f body:brute body:biker body:cop weapons; do echo "$ROOT/blender/riders.py -- $n"; done
		for n in coast desert city snow common logo; do echo "$ROOT/blender/props.py -- $n"; done
		for n in semi bus camper boxtruck van muscle sedan hatch pickup patrolcar; do echo "$ROOT/blender/vehicles.py -- $n"; done
	} | crew
}
roads() { echo "roads"; for n in saltback kiln mercy widow; do echo "$ROOT/blender/tracks.py -- $n"; done | crew; }
sound() {
	echo "sound"; mkdir -p "$B/snd"
	{
		for n in mercy saltback kiln widow title stings; do echo "$ROOT/sound/songs.py -- $B/snd $n"; done
		for n in engines loops crowd voices hits things; do echo "$ROOT/sound/fx.py -- $B/snd $n"; done
	} | crew
}
game() {
	echo "game"
	local set="$B/home/Library/Application Support/Godot/editor_settings-4.4.tres" out="$B/game"
	[ -f "$set" ] || printf '[gd_resource type="EditorSettings" format=3]\n\n[resource]\nfilesystem/on_save/compress_binary_resources = false\n' > "$set"      # tools/squeeze.mjs packs better than Godot does
	rm -rf "$out"; mkdir -p "$out/font"
	local f more
	for f in godot/models/*.glb; do      # without these, Godot adds tables this game never reads and the download grows by half
		[ -f "$f.import" ] && continue
		more=""; case "$f" in */t_*) more=$'meshes/generate_lods=false\nmeshes/force_disable_compression=true\n' ;; esac      # roads are cut into distances already
		printf '[remap]\n\nimporter="scene"\n\n[params]\n\nmeshes/ensure_tangents=false\nmeshes/create_shadow_meshes=false\ngltf/naming_version=1\n%s' "$more" > "$f.import"
	done
	(cd godot && HOME="$B/home" "$GODOT" --headless --import > "$B/log/import.txt" 2>&1; HOME="$B/home" "$GODOT" --headless --export-release Web ../build/game/index.html > "$B/log/export.txt" 2>&1)
	grep -hE "SCRIPT ERROR|SHADER ERROR|Parse Error|Export template|not found" "$B/log/import.txt" "$B/log/export.txt" | sort -u | head
	[ -f "$out/index.pck" ] || { echo "  FAILED  the export, see $B/log/export.txt"; return 1; }
	if ls "$B"/snd/*.mp3 > /dev/null 2>&1; then python3 sound/pack.py "$B/snd" "$out/audio"; else cp -R web/audio "$out/audio"; fi
	cp shell/sound.js shell/unpack.js shell/licences.txt "$out/"
	cp godot/fonts/CooperHewitt-HeavyItalic.otf "$out/font/heavyi.otf"; cp godot/fonts/CooperHewitt-BoldItalic.otf "$out/font/boldi.otf"; cp godot/fonts/CooperHewitt-OFL.txt "$out/font/OFL.txt"
	[ -f shell/shaders.bin ] && cp shell/shaders.bin "$out/"
	node tools/squeeze.mjs "$out" web || return 1
	if [ ! -f shell/shaders.bin ] || [ -n "$(find godot/shaders -newer shell/shaders.bin -name '*.gdshader*' ! -name '*.uid')" ]; then shaders; fi
}
shaders() {      # plays the finished game in Chrome to list every shader it uses, so the page can have them ready early
	echo "shaders"
	[ -f web/index.html ] || { echo "  build the game first"; return 1; }
	if node tools/shaders.mjs web shell/shaders.bin; then cp shell/shaders.bin "$B/game/" && node tools/squeeze.mjs "$B/game" web
	else echo "  no new list: the game still works, but somebody's first start takes some seconds longer"; fi
}
for step in ${@:-game}; do
	case $step in
		all) models; roads; sound; game ;;
		models|roads|sound|shaders|game) $step ;;
		*) sed -n 2,7p "$0"; exit 1 ;;
	esac
done 2>&1 | grep -v "npmrc\|globalconfig\|nvm use"
echo "finished in $((SECONDS - T0)) s"
