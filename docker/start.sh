# Chạy các service trong một container. Một service dừng thì cả container dừng, để Docker khởi động lại.
trap 'kill $(jobs -p) 2>/dev/null; wait; exit 0' TERM INT
for s in $SERVICES; do
  case $s in
    tiles) martin --listen-addresses 127.0.0.1:3000 /w/tiles/vietnam.mbtiles --font /w/fonts & ;;
    search) tachyon serve --data /w/search --listen 127.0.0.1:8789 & ;;
    route) bash /w/valhalla.sh serve /w/route/valhalla.tar & ;;
    *) echo "Không có service '$s'. Chọn trong: tiles search route" >&2; exit 1 ;;
  esac
done
caddy run --config /w/Caddyfile &
wait -n
echo "Một service đã dừng (mã $?). Mã 137 thường là do hết RAM." >&2
kill $(jobs -p) 2>/dev/null
exit 1
