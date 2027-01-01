"""Chuẩn bị file PBF cho Tachyon.

Tachyon không đọc relation multipolygon nên bỏ sót hồ, đảo, công viên lớn, và xếp quần đảo sau những
con đường cùng tên. Ở đây thêm cho mỗi đối tượng đó một node. Chỉ dùng file này để tìm kiếm.
"""
import json
from pathlib import Path

import osmium
from osmium import filter as flt
from osmium import osm

INDEX_VERSION = 2  # Dựng lại chỉ mục khi cách sinh node tìm kiếm thay đổi.
KEYS = ("place", "aeroway", "amenity", "shop", "tourism", "leisure", "historic", "office", "man_made", "natural")
# Tachyon xếp hạng theo dân số. Số này chỉ để quần đảo đứng trước đường Hoàng Sa, Trường Sa.
RANK = "10000000"
WHERE = {"hoang_sa": "Đặc khu Hoàng Sa, Thành phố Đà Nẵng", "truong_sa": "Đặc khu Trường Sa, Tỉnh Khánh Hòa"}
# Phía đông kinh độ này là hai quần đảo và thềm lục địa phía nam. Trên đất liền, trùng tên là chuyện thường.
OFFSHORE = 109.5


def _areas(src):
    """Tâm của các multipolygon có tên."""
    fp = osmium.FileProcessor(src).with_areas(flt.KeyFilter("name"), flt.TagFilter(("type", "multipolygon")))
    for o in fp.with_filter(flt.EntityFilter(osm.AREA)).with_filter(flt.KeyFilter("name")):
        if o.from_way() or not any(k in o.tags for k in KEYS):
            continue
        points = [(n.lon, n.lat) for ring in o.outer_rings() for n in ring]
        if not points:  # relation thiếu thành viên, thường ở rìa file
            continue
        lons, lats = zip(*points)
        yield {k: v for k, v in o.tags if k != "type"}, (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2


def _table(present):
    """Quần đảo và các đảo, đá, bãi trong bảng tên mà dữ liệu chưa có."""
    path = Path(__file__).parent.parent / "data/places.json"
    for f in json.loads(path.read_text(encoding="utf-8"))["features"]:
        if "label" not in f and f["vi"] in present:
            continue
        tags = {"name": f.get("label", f["vi"]), "place": f["place"], "alt_name": ";".join([f["vi"], *f["aliases"]])}
        if f["en"]:
            tags["name:en"] = f["en"]
        if "shelf" not in f:
            tags["addr:city"] = WHERE[f["zone"]]
        if "label" in f:
            tags |= {"place": "island", "population": RANK}
            # Tên ngắn phải là tên chính của một node riêng thì gõ "hoàng sa" mới ra quần đảo trước tên đường.
            yield {**tags, "name": f["aliases"][0]}, f["lon"], f["lat"]
        elif f["place"] in ("reef", "shoal"):
            tags["natural"] = tags.pop("place")
        yield tags, f["lon"], f["lat"]


def build(src, dst):
    present, extra = set(), []
    labels = {t["name"] for t, *_ in _table(set()) if "population" in t and t["name"] != "Trường Sa"}
    for tags, lon, lat in _areas(src):
        if lon > OFFSHORE:  # rạn san hô và đảo cùng tên thường là hai relation
            if tags["name"] in labels or tags["name"] in present:
                continue
            present.add(tags["name"])
        extra.append((tags, lon, lat))
    top, writer = 0, osmium.SimpleWriter(str(dst), overwrite=True)
    try:
        # Node không có thẻ vẫn chiếm ID, kể cả khi nó đứng cuối file.
        for o in osmium.FileProcessor(src, osm.NODE):
            top = max(top, o.id)
            if not o.tags:
                writer.add_node(o)
                continue
            name = o.tags.get("name")
            if name in labels and "place" in o.tags:
                continue
            if o.location.lon > OFFSHORE and ("place" in o.tags or "natural" in o.tags):
                present.add(name)
            writer.add_node(o)
        for i, (tags, lon, lat) in enumerate([*extra, *_table(present)], 1):
            writer.add_node(osmium.osm.mutable.Node(id=top + i * 1000, version=1, visible=True,
                                                    location=(lon, lat), tags=tags))
        nothing = flt.KeyFilter("osmvn:khong-co")
        for _ in osmium.FileProcessor(src, osm.WAY | osm.RELATION).with_filter(nothing).handler_for_filtered(writer):
            pass
    finally:
        writer.close()
