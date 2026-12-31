"""Chạy một bước dựng bản đồ bên trong Dockerfile."""
import os
import sys
from pathlib import Path

from osmvn.stack import WATER_URL, Stack, StackError, _fetch

step, pbf = sys.argv[1], Path("vietnam-osmvn.osm.pbf")
stack = Stack("/w", services=os.environ["SERVICES"].split(), native=True)
try:
    if step == "data":
        stack.data(pbf if pbf.exists() else None, refresh=False)
    elif step == "water" and "tiles" in stack.services:  # tách riêng để bước tạo tile hỏng thì khỏi tải lại 900 MB
        _fetch(WATER_URL, stack.root / "data/water-polygons-split-3857.zip")
    elif step == "web":
        stack.assets()
        for d in ("tiles", "search", "route"):  # COPY trong Dockerfile cần thư mục có thật
            (stack.root / d).mkdir(exist_ok=True)
    elif step in stack.services:
        stack.build(stack.root / "data/vietnam.osm.pbf", [step])
except (StackError, OSError) as e:
    sys.exit(f"Lỗi: {e}")
