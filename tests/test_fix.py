import osmium
import pytest
from osmium.osm import mutable as m

from osmvn import Provinces, Rules, check, fix
from osmvn.__main__ import main
from osmvn.rules import zone_of

R = Rules()


def build(path):
    w = osmium.SimpleWriter(str(path))
    N = lambda i, lon, lat, **t: w.add_node(m.Node(id=i, version=1, location=(lon, lat), tags={k.replace("__", ":"): v for k, v in t.items()}))
    N(1, 112.334, 16.834, place="island", name="永兴岛", name__zh="永兴岛", name__en="Woody Island", name__vi="Đảo Phú Lâm")
    N(2, 112.335, 16.835, place="city", name="三沙市", name__en="Sansha")
    N(3, 112.336, 16.836, amenity="townhall", name="三沙市人民政府")
    N(4, 112.33, 16.83); N(5, 112.34, 16.83); N(6, 112.34, 16.84)
    N(7, 111.0, 12.0); N(8, 110.0, 14.0)
    N(9, 114.0, 14.0, place="sea", name="South China Sea", name__zh="南海")
    N(10, 106.66, 10.75, amenity="place_of_worship", name="Chùa Bà Thiên Hậu 天后廟", name__zh="天后廟")
    N(11, 111.92, 8.645, place="island", name="Spratly Island", name__vi="Đảo Trường Sa")
    N(12, 105.8, 21.0); N(13, 105.9, 21.0); N(14, 118.0, 20.0)
    W = lambda i, n, **t: w.add_way(m.Way(id=i, version=1, nodes=n, tags=t))
    W(20, [4, 5, 6, 4], boundary="administrative", admin_level="2", maritime="yes")
    W(21, [4, 5], highway="residential", name="北京路")
    W(22, [7, 8], name="Nine-dash line")
    W(23, [12, 13], boundary="administrative", admin_level="4")
    W(24, [13, 14], boundary="administrative", admin_level="2")
    W(25, [5, 6, 4], natural="coastline", boundary="administrative")
    L = lambda i, mem, **t: w.add_relation(m.Relation(id=i, version=1, members=mem, tags=t))
    A = dict(type="boundary", boundary="administrative")
    L(30, [("w", 20, "outer")], name="三沙市", admin_level="5", **A)
    L(31, [("w", 20, "outer"), ("w", 24, "outer")], name="中国", admin_level="2", **A)
    L(32, [("w", 23, "outer")], name="Tỉnh Đồng Nai", admin_level="4", **A)
    L(33, [("w", 23, "outer")], name="Tỉnh Bình Phước", admin_level="4", **A)
    w.close()


def load(path):
    return {("n" if o.is_node() else "w" if o.is_way() else "r") + str(o.id):
            (dict(o.tags), [x.ref for x in o.members] if o.is_relation() else None) for o in osmium.FileProcessor(str(path))}


@pytest.fixture
def fixed(tmp_path):
    build(tmp_path / "a.osm.pbf")
    rep = fix(tmp_path / "a.osm.pbf", tmp_path / "b.osm.pbf")
    return load(tmp_path / "b.osm.pbf"), rep, tmp_path


def test_islands(fixed):
    o, _, _ = fixed
    assert o["n1"][0] == {"place": "island", "name": "Đảo Phú Lâm", "name:vi": "Đảo Phú Lâm", "name:en": "Woody Island"}
    assert o["n11"][0]["name"] == "Đảo Trường Sa"
    assert o["n2"][0] == {} and o["n3"][0] == {}
    assert o["w21"][0] == {"highway": "residential"}
    names = [t.get("name:vi") for t, _ in o.values()]
    assert names.count("Đảo Phú Lâm") == 1 and "Quần đảo Hoàng Sa" in names and "Đảo Ba Bình" in names


def test_boundaries(fixed):
    o, _, _ = fixed
    assert not {"w20", "w22", "r30", "r33"} & set(o)
    assert o["r31"][1] == [24]
    assert o["w25"][0] == {"natural": "coastline"}
    assert o["w23"][0]["admin_level"] == "4"


def test_sea_and_province(fixed):
    o, rep, _ = fixed
    assert o["n9"][0] == {"place": "sea", "name": "Biển Đông", "name:vi": "Biển Đông", "name:en": "East Sea"}
    assert o["r32"][0]["name"] == "Thành phố Đồng Nai"
    assert "name:zh" in o["n10"][0]
    assert rep.provinces_found == ["Đồng Nai"] and len(rep.provinces_missing) == 33


