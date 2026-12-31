import json
import os
import subprocess
import sys

import osmium
import osmium.osm.mutable as m
import pytest

from osmvn import stack as S
from osmvn.__main__ import main
from osmvn.stack import searchdata
from osmvn.stack.style import build_style, sea_labels


class FakeDocker:
    """Ghi lại lệnh docker và tạo file kết quả như service thật."""

    def __init__(self, root):
        self.root, self.calls, self.fail = root, [], None

    def __call__(self, cmd, **kw):
        cmd = [str(c) for c in cmd]
        self.calls.append(cmd)
        if self.fail and self.fail in cmd:
            raise S.StackError("hỏng")
        for flag in ("--output-file", "--output", "--out"):
            if flag in cmd:
                out = self.root / cmd[cmd.index(flag) + 1].removeprefix("/w/")
                (out / "vn.idx" if flag == "--out" else out).write_bytes(b"x")

        if "/w/valhalla.sh" in cmd:
            (self.root / cmd[-2].removeprefix("/w/")).write_bytes(b"x")

    def services(self):
        return [next(k for k, v in S.IMAGES.items() if v in c) for c in self.calls if "run" in c]


@pytest.fixture
def env(tmp_path, monkeypatch):
    root = tmp_path / "ban-do"
    docker = FakeDocker(root)

    def fetch(url, dst, sha256=None, log=print):
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            dst.write_text("a: berlin-latest.osm.pbf\npath: water-polygons-split-3857.zip\n")
        return dst

    monkeypatch.setattr(S, "_run", docker)
    monkeypatch.setattr(S.searchdata, "build", lambda src, dst: dst.write_bytes(b"x"))
    monkeypatch.setattr(S, "_fetch", fetch)
    monkeypatch.setattr(S, "_alive", lambda url, timeout=3: True)
    monkeypatch.setattr(S, "MIN_FREE_GB", 0)
    (root / "web").mkdir(parents=True)
    for f in S.MAPLIBRE_FILES:
        (root / "web" / f).touch()
    pbf = tmp_path / "vn.osm.pbf"
    pbf.write_bytes(b"du lieu")
    return root, docker, pbf


def test_up_builds_once(env):
    root, docker, pbf = env
    S.Stack(root).up(pbf)
    assert docker.services() == ["tiles", "search", "route"]
    assert (root / "tiles/vietnam.mbtiles").exists() and (root / "search/vn.idx").exists()
    schema = (root / "data/openmaptiles.yaml").read_text()
    assert "/w/data/vietnam.osm.pbf" in schema and "path: /w/data/water-polygons-split-3857.zip" in schema
    docker.calls.clear()
    S.Stack(root).up(pbf)
    assert docker.services() == []


def test_new_data_rebuilds_everything(env):
    root, docker, pbf = env
    S.Stack(root).up(pbf)
    docker.calls.clear()
    pbf.write_bytes(b"du lieu moi hon")
    S.Stack(root).up(pbf)
    assert docker.services() == ["tiles", "search", "route"]


def test_failed_build_keeps_the_old_map(env):
    root, docker, pbf = env
    S.Stack(root).up(pbf)
    (root / "route/valhalla.tar").write_bytes(b"ban cu")
    pbf.write_bytes(b"du lieu moi hon")
    docker.fail = "/w/valhalla.sh"
    with pytest.raises(S.StackError):
        S.Stack(root).up(pbf)
    assert (root / "route/valhalla.tar").read_bytes() == b"ban cu"
    docker.fail = None
    docker.calls.clear()
    S.Stack(root).up(pbf)
    assert docker.services() == ["route"]  # tile và tìm kiếm đã xong từ lần trước


def test_up_without_pbf_keeps_the_data_given_before(env, monkeypatch):
    root, docker, pbf = env
    S.Stack(root).up(pbf)
    monkeypatch.setattr(S, "download", lambda *a: pytest.fail("không được tải lại"))
    S.Stack(root).up()


def compose(root):
    return json.loads((root / "compose.yaml").read_text(encoding="utf-8").split("\n", 1)[1])["services"]


def test_only_one_local_port_is_open(env):
    root, _, pbf = env
    S.Stack(root).up(pbf)
    services = compose(root)
    assert set(services) == {"tiles", "search", "route", "web"}
    assert [s["ports"] for s in services.values() if "ports" in s] == [["127.0.0.1:8080:8080"]]


def test_up_with_chosen_services(env):
    root, docker, pbf = env
    assert main(["map", "up", "search", "tiles", "--port", "9000", "--dir", str(root), "--pbf", str(pbf)]) == 0
    assert docker.services() == ["tiles", "search"]
    assert set(compose(root)) == {"tiles", "search", "web"}
    # Lần sau không cần gõ lại lựa chọn cũ.
    docker.calls.clear()
    assert main(["map", "up", "--dir", str(root)]) == 0
    assert set(S.Stack(root).status()) == {"web", "tiles", "search"}
    assert compose(root)["web"]["ports"] == ["127.0.0.1:9000:8080"]
    # Thêm service thì chỉ dựng phần còn thiếu.
    assert main(["map", "up", "tiles", "search", "route", "--dir", str(root)]) == 0
    assert docker.services() == ["route"]


