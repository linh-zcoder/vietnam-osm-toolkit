#!/bin/bash
# Dùng cho cả `osmvn map` lẫn Dockerfile.
#   valhalla.sh build FILE.osm.pbf KẾT_QUẢ.tar THƯ_MỤC_TẠM
#   valhalla.sh serve FILE.tar
set -e
if [ "$1" = build ]; then
  tmp=$4
  rm -rf "$tmp"
  mkdir -p "$tmp"
  valhalla_build_config --mjolnir-tile-dir "$tmp/tiles" --mjolnir-tile-extract "$3" \
    --mjolnir-admin "$tmp/admin.sqlite" >"$tmp/valhalla.json"
  valhalla_build_admins -c "$tmp/valhalla.json" "$2"
  valhalla_build_tiles -c "$tmp/valhalla.json" "$2"
  valhalla_build_extract -c "$tmp/valhalla.json" --overwrite
  rm -rf "$tmp"
else
  # Mặc định xe máy chỉ đi được tối đa 500 km, không đủ cho Hà Nội - TP.HCM.
  valhalla_build_config --mjolnir-tile-extract "$2" --mjolnir-tile-dir /tmp/tiles \
    --service-limits-motor-scooter-max-distance 5000000 \
    --service-limits-motorcycle-max-distance 5000000 \
    --httpd-service-drain-seconds 1 --httpd-service-shutdown-seconds 1 >/tmp/valhalla.json
  exec valhalla_service /tmp/valhalla.json "$(nproc)"
fi