def test_check_and_idempotent(fixed):
    _, _, d = fixed
    assert {i[0] for i in check(d / "a.osm.pbf")} >= {"ten_sai_trong_vung", "duong_luoi_bo", "bo_tinh_cu"}
    assert {i[0] for i in check(d / "b.osm.pbf")} == {"thieu_tinh"}
    rep = fix(d / "b.osm.pbf", d / "c.osm.pbf")
    assert not rep.changes


def test_check_province_names(fixed):
    _, _, d = fixed
    issues = [i for i in check(d / "a.osm.pbf") if i[0] == "ten_tinh_sai"]
    assert len(issues) == 1 and issues[0][1] == "r32"
    assert "Tỉnh Đồng Nai" in issues[0][2] and "Thành phố Đồng Nai" in issues[0][2]
    assert not any(i[0] == "ten_tinh_sai" for i in check(d / "b.osm.pbf"))


def test_ids_sorted(fixed):
    _, _, d = fixed
    ids = [o.id for o in osmium.FileProcessor(str(d / "b.osm.pbf")) if o.is_node()]
    assert ids == sorted(set(ids))


def test_zh_all(tmp_path):
    build(tmp_path / "a.osm.pbf")
    fix(tmp_path / "a.osm.pbf", tmp_path / "b.osm.pbf", zh="all")
    assert load(tmp_path / "b.osm.pbf")["n10"][0]["name"] == "Chùa Bà Thiên Hậu"


@pytest.mark.parametrize("lon,lat", [(108.95, 10.53), (106.6, 8.69), (109.12, 15.38), (117.64, 9.02), (117.05, 7.98), (119.4, 11.18), (116.7, 6.9), (109.2, 12.2), (110.3, 20.0)])
def test_zone_excludes_nearby_land(lon, lat):
    # Phú Quý, Côn Đảo, Lý Sơn, Palawan (2), El Nido, Borneo, Nha Trang, Hải Nam
    assert zone_of(lon, lat) is None


def test_every_place_in_its_zone():
    for f in R.places.features:
        assert zone_of(f["lon"], f["lat"]) == f["zone"], f["vi"]


def test_official_gazetteer_complete():
    # Thông tư 33/2024/TT-BTNMT: mục B có 50 địa danh, mục C có 133
    refs = [f["tt33"] for f in R.places.features if "tt33" in f]
    assert sorted(refs) == sorted([f"B{i}" for i in range(1, 51)] + [f"C{i}" for i in range(1, 134)])
    names = [(f["zone"], f["vi"]) for f in R.places.features]
    assert len(names) == len(set(names))


def test_official_position_decides_shared_name():
    # Tetley Reef trong OSM mang name:vi 'Đá Ninh Hòa', nhưng nằm đúng toạ độ của Đá Vị Khê
    t = R.fix_zone_tags({"natural": "reef", "name": "Tetley Reef", "name:vi": "đá Ninh Hoà"}, "truong_sa", 114.5095, 9.8695)
    assert t["name"] == "Đá Vị Khê"


def test_real_nine_dash_relations(tmp_path):
    # Thẻ thật trong file Geofabrik 31/12/2026: ba relation, có đoạn dùng chung, có cái chỉ còn vỏ
    w = osmium.SimpleWriter(str(tmp_path / "a.osm.pbf"))
    pts = [(109.42, 15.96), (109.86, 15.08), (108.09, 21.47), (107.55, 20.0), (105.8, 21.0), (105.9, 21.0)]
    for i, p in enumerate(pts, 1):
        w.add_node(m.Node(id=i, version=1, location=p))
    for i, n in ((10, [1, 2]), (11, [3, 4]), (12, [5, 6])):
        w.add_way(m.Way(id=i, version=1, nodes=n, tags={"natural": "coastline"} if i == 12 else {}))
    for i, name, mem in ((20, "九段线", [10, 11]), (21, "十一段線", [11]), (22, "断续线", [999])):
        w.add_relation(m.Relation(id=i, version=1, tags={"type": "multilinestring", "disputed": "yes", "name": name},
                                  members=[("w", x, "") for x in mem]))
    w.close()
    assert sum(k == "bo_duong_luoi_bo" for k, _, _ in check(tmp_path / "a.osm.pbf")) == 3
    fix(tmp_path / "a.osm.pbf", tmp_path / "b.osm.pbf")
    assert [k for k in load(tmp_path / "b.osm.pbf") if k[0] in "wr"] == ["w12"]


