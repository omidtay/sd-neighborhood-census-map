#!/bin/bash
# Double-click to serve the San Diego map and open it in the browser.
cd "$(dirname "$0")"
PORT=8777
URL="http://127.0.0.1:${PORT}/sd_census_neighborhoods_map.html"
echo "Serving $(pwd)"
echo "Map: $URL"
python3 -m http.server "$PORT" --bind 127.0.0.1 &
SRV=$!
sleep 1
open "$URL"
echo "Server PID $SRV — press Ctrl+C to stop."
wait $SRV
