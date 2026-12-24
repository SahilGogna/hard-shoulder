#!/bin/bash
# Double-click me. Serves the game to your own browser only, and stops when you close this window.
cd "$(dirname "$0")/web" || exit 1
PORT=${PORT:-8420}
while lsof -nP -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; do PORT=$((PORT + 1)); done
URL="http://localhost:$PORT/"
if command -v python3 >/dev/null 2>&1 && python3 -c '' 2>/dev/null; then
	python3 ../tools/serve.py $PORT & SRV=$!
elif command -v node >/dev/null 2>&1; then
	node ../tools/serve.mjs $PORT & SRV=$!
else
	echo "This needs Python 3 or Node to be installed."; read -r -p "Press Return to close."; exit 1
fi
trap 'kill $SRV 2>/dev/null' EXIT INT TERM HUP
for _ in $(seq 40); do curl -s -o /dev/null "$URL" && break; sleep 0.1; done
echo; echo "  HARD SHOULDER is running at $URL"; echo "  Close this window (or press Ctrl+C) when you have finished playing."; echo
[ -z "$NO_OPEN" ] && open "$URL"
wait $SRV