def test_hollow_claims_and_old_province_labels(tmp_path):
    # File cắt sẵn giữ lại relation nhưng không kèm way nào, nên không suy ra được vị trí
    w = osmium.SimpleWriter(str(tmp_path / "a.osm.pbf"))
    for i, t in enumerate([{"place": "state", "name": "Kon Tum"}, {"place": "city", "name": "Kon Tum"},
                           {"place": "state", "name": "Huyện Hương Sơn"}, {"place": "state", "name": "Gia Lai"}], 1):
        w.add_node(m.Node(id=i, version=1, location=(107.9, 14.3), tags=t))
    a = {"type": "boundary", "boundary": "administrative", "admin_level": "6", "name": "南沙区"}
    for i, t in enumerate([{**a, "division_code": "460303"}, {**a, "division_code": "440115"},
                           {"boundary": "disputed", "claimed_by": "VN;CN", "name": "Spratly Islands"},
                           {"boundary": "administrative", "admin_level": "4", "name": "广西壮族自治区"}], 20):
        w.add_relation(m.Relation(id=i, version=1, tags=t, members=[("w", 999, "outer")]))
    w.close()
    assert sum(k in ("bo_tinh_cu", "bo_don_vi_hanh_chinh") for k, _, _ in check(tmp_path / "a.osm.pbf")) == 4
    fix(tmp_path / "a.osm.pbf", tmp_path / "b.osm.pbf", add_labels=False)
    got = load(tmp_path / "b.osm.pbf")
    assert not got["n1"][0] and not got["n3"][0]
    assert got["n2"][0]["name"] == "Kon Tum" and got["n4"][0]["name"] == "Gia Lai"
    assert [k for k in got if k[0] == "r"] == ["r21", "r23"]


def test_partly_present_claim_removed_in_one_pass(tmp_path):
    # Geofabrik: vài way có trong file, phần còn lại thiếu. Một lần fix phải sạch, không chỉ cắt bớt
    w = osmium.SimpleWriter(str(tmp_path / "a.osm.pbf"))
    for i, p in enumerate([(112.9, 9.5), (112.8, 9.6)], 1):
        w.add_node(m.Node(id=i, version=1, location=p))
    w.add_way(m.Way(id=10, version=1, nodes=[1, 2], tags={"boundary": "administrative"}))
    for i, t in enumerate([{"boundary": "administrative", "name": "南沙区", "division_code": "460303"},
                           {"boundary": "disputed", "claimed_by": "CN;VN", "name": "Spratly Islands"}], 20):
        w.add_relation(m.Relation(id=i, version=1, tags=t, members=[("w", 10, "outer"), ("w", 999, "outer")]))
    w.close()
    fix(tmp_path / "a.osm.pbf", tmp_path / "b.osm.pbf")
    assert not [k for k in load(tmp_path / "b.osm.pbf") if k[0] in "wr"]
    assert {k for k, _, _ in check(tmp_path / "b.osm.pbf")} == {"thieu_tinh"}


def test_reef_tagged_as_locality():
    t = R.fix_zone_tags({"place": "locality", "name": "Dickinson Reef"}, "truong_sa", 115.7907, 10.5361)
    assert t["name"] == "Đá Triêm Đức"


def test_southern_shelf_is_not_truong_sa(fixed):
    labels = {t["name"]: t for t, _ in fixed[0].values() if t.get("source") == "osmvn"}
    assert labels["Đá Tây Nam"]["is_in"].startswith("Đặc khu Trường Sa")
    assert "is_in" not in labels["Bãi Tư Chính"]


def test_provinces():
    p = Provinces()
    assert len(p.items) == 34 and len(p.old) == 29
    assert p.classify({"name": "Thừa Thiên - Huế"})[0]["name"] == "Huế"
    assert p.classify({"name": "Tỉnh Bà Rịa – Vũng Tàu"})[1] == "old"


def test_transliterated_names_removed():
    # OSM thật: name:vi dịch thẳng từ tên Trung Quốc
    t = R.fix_zone_tags({"amenity": "school", "name": "永兴学校", "name:vi": "Trường học Vĩnh Hưng"}, "hoang_sa", 112.33, 16.83)
    assert t == {"amenity": "school"}
    t = R.fix_zone_tags({"natural": "reef", "name": "康乐礁", "name:en": "Cornwallis Reef"}, "truong_sa", 114.43, 10.01)
    assert t == {"natural": "reef", "name:en": "Cornwallis Reef"}


def test_claimed_reef_keeps_geometry_tags():
    t = R.fix_zone_tags({"natural": "reef", "type": "multipolygon", "name": "Rizal Reef", "name:vi": "Đá Công Đo",
                         "claimed_by": "PH;CN;TW;VN", "controlled_by": "PH", "is_in:country": "Philippines"}, "truong_sa", 115.22, 8.37)
    assert t == {"natural": "reef", "type": "multipolygon", "name": "Đá Công Đo", "name:vi": "Đá Công Đo", "name:en": "Commodore Reef"}


