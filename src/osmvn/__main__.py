import argparse
import csv
import json
import os
import sys

from . import __version__, check, download, fix
from .download import progress_printer


def _map(a):
    from .stack import Stack, StackError

    try:
        stack = Stack(a.dir, **{k: getattr(a, k) for k in ("services", "bind", "port") if hasattr(a, k)})
        if a.action == "down":
            stack.down()
        elif a.action == "status":
            alive = stack.status()
            for name, ok in alive.items():
                print(f"{name:7} {'đang chạy' if ok else 'KHÔNG chạy'}")
            return 0 if all(alive.values()) else 1
        else:
            stack.up(pbf=getattr(a, "pbf", None), refresh=a.action == "update")
            print(f"\nĐang chạy: {', '.join(stack.services)}\nMở bản đồ: {stack.url}")
    except (StackError, OSError) as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        return 1
    return 0


def main(argv=None):
    # Windows ghi ra file hay pipe bằng bảng mã không có tiếng Việt. Ghi từng dòng để cron, CI thấy tiến trình ngay.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", line_buffering=True)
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
    c.add_argument("--json", action="store_true", help="in kết quả kiểm tra dưới dạng JSON")
    m = sub.add_parser("map", help="dựng bản đồ tự host (tile, tìm kiếm, chỉ đường), cần Docker")
    ms = m.add_subparsers(dest="action", required=True)
    for name, text in (("up", "dựng phần còn thiếu rồi chạy"), ("update", "tải dữ liệu mới, dựng lại rồi chạy"),
                       ("status", "xem service nào đang chạy"), ("down", "dừng, giữ nguyên dữ liệu")):
        s = ms.add_parser(name, help=text)
        s.add_argument("--dir", default="ban-do", help="thư mục bản đồ (mặc định: ban-do)")
        if name == "up":
            s.add_argument("services", nargs="*", metavar="SERVICE",
                           help="chỉ dựng và chạy các service này: tiles, search, route (mặc định: tất cả)")
            s.add_argument("--port", type=int, help="cổng mở bản đồ (mặc định: 8080)")
            s.add_argument("--bind", help="0.0.0.0 để máy khác truy cập được (mặc định: chỉ máy này)")
            s.add_argument("--pbf", help="dùng file đã sửa bằng osmvn fix, không tải từ Geofabrik")
    a = p.parse_args(argv)

    if a.cmd == "map":
        return _map(a)

    if a.cmd == "check":
        try:
            issues = check(a.input)
        except (OSError, RuntimeError) as e:
            if a.json:
                print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
            else:
                print(f"Lỗi: {e}", file=sys.stderr)
            return 2
        if a.json:
            rows = [{"code": code, "object": obj or None, "detail": detail} for code, obj, detail in issues]
            print(json.dumps({"ok": not issues, "count": len(issues), "issues": rows}, ensure_ascii=False))
        else:
            for i in issues:
                print("\t".join(i))
            print(f"{len(issues)} lỗi" if issues else "Đạt", file=sys.stderr)
        return 1 if issues else 0

    if os.path.exists(a.output) and not a.force:
        print(f"Lỗi: {a.output} đã có. Thêm -f để ghi đè.", file=sys.stderr)
        return 1
    try:
        src = a.input if a.cmd == "fix" else download(a.cache, progress=progress_printer())
        rep = fix(src, a.output, zh=a.zh, add_labels=not a.no_labels, overwrite=a.force)
    except (OSError, RuntimeError, ValueError) as e:
        print(f"Lỗi: {e}", file=sys.stderr)
        return 1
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
