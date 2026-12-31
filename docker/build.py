"""Chạy từng bước dựng bản đồ bên trong Dockerfile."""
import sys
from pathlib import Path

from osmvn.stack import WATER_URL, Stack, StackError, _fetch, _json
from osmvn.stack.style import build_style

# Caddy điền địa chỉ mà trình duyệt đang gọi vào đây, nên đổi cổng hay tên miền không cần dựng lại.
URL = "{{with .Req.Header.Get `X-Forwarded-Proto`}}{{.}}{{else}}http{{end}}://{{.Req.Host}}"

step, stack = sys.argv[1], Stack("/w", native=True)
pbf = Path("vietnam-osmvn.osm.pbf")
try:
    if step == "data":
        stack.root.mkdir(exist_ok=True)
        stack.data(pbf if pbf.exists() else None, refresh=False)
    elif step == "water":  # tách riêng để bước tạo tile hỏng thì khỏi tải lại 900 MB
        _fetch(WATER_URL, stack.root / "data/water-polygons-split-3857.zip")
    elif step == "web":
        stack.assets()
        _json(stack.root / "web/style.json", build_style(URL + "/tiles"))
        _json(stack.root / "web/config.json", {k: f"{URL}/{k}" for k in ("tiles", "search", "route")})
    else:
        stack.build(stack.root / "data/vietnam.osm.pbf", [step])
except (StackError, OSError) as e:
    sys.exit(f"Lỗi: {e}")
