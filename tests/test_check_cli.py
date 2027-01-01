import json

import osmium
from osmium.osm import mutable as m

from osmvn import Provinces, check, fix
from osmvn.__main__ import main


def test_check_json_pass(tmp_path, capsys):
    src, dst = tmp_path / "goc.osm.pbf", tmp_path / "ra.osm.pbf"
    with osmium.SimpleWriter(str(src)) as w:
        for i, p in enumerate(Provinces().items, 1):
            tags = {"type": "boundary", "boundary": "administrative", "admin_level": "4", "name": p["name"]}
            w.add_relation(m.Relation(id=i, version=1, tags=tags))
    fix(src, dst)
    assert main(["check", str(dst), "--json"]) == 0
    out, err = capsys.readouterr()
    assert not err and json.loads(out) == {"ok": True, "count": 0, "issues": []}


def test_check_json_and_text_report_the_same_issues(tmp_path, capsys):
    src = tmp_path / "goc.osm.pbf"
    with osmium.SimpleWriter(str(src)) as w:
        w.add_node(m.Node(id=7, version=1, location=(107.9, 14.3), tags={"place": "state", "name": "Kon Tum"}))
    issues = check(src)
    assert main(["check", str(src)]) == 1
    out, err = capsys.readouterr()
    assert out.splitlines() == ["\t".join(i) for i in issues]
    assert err.strip() == f"{len(issues)} lỗi"
    assert main(["check", "--json", str(src)]) == 1
    out, err = capsys.readouterr()
    assert not err and "Hà Nội" in out
    data = json.loads(out)
    assert data["ok"] is False and data["count"] == len(issues)
    assert data["issues"] == [{"code": k, "object": obj or None, "detail": d} for k, obj, d in issues]
    assert {"code": "bo_tinh_cu", "object": "n7", "detail": "Kon Tum"} in data["issues"]


def test_check_json_unreadable(tmp_path, capsys):
    assert main(["check", str(tmp_path / "khong-co.osm.pbf"), "--json"]) == 2
    out, err = capsys.readouterr()
    data = json.loads(out)
    assert not err and data["ok"] is False and data["error"]