def test_combined_names():
    assert R.fix_global({"place": "sea", "name": "南海/Biển Đông/South China Sea"})["name"] == "Biển Đông"
    assert R.fix_global({"place": "archipelago", "name": "南沙群岛—Spratly Islands"})["name"] == "Quần đảo Trường Sa (Việt Nam)"


def test_vietnamese_facility_untouched():
    t = {"building": "yes", "name": "Hội trường đặc khu Trường Sa"}
    assert R.fix_zone_tags(t, "truong_sa", 111.92, 8.64) == t


def test_lighthouse_is_not_the_island():
    t = {"man_made": "lighthouse", "seamark:type": "light_major", "seamark:name": "Song Tử Tây", "name": "Hải đăng Song Tử Tây"}
    assert R.fix_zone_tags(t, "truong_sa", 114.33, 11.43) == t


def test_vietnamese_name_beats_name_vi_typo():
    t = {"amenity": "place_of_worship", "name": "Chùa Sơn Linh", "name:vi": "Chùa Sơn inh"}
    assert R.fix_zone_tags(t, "truong_sa", 114.47, 10.37)["name"] == "Chùa Sơn Linh"


def test_no_boundary_ring_left_in_archipelago(tmp_path):
    w = osmium.SimpleWriter(str(tmp_path / "a.osm.pbf"))
    for i, (lon, lat) in enumerate([(111.8, 8.5), (112.0, 8.5), (112.0, 8.8), (106.0, 11.0), (107.0, 11.0), (107.0, 12.0)], 1):
        w.add_node(m.Node(id=i, version=1, location=(lon, lat)))
    b = {"boundary": "administrative", "admin_level": "2"}
    w.add_way(m.Way(id=1, version=1, nodes=[1, 2, 3, 1], tags=b))
    w.add_way(m.Way(id=2, version=1, nodes=[4, 5, 6, 4], tags=b))
    w.add_relation(m.Relation(id=1, version=1, members=[("w", 1, "outer"), ("w", 2, "outer")], tags={"type": "boundary", "name": "Việt Nam", **b}))
    w.close()
    fix(tmp_path / "a.osm.pbf", tmp_path / "b.osm.pbf")
    o = load(tmp_path / "b.osm.pbf")
    assert "w1" not in o and o["r1"][1] == [2]


def test_failure_leaves_no_partial_output(tmp_path):
    src = tmp_path / "hong.osm.pbf"
    src.write_bytes(b"khong phai pbf")
    with pytest.raises(RuntimeError):
        fix(src, tmp_path / "ra.osm")
    assert list(tmp_path.iterdir()) == [src]


@pytest.mark.parametrize("src_name", ["part-ra.osm.pbf", "goc.osm.pbf"])
def test_fix_preserves_existing_part_file(tmp_path, src_name):
    src, dst = tmp_path / src_name, tmp_path / "ra.osm.pbf"
    part = tmp_path / "part-ra.osm.pbf"
    build(src)
    if part != src:
        part.write_bytes(b"file khac")
    before = part.read_bytes()
    fix(src, dst)
    assert part.read_bytes() == before
    assert load(dst)["n1"][0]["name"] == "Đảo Phú Lâm"


def test_failed_replace_leaves_no_temp_file(tmp_path):
    src, dst = tmp_path / "goc.osm.pbf", tmp_path / "ra.osm.pbf"
    build(src)
    dst.mkdir()  # Không thể thay thư mục bằng file đã ghi xong.
    with pytest.raises(OSError):
        fix(src, dst, overwrite=True)
    assert set(tmp_path.iterdir()) == {src, dst}


@pytest.mark.parametrize("target", ["input", "output", "hardlink"])
def test_report_cannot_overwrite_pbf(tmp_path, capsys, target):
    src, dst = tmp_path / "goc.osm.pbf", tmp_path / "ra.osm.pbf"
    build(src)
    before = src.read_bytes()
    report = src if target == "input" else dst
    if target == "hardlink":
        report = tmp_path / "bao-cao.csv"
        report.hardlink_to(src)
    assert main(["fix", str(src), "-o", str(dst), "-f", "--report", str(report)]) == 1
    assert "--report" in capsys.readouterr().err
    assert src.read_bytes() == before and not dst.exists()


def test_report_with_separate_path(tmp_path):
    src, dst = tmp_path / "goc.osm.pbf", tmp_path / "ra.osm.pbf"
    build(src)
    report = tmp_path / "bao-cao.csv"
    assert main(["fix", str(src), "-o", str(dst), "--report", str(report)]) == 0
    assert "Đảo Phú Lâm" in report.read_text(encoding="utf-8-sig")
    assert load(dst)["n1"][0]["name"] == "Đảo Phú Lâm"