def test_unknown_service(tmp_path, capsys):
    assert main(["map", "up", "tile", "--dir", str(tmp_path)]) == 1
    assert "tiles, search, route" in capsys.readouterr().err


def test_status_before_up(tmp_path, capsys):
    assert main(["map", "status", "--dir", str(tmp_path / "chua-co")]) == 1
    assert "osmvn map up" in capsys.readouterr().err


def test_fetch_rejects_wrong_checksum(tmp_path):
    src = tmp_path / "a"
    src.write_bytes(b"abc")
    with pytest.raises(S.StackError):
        S._fetch(src.as_uri(), tmp_path / "b", "0" * 64, log=lambda *_: None)
    assert not (tmp_path / "b").exists() and not (tmp_path / "b.part").exists()


def test_archipelagos_are_labelled_from_low_zoom():
    names = {f["properties"]["name"] for f in sea_labels()["features"] if f["properties"]["main"]}
    assert names == {"Quần đảo Hoàng Sa (Việt Nam)", "Quần đảo Trường Sa (Việt Nam)"}
    layer = next(x for x in build_style("http://x")["layers"] if x["id"] == "quan-dao")
    assert "minzoom" not in layer and layer["layout"]["text-allow-overlap"]


def test_sea_boundaries_are_not_drawn():
    for x in build_style("http://x")["layers"]:
        if x.get("source-layer") == "boundary":
            assert ["!=", ["get", "maritime"], 1] in x["filter"]


def test_merged_provinces_are_not_labelled():
    layer = next(x for x in build_style("http://x")["layers"] if x["id"] == "tinh")
    names = layer["filter"][2][2][1]
    assert {"Quảng Ngãi", "Tỉnh Quảng Ngãi"} <= set(names) and "Kon Tum" not in names


def test_search_data(tmp_path):
    src, dst = tmp_path / "a.osm.pbf", tmp_path / "b.osm.pbf"
    w = osmium.SimpleWriter(str(src))
    for i, (lon, lat) in enumerate([(105.850, 21.027), (105.854, 21.027), (105.854, 21.031), (105.850, 21.031)], 1):
        w.add_node(m.Node(id=i, version=1, location=(lon, lat)))
    w.add_node(m.Node(id=9, version=1, location=(114.33, 11.43), tags={"place": "islet", "name": "Đảo Song Tử Tây"}))
    w.add_way(m.Way(id=1, version=1, nodes=[1, 2, 3, 4, 1]))
    w.add_relation(m.Relation(id=1, version=1, members=[("w", 1, "outer")],
                              tags={"type": "multipolygon", "natural": "water", "name": "Hồ Hoàn Kiếm"}))
    w.close()
    searchdata.build(str(src), dst)
    rows = [(o.type_str(), dict(o.tags), o.location if o.is_node() else None) for o in osmium.FileProcessor(str(dst))]
    kinds = [k for k, *_ in rows]
    assert kinds == sorted(kinds, key="nwr".index)  # Tachyon cần node đứng trước way
    named = [(t["name"], p) for k, t, p in rows if k == "n" and "name" in t]
    lake = next(p for n, p in named if n == "Hồ Hoàn Kiếm")
    assert (round(lake.lon, 3), round(lake.lat, 3)) == (105.852, 21.029)
    names = [n for n, _ in named]
    assert names.count("Đảo Song Tử Tây") == 1
    assert {"Hoàng Sa", "Trường Sa", "Đảo Phú Lâm"} <= set(names)


def test_dockerfile_uses_same_versions():
    from pathlib import Path
    text = (Path(__file__).parents[1] / "Dockerfile").read_text(encoding="utf-8")
    for service in ("tiles", "search", "route"):
        assert f"FROM {S.IMAGES[service]} AS" in text


def test_native_runs_binaries(env):
    root, docker, pbf = env
    stack = S.Stack(root, native=True)
    stack.build(stack.data(pbf, False), ["tiles"])
    assert docker.calls[0][:2] == ["martin", "cp"]


def test_download_into_an_empty_root(tmp_path, monkeypatch):
    # Dockerfile gọi thẳng bước này khi /w chưa có.
    monkeypatch.setattr(S, "download", lambda raw: raw.write_bytes(b"goc"))
    monkeypatch.setattr(S, "fix", lambda src, dst, overwrite: dst.write_bytes(b"da sua"))
    out = S.Stack(tmp_path / "chua-co", native=True).data(None, refresh=False)
    assert out.read_bytes() == b"da sua"


def test_vietnamese_output_on_windows_code_page(tmp_path):
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONPATH": os.pathsep.join(sys.path)}
    r = subprocess.run([sys.executable, "-m", "osmvn", "map", "up", "-h"], env=env, capture_output=True)
    assert r.returncode == 0 and "thư mục bản đồ" in r.stdout.decode("utf-8")
