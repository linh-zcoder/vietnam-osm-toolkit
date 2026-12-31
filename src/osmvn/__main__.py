import argparse
import csv
import sys

from . import __version__, check, download, fix


def _progress(done, total):
    if total:
        print(f"\rĐang tải {done / 1e6:.0f}/{total / 1e6:.0f} MB", end="", file=sys.stderr)


def main(argv=None):
    p = argparse.ArgumentParser(prog="osmvn", description="Tải và sửa bản đồ OSM Việt Nam")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="tải bản mới nhất rồi sửa")
    b.add_argument("-o", "--output", default="vietnam-osmvn.osm.pbf")
    b.add_argument("--cache", default="vietnam-latest.osm.pbf", help="nơi lưu file gốc")
    f = sub.add_parser("fix", help="sửa một file .osm.pbf có sẵn")
    f.add_argument("input")
    f.add_argument("-o", "--output", required=True)
    for s in (b, f):
        s.add_argument("--zh", choices=["sea", "all"], default="sea",
                       help="dọn tên tiếng Trung ở biển đảo (sea) hay trên cả file (all)")
        s.add_argument("--no-labels", action="store_true", help="không thêm nhãn đảo còn thiếu")
        s.add_argument("--report", help="ghi mọi thay đổi ra file CSV")
        s.add_argument("-f", "--force", action="store_true", help="ghi đè file đầu ra")
    c = sub.add_parser("check", help="kiểm tra file, thoát mã 1 nếu còn lỗi")
    c.add_argument("input")
    a = p.parse_args(argv)

    if a.cmd == "check":
        issues = check(a.input)
        for i in issues:
            print("\t".join(i))
        print(f"{len(issues)} lỗi" if issues else "Đạt", file=sys.stderr)
        return 1 if issues else 0

    src = a.input if a.cmd == "fix" else download(a.cache, progress=_progress)
    rep = fix(src, a.output, zh=a.zh, add_labels=not a.no_labels, overwrite=a.force)
    if a.report:
        with open(a.report, "w", newline="", encoding="utf-8-sig") as fh:
            csv.writer(fh).writerows([("loai", "doi_tuong", "chi_tiet"), *rep.changes])
    for k, n in sorted(rep.counts.items()):
        print(f"{k}: {n}")
    print(f"tỉnh thành: {len(rep.provinces_found)}/34")
    if rep.provinces_missing:
        print("thiếu:", ", ".join(rep.provinces_missing))
    print("->", a.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
