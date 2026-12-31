set -e
U=http://localhost:8080
for i in $(seq 30); do curl -sf -o /dev/null $U/route/status && break; sleep 2; done
c() { curl -sf --retry 3 "$@"; }
c -o /dev/null $U/; c $U/config.json
c -o /dev/null $U/tiles/style/vietnam
echo "tile: $(c $U/tiles/vietnam/5/25/14 | wc -c) byte"
c "$U/search/api?q=hoang+sa&limit=1" | grep -o 'Đặc khu Hoàng Sa' | head -1
c "$U/search/api?q=ho+hoan+kiem&limit=1" | grep -o '"name":"[^"]*"' | head -1
c -G $U/route/route --data-urlencode 'json={"locations":[{"lat":21.0285,"lon":105.8542},{"lat":10.7769,"lon":106.7009}],"costing":"motor_scooter","language":"vi-VN"}' | grep -o '"instruction":"[^"]*"' | sed -n 2p
c -G $U/route/isochrone --data-urlencode 'json={"locations":[{"lat":21.0285,"lon":105.8542}],"costing":"motor_scooter","contours":[{"time":15}]}' | head -c 40; echo
docker stats --no-stream --format '{{.Name}} {{.MemUsage}}'
