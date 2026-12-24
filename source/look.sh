#!/bin/bash
# look.sh OUT "name|page|WxH[|light]" ... : pictures of the pages in a browser without a window; each browser ends when its picture is there.
O=$1; shift; mkdir -p "$O"; C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; R=$(cd "$(dirname "$0")/.." && pwd); W=$(mktemp -d)
/opt/homebrew/bin/python3 -m http.server 8931 --bind 127.0.0.1 --directory "$R" > "$O/server.log" 2>&1 & H=$!; sleep 0.6
one() { IFS='|' read -r n p s d <<< "$1"; f=$O/$n.png; [ -e "$f" ] && mv "$f" "$W/$n.old.png"
  "$C" --headless=new --disable-gpu --no-first-run --user-data-dir="$W/$n" --hide-scrollbars --force-device-scale-factor=${SCALE:-1} --window-size=${s/x/,} --blink-settings=preferredColorScheme=$([ "$d" = light ] && echo 1 || echo 0) --virtual-time-budget=2500 --screenshot="$f" "http://127.0.0.1:8931/kovan-z/$p" > /dev/null 2>&1 & local P=$!
  for i in $(seq 160); do [ -s "$f" ] && break; sleep 0.25; done; sleep 0.4; kill $P 2>/dev/null; wait $P 2>/dev/null; [ -s "$f" ] && echo "$n" || echo "NO PICTURE $n"; }
for x in "$@"; do one "$x" & done; for j in $(jobs -p); do [ $j = $H ] || wait $j; done; kill $H; wait $H 2>/dev/null; grep -E '" (404|500) ' "$O/server.log" | sort -u | head -5
