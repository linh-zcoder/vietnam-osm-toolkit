# Chạy các service trong một container. Một service dừng thì cả container dừng, để Docker khởi động lại.
trap 'kill $(jobs -p) 2>/dev/null; wait; exit 0' TERM INT
for s in $SERVICES; do
  case $s in
    tiles) martin --listen-addresses 127.0.0.1:3000 /w/tiles/vietnam.mbtiles --font /w/fonts & ;;
    search) tachyon serve --data /w/search --listen 127.0.0.1:8789 & ;;
    route)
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
      ) ;;
    *) echo "Không có service '$s'. Chọn trong: tiles search route" >&2; exit 1 ;;
  esac
done
caddy run --config /w/Caddyfile &
wait -n
echo "Một service đã dừng (mã $?). Mã 137 thường là do hết RAM: tăng bộ nhớ cho Docker, hoặc bỏ chỉ đường bằng -e SERVICES='tiles search'." >&2
kill $(jobs -p) 2>/dev/null
exit 1
