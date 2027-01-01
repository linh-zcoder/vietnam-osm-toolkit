import hashlib
import re
import ssl
import sys
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from osmvn import download as dl_func
from osmvn.__main__ import main

dl = sys.modules["osmvn.download"]
DATA = bytes(range(256)) * 20000  # 5 MB


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setattr(dl, "WAITS", (0, 0, 0))
    state = {"cuts": 0, "refuse": 0, "ranges": [], "range_ok": True, "etag": '"a"', "md5": hashlib.md5(DATA).hexdigest()}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_HEAD(self):
            self.send_response(200)
            self.send_header("ETag", state["etag"])
            self.end_headers()

        def do_GET(self):
            if state["refuse"]:
                state["refuse"] -= 1
                return self.connection.close()
            if self.path == "/404.md5":
                return self.send_error(404)
            if self.path.endswith(".md5"):
                body = f"{state['md5']}  x.pbf\n".encode()
                self.send_response(200)
            else:
                rng = self.headers.get("Range")
                state["ranges"].append(rng)
                if self.headers.get("If-Range", state["etag"]) != state["etag"]:
                    rng = None
                start = int(re.match(r"bytes=(\d+)-", rng)[1]) if rng and state["range_ok"] else 0
                if start >= len(DATA):
                    return self.send_error(416)
                body = DATA[start:]
                self.send_response(206 if start else 200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if not self.path.endswith(".md5") and state["cuts"]:
                state["cuts"] -= 1
                body = body[: len(body) // 2]
            self.wfile.write(body)

    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    state["url"] = f"http://127.0.0.1:{s.server_port}/x.pbf"
    yield state
    s.shutdown()


def test_resumes_after_cuts(server, tmp_path):
    server.update(cuts=6, refuse=2)  # nhiều lần đứt hơn số lần thử, nhưng lần nào cũng tải thêm được
    out = dl_func(tmp_path / "a.pbf", url=server["url"])
    assert open(out, "rb").read() == DATA
    assert server["ranges"][0] is None and all(server["ranges"][1:])
    assert [p.name for p in tmp_path.iterdir()] == ["a.pbf"]
    n = len(server["ranges"])
    dl_func(tmp_path / "a.pbf", url=server["url"])
    assert len(server["ranges"]) == n  # đúng bản mới nhất thì không tải lại


def test_server_without_range(server, tmp_path):
    server.update(cuts=2, range_ok=False)
    assert open(dl_func(tmp_path / "a.pbf", url=server["url"]), "rb").read() == DATA


def test_part_of_other_version_is_discarded(server, tmp_path):
    (tmp_path / "a.pbf.deadbeef.part").write_bytes(b"cu")
    full = tmp_path / f"a.pbf.{server['md5'][:8]}.part"
    full.write_bytes(DATA)  # bị ngắt ngay trước bước MD5
    dl_func(tmp_path / "a.pbf", url=server["url"])
    assert [p.name for p in tmp_path.iterdir()] == ["a.pbf"]


def test_bad_md5(server, tmp_path):
    server["md5"] = "0" * 32
    with pytest.raises(OSError, match="MD5"):
        dl_func(tmp_path / "a.pbf", url=server["url"])
    assert not list(tmp_path.iterdir())


def test_missing_certificates_stop_at_once(monkeypatch, tmp_path):
    calls = []

    def fail(*a, **k):
        calls.append(1)
        raise urllib.error.URLError(ssl.SSLCertVerificationError("no issuer"))

    monkeypatch.setattr(dl.urllib.request, "urlopen", fail)
    with pytest.raises(OSError, match="SSL_CERT_FILE"):
        dl_func(tmp_path / "a.pbf")
    assert len(calls) == 1


def test_progress_in_a_log_file_is_sparse(capsys):
    show = dl.progress_printer()
    for i in range(1001):
        show(i * 10**6, 10**9)
    assert len(capsys.readouterr().err.splitlines()) == 11


def test_clear_errors(server, tmp_path):
    with pytest.raises(OSError, match="lỗi 404"):
        dl_func(tmp_path / "a.pbf", url=server["url"].replace("x.pbf", "404"))
    server["refuse"] = 99
    with pytest.raises(OSError, match="sau 4 lần thử"):
        dl_func(tmp_path / "a.pbf", url=server["url"])


def test_cli_errors_without_traceback(tmp_path, capsys, monkeypatch):
    out = tmp_path / "o.osm.pbf"
    out.touch()
    monkeypatch.setattr("osmvn.__main__.download", lambda *a, **k: pytest.fail("không được tải khi file ra đã có"))
    assert main(["build", "-o", str(out)]) == 1
    assert "-f" in capsys.readouterr().err
    assert main(["check", str(tmp_path / "khong-co.pbf")]) == 2
    assert main(["fix", str(tmp_path / "khong-co.pbf"), "-o", str(tmp_path / "x.osm.pbf")]) == 1
    assert "Lỗi" in capsys.readouterr().err


def test_report_cannot_overwrite_cache(tmp_path, capsys, monkeypatch):
    cache = str(tmp_path / "cache.osm.pbf")
    monkeypatch.setattr("osmvn.__main__.download", lambda *a, **k: pytest.fail("không được tải trước khi kiểm tra --report"))
    assert main(["build", "--cache", cache, "-o", str(tmp_path / "ra.osm.pbf"), "--report", cache]) == 1
    assert "--report" in capsys.readouterr().err


def test_stack_fetch_resumes_the_same_version_only(server, tmp_path):
    from osmvn.stack import _fetch
    dst, quiet = tmp_path / "bien.zip", lambda *_: None
    server["cuts"] = 1
    assert _fetch(server["url"], dst, log=quiet).read_bytes() == DATA
    assert server["ranges"] == [None, f"bytes={len(DATA) // 2}-"]
    # Lần chạy sau: máy chủ đã có bản khác thì bỏ phần tải dở.
    dst.unlink()
    server["ranges"].clear()
    (tmp_path / "bien.zip.00000000.part").write_bytes(b"ban cu")
    assert _fetch(server["url"], dst, log=quiet).read_bytes() == DATA
    assert server["ranges"] == [None] and list(tmp_path.iterdir()) == [dst]
    # File đổi ngay giữa lúc tải.
    server["etag"] = '"b"'
    part = tmp_path / "p"
    part.write_bytes(b"x" * 10)
    dl.resume(server["url"], part, version='"a"')
    assert part.read_bytes() == DATA
