#!/bin/bash
# Gọi thử một bản đồ đang chạy: bash tests/map.sh http://localhost:8080
set -euo pipefail
get() { curl -fsS --retry 15 --retry-all-errors --retry-delay 1 "$@"; }
from='{"lat":21.0285,"lon":105.8522}' to='{"lat":21.0335,"lon":105.8510}'

get "$1/" | grep -q maplibre
get "$1/config.json" | grep -q "$1/route"
get "$1/search/api?q=ho+hoan+kiem" | grep -q "Hoàn Kiếm"
get -G "$1/route/route" --data-urlencode \
  "json={\"locations\":[$from,$to],\"costing\":\"motor_scooter\",\"language\":\"vi-VN\"}" | grep -q "Rẽ"
get -G "$1/route/isochrone" --data-urlencode \
  "json={\"locations\":[$from],\"costing\":\"motor_scooter\",\"contours\":[{\"time\":2}]}" | grep -q FeatureCollection
[ "$(curl -s -o /dev/null -w '%{http_code}' "$1/route/expansion")" = 404 ]
echo "Đạt"
