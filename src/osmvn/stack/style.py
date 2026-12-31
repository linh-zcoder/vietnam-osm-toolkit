"""Style MapLibre cho tile theo schema OpenMapTiles, nhãn ưu tiên tiếng Việt."""
import json
from pathlib import Path

ATTRIBUTION = ('<a href="https://openmaptiles.org/">© OpenMapTiles</a> '
               '<a href="https://www.openstreetmap.org/copyright">© những người đóng góp OpenStreetMap</a>')
NAME = ["coalesce", ["get", "name:vi"], ["get", "name"]]
REGULAR, BOLD, ITALIC = ["Noto Sans Regular"], ["Noto Sans Bold"], ["Noto Sans Italic"]
SEA_TEXT = "#4a7a9c"


def _zoom(*stops):
    return ["interpolate", ["exponential", 1.4], ["zoom"], *stops]


def _class(*names):
    return ["match", ["get", "class"], list(names), True, False]


def sea_labels():
    """Nhãn biển đảo lấy thẳng từ bảng tên của thư viện.

    Schema OpenMapTiles không có lớp quần đảo và chỉ hiện đảo nhỏ từ zoom 12, nên nếu chỉ dựa vào tile
    thì Hoàng Sa, Trường Sa không có tên khi nhìn cả nước.
    """
    table = json.loads((Path(__file__).parent.parent / "data/places.json").read_text(encoding="utf-8"))
    rows = [(f, f["place"]) for f in table["features"]] + [(s, "sea") for s in table["seas"]]
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
         "properties": {"name": r.get("label", r["vi"]), "kind": kind, "main": "label" in r}}
        for r, kind in rows]}


def province_names():
    """Tên 34 tỉnh thành, có và không có tiền tố. OSM còn sót nhãn của tỉnh đã sáp nhập."""
    rows = json.loads((Path(__file__).parent.parent / "data/provinces.json").read_text(encoding="utf-8"))["provinces"]
    return sorted({n for r in rows for n in (r["name"], f"{r['type']} {r['name']}")})


