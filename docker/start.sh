# Chạy các service trong một container. Một service dừng thì cả container dừng, để Docker khởi động lại.
trap 'kill $(jobs -p) 2>/dev/null; wait; exit 0' TERM INT
martin --listen-addresses 127.0.0.1:3000 /w/tiles/vietnam.mbtiles --font /w/fonts &
tachyon serve --data /w/search --listen 127.0.0.1:8789 --cors-origin '*' &
if [ "$ROUTE" != off ]; then
  RUST_LOG=warn itinera serve --graph /w/route/graph.bin --bind 127.0.0.1:5000 &
  # Itinera chuẩn bị chỉ mục ở lần hỏi đầu, mất khoảng 10 giây. Hỏi trước để người dùng khỏi chờ.
  (
    for _ in {1..60}; do
      sleep 2
      { exec 3<>/dev/tcp/127.0.0.1/5000; } 2>/dev/null || continue
      printf 'GET /route?from=21.0285,105.8542&to=21.0245,105.8412 HTTP/1.0\r\nHost: localhost\r\n\r\n' >&3
      cat <&3 >/dev/null
      break
    done &
  )
fi
caddy run --config /w/Caddyfile &
wait -n
code=$?
echo "Một service đã dừng (mã $code). Mã 137 thường là do hết RAM: tăng bộ nhớ cho Docker, hoặc tắt chỉ đường bằng -e ROUTE=off." >&2
kill $(jobs -p) 2>/dev/null
exit 1