def build_style(tiles_url):
    sea = sea_labels()
    known = sorted({f["properties"]["name"] for f in sea["features"]})
    not_known = ["!", ["in", NAME, ["literal", known]]]
    layers = [{"id": "nen", "type": "background", "paint": {"background-color": "#f7f5f0"}}]

    def add(id, type, layer, paint, *, source="osm", filter=None, layout=None, minzoom=None, maxzoom=None):
        x = {"id": id, "type": type, "source": source, "paint": paint}
        if source == "osm":
            x["source-layer"] = layer
        for k, v in (("filter", filter), ("layout", layout), ("minzoom", minzoom), ("maxzoom", maxzoom)):
            if v is not None:
                x[k] = v
        layers.append(x)

    def label(id, layer, size, color, *, font=REGULAR, text=NAME, line=False, **kw):
        layout = {"text-field": text, "text-font": font, "text-size": size, "text-max-width": 8}
        if line:
            layout["symbol-placement"] = "line"
        add(id, "symbol", layer, {"text-color": color, "text-halo-color": "#ffffff", "text-halo-width": 1.2},
            layout={**layout, **kw.pop("layout", {})}, **kw)

    add("rung", "fill", "landcover", {"fill-color": "#d3e6c4", "fill-opacity": 0.7}, filter=_class("wood", "forest"))
    add("co", "fill", "landcover", {"fill-color": "#e2eed3"}, filter=_class("grass", "farmland"))
    add("cat", "fill", "landcover", {"fill-color": "#f3ead0"}, filter=_class("sand"))
    add("khu-dan-cu", "fill", "landuse", {"fill-color": "#eeebe5"}, filter=_class("residential", "suburb", "neighbourhood"))
    add("khu-cong-nghiep", "fill", "landuse", {"fill-color": "#ebe6ee"}, filter=_class("industrial", "commercial", "retail"))
    add("cong-vien", "fill", "park", {"fill-color": "#cfe5bd", "fill-opacity": 0.5})
    add("nuoc", "fill", "water", {"fill-color": "#aad3e8"}, filter=["!=", ["get", "brunnel"], "tunnel"])
    add("song", "line", "waterway", {"line-color": "#aad3e8", "line-width": _zoom(8, 0.5, 14, 2, 18, 8)})
    add("san-bay", "line", "aeroway", {"line-color": "#d8d5e0", "line-width": _zoom(11, 1, 16, 20)}, minzoom=11,
        filter=_class("runway", "taxiway"))
    add("nha", "fill", "building", {"fill-color": "#e1dbd1", "fill-outline-color": "#cfc8bb"}, minzoom=14)

    add("duong-mon", "line", "transportation", {"line-color": "#c9bfae", "line-width": 1, "line-dasharray": [2, 2]},
        filter=_class("path", "track"), minzoom=14)
    add("duong-sat", "line", "transportation", {"line-color": "#a9a4a0", "line-width": _zoom(8, 0.6, 16, 2)},
        filter=_class("rail", "transit"), minzoom=8)
    roads = [("nho", ("minor", "service"), "#ffffff", 12, (12, 0.6, 14, 2.5, 18, 14)),
             ("tinh", ("tertiary", "secondary"), "#fff6cf", 8, (8, 0.6, 12, 2, 18, 20)),
             ("chinh", ("primary", "trunk"), "#fde09a", 5, (5, 0.6, 10, 2, 18, 24)),
             ("cao-toc", ("motorway",), "#f5a96a", 4, (4, 0.8, 10, 2.6, 18, 26))]
    rounded = {"line-cap": "round", "line-join": "round"}
    for n, classes, _, z, w in roads:
        casing = [v if i % 2 == 0 else v + 1.4 for i, v in enumerate(w)]
        add(f"duong-{n}-vien", "line", "transportation", {"line-color": "#cdbf9f", "line-width": _zoom(*casing)},
            filter=_class(*classes), layout=rounded, minzoom=max(z, 7))
    for n, classes, color, z, w in roads:
        add(f"duong-{n}", "line", "transportation", {"line-color": color, "line-width": _zoom(*w)},
            filter=_class(*classes), layout=rounded, minzoom=z)

    # Chỉ vẽ ranh giới trên đất liền: ranh giới trên biển trong OSM không theo quy định của Việt Nam.
    land = ["!=", ["get", "maritime"], 1]
    add("ranh-gioi-tinh", "line", "boundary", {"line-color": "#a58fb0", "line-width": _zoom(5, 0.5, 12, 1.6),
                                              "line-dasharray": [3, 2]},
        filter=["all", ["==", ["get", "admin_level"], 4], land], minzoom=5)
    add("bien-gioi", "line", "boundary", {"line-color": "#7d6491", "line-width": _zoom(3, 0.8, 12, 3)},
        filter=["all", ["==", ["get", "admin_level"], 2], land])

    label("ten-duong", "transportation_name", _zoom(12, 10, 18, 14), "#5b5347", line=True, minzoom=12)
    label("so-nha", "housenumber", 10, "#8d8576", text=["get", "housenumber"], minzoom=17)
    label("dia-diem", "poi", 11, "#6b5b4b", minzoom=15,
          layout={"symbol-sort-key": ["coalesce", ["get", "rank"], 99], "text-padding": 6})
    label("ten-song", "waterway", 11, SEA_TEXT, font=ITALIC, line=True, minzoom=10)
    label("ten-ho", "water_name", 12, SEA_TEXT, font=ITALIC, filter=not_known, minzoom=5)
    label("lang-phuong", "place", _zoom(10, 10, 16, 15), "#57504a", minzoom=10,
          filter=_class("village", "hamlet", "suburb", "quarter", "neighbourhood"))
    label("dao-ven-bo", "place", 12, "#57504a", font=ITALIC, minzoom=8,
          filter=["all", _class("island"), not_known])
    label("thi-tran", "place", _zoom(7, 10, 14, 17), "#403a35", filter=_class("town"), minzoom=7)
    label("tinh", "place", _zoom(5, 10, 9, 15), "#806a8c", font=BOLD,
          filter=["all", _class("state", "province"), ["in", ["get", "name"], ["literal", province_names()]]],
          minzoom=5, maxzoom=10)
    label("thanh-pho", "place", _zoom(4, 11, 12, 22), "#2b2622", font=BOLD, filter=_class("city"), minzoom=4)
    label("quoc-gia", "place", _zoom(2, 11, 7, 20), "#4a3a5c", font=BOLD, filter=_class("country"), maxzoom=8)

    kind = ["get", "kind"]
    label("bien", None, _zoom(3, 12, 7, 20), SEA_TEXT, font=ITALIC, source="bien-dao", filter=["==", kind, "sea"])
    label("dao", None, _zoom(7, 10, 12, 14), "#2f5d7c", source="bien-dao", minzoom=7,
          filter=["match", kind, ["island", "islet"], True, False])
    label("da-bai", None, _zoom(8, 10, 12, 13), SEA_TEXT, font=ITALIC, source="bien-dao", minzoom=8,
          filter=["match", kind, ["reef", "shoal"], True, False])
    label("cum-dao", None, 13, "#2f5d7c", font=BOLD, source="bien-dao", minzoom=6,
          filter=["all", ["==", kind, "archipelago"], ["!", ["get", "main"]]])
    # Hai nhãn này luôn phải hiện, kể cả khi chật chỗ.
    label("quan-dao", None, _zoom(3, 11, 8, 18), "#1f4a68", font=BOLD, source="bien-dao", filter=["get", "main"],
          layout={"text-allow-overlap": True})

    return {
        "version": 8,
        "name": "Việt Nam",
        "center": [108.5, 15.0],
        "zoom": 5,
        "glyphs": f"{tiles_url}/font/{{fontstack}}/{{range}}",
        "sources": {
            "osm": {"type": "vector", "tiles": [f"{tiles_url}/vietnam/{{z}}/{{x}}/{{y}}"], "maxzoom": 14,
                    "attribution": ATTRIBUTION},
            "bien-dao": {"type": "geojson", "data": sea},
        },
        "layers": layers,
    }
