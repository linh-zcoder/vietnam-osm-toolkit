"""Dựng bản đồ tự host: tile, tìm kiếm và chỉ đường chạy qua Docker."""
import hashlib
import json
import os
import shutil
import socket
import subprocess
import tarfile
import time
import urllib.request
from pathlib import Path

from ..download import download, progress_printer, resume, version_of
from ..engine import fix
from . import searchdata
from .style import build_style

# Ghim cả digest để hai máy dựng ra cùng một bản đồ. Nâng cấp thì đổi ở đây và trong Dockerfile.
IMAGES = {
    "tiles": "ghcr.io/maplibre/martin:2.1.0"
             "@sha256:9c65d7f9cff64805d9cc0a1e7d36ce37e5ed525949d1c9a1ea19f8dcbc7d1493",
    "search": "ghcr.io/marselnenaj/tachyon:0.2.21"
              "@sha256:841e6bca2fc5ab3dc895acd534c398b1d0ea5e6f6455022365c70e2c7bb9d802",
    "route": "ghcr.io/valhalla/valhalla:3.9.3"
             "@sha256:cf618ccafdead96829282acc81a70aa00947c2f28ddcf118f0194acf2fbc7e9d",
    "web": "caddy:2.10@sha256:c3d7ee5d2b11f9dc54f947f68a734c84e9c9666c92c88a7f30b9cba5da182adb",
}
BINARIES = {"tiles": "martin", "search": "tachyon"}
SERVICES = ("tiles", "search", "route")
OUTPUTS = {"tiles": "tiles/vietnam.mbtiles", "search": "search/vn.idx", "route": "route/valhalla.tar"}
HEALTH = {"tiles": "health", "search": "health", "route": "status"}
INNER = {"tiles": 3000, "search": 8789, "route": 8002}

SCHEMA_URL = "https://raw.githubusercontent.com/maplibre/martin/martin-v2.1.0/docs/snippets/openmaptiles.yaml"
SCHEMA_SHA = "7180d2e583acf28b093a1a082c21104d5184a4fe03a52fedff3f3dbe3901b606"
WATER_URL = "https://osmdata.openstreetmap.de/download/water-polygons-split-3857.zip"
FONT_URL = ("https://raw.githubusercontent.com/notofonts/notofonts.github.io/"
            "e0ddd89f2ace818daaa29029b6f19374b8ce4d77/fonts/NotoSans/full/ttf/")
FONTS = {
    "NotoSans-Regular.ttf": "f5f552c8c5edb61fe6efb824baf4d4de47b1a8689ab4925ff43f7bd6a4ebece5",
    "NotoSans-Bold.ttf": "3a08a47daa00cade516425c15c57615aef2fd418ec9811a7b9f465088f92cc05",
    "NotoSans-Italic.ttf": "126522ae1bb9cd92120287fc47dfc74ef981e73931d93e52c565fb7e09b2d74a",
}
MAPLIBRE_URL = "https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-6.23.1.tgz"
MAPLIBRE_SHA1 = "55a13d00794d0ebd8bd331cc7017500427769677"
MAPLIBRE_FILES = ("maplibre-gl.mjs", "maplibre-gl-shared.mjs", "maplibre-gl-worker.mjs", "maplibre-gl.css")

HERE = Path(__file__).parent
# Caddy điền địa chỉ thật vào đây khi trình duyệt gọi.
TILES_URL = "{{.Req.Header.Get `X-Forwarded-Proto` | default `http`}}://{{.Req.Host}}/tiles"

# Đất liền, Hoàng Sa, Trường Sa và thềm lục địa phía nam.
BBOX = "102.0,6.0,118.0,23.5"
FREE_GB = 10  # đo được cao nhất 7,5 GB, gồm cả image
RAM_GB = 3.5  # máy ghi 4 GB thường chỉ còn chừng này cho Docker. Đã dựng được cả nước với 3 GB


class StackError(RuntimeError):
    """Lỗi người dùng tự xử lý được, in ra không kèm traceback."""


def _run(cmd, **kw):
    try:
        return subprocess.run(cmd, check=True, **kw)
    except FileNotFoundError:
        raise StackError(f"Không tìm thấy lệnh {cmd[0]}.") from None
    except subprocess.CalledProcessError as e:
        hint = " Có thể do hết RAM, hãy tăng bộ nhớ cho Docker." if e.returncode == 137 else ""
        raise StackError(f"Lệnh lỗi (mã {e.returncode}): {' '.join(map(str, cmd))}{hint}") from None


def _output(cmd):
    return _run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout.strip()


def _in_use(host, port):
    """Có chương trình nào đang nghe ở cổng này không."""
    try:
        socket.create_connection((host, port), timeout=1).close()
        return True
    except OSError:
        return False


def _fetch(url, dst, sha256=None, log=print):
    """Tải ra file .part rồi mới đổi tên. Bị ngắt thì lần sau tải tiếp, trừ khi file trên máy chủ đã đổi."""
    if dst.exists():
        return dst
    log(f"  tải {url}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    version = version_of(url)
    tag = hashlib.sha256((version or "").encode()).hexdigest()[:8]
    tmp = dst.with_name(f"{dst.name}.{tag}.part")
    for old in dst.parent.glob(f"{dst.name}.*part"):
        if old != tmp or not version:
            old.unlink()
    resume(url, tmp, progress_printer() if dst.suffix == ".zip" else None, version)
    if sha256 and hashlib.sha256(tmp.read_bytes()).hexdigest() != sha256:
        tmp.unlink()
        raise StackError(f"SHA-256 không khớp: {url}")
    os.replace(tmp, dst)
    return dst


class Stack:
    """Một bản đồ trong thư mục `root`. Bỏ trống services, bind, port thì dùng giá trị của lần `up` trước."""

    def __init__(self, root="ban-do", *, services=None, bind=None, port=None, bbox=BBOX, log=print, native=False):
        self.root = Path(root).resolve()
        self.bbox, self.log = bbox, log
        self.native = native  # chạy thẳng martin, tachyon thay vì qua Docker. Khi đó root phải là /w
        self.state_file = self.root / "state.json"
        old = self._state().get("options", {})
        if bad := set(services or ()) - set(SERVICES):
            raise StackError(f"Không có service {', '.join(sorted(bad))}. Chọn trong: {', '.join(SERVICES)}.")
        self.services = [s for s in SERVICES if s in (services or old.get("services", SERVICES))]
        self.bind = bind or old.get("bind", "127.0.0.1")
        self.port = port or old.get("port", 8080)
        self.url = f"http://{'localhost' if self.bind in ('127.0.0.1', '0.0.0.0') else self.bind}:{self.port}"

    # --- từng bước -------------------------------------------------------

    def up(self, pbf=None, refresh=False):
        """Dựng những phần còn thiếu rồi chạy. Gọi lại nhiều lần được."""
        self.check_docker()
        self.root.mkdir(parents=True, exist_ok=True)
        self.check_port()
        self.check_resources(refresh)
        self.pull()
        self.build(self.data(pbf, refresh), self.services)
        self.assets()
        self.write_config()
        self.log("• Chạy các service")
        self.compose("up", "-d", "--force-recreate", "--remove-orphans")
        self.wait()

    def build(self, data, steps=SERVICES):
        key = self._sig(data)
        if "tiles" in steps:
            self._step("tiles", [key, _tag("tiles"), self.bbox, SCHEMA_SHA], OUTPUTS["tiles"],
                       "Tạo tile bằng Martin", lambda out: self._tiles(data, out))
        if "search" in steps:
            self._step("search", [key, _tag("search"), searchdata.INDEX_VERSION], OUTPUTS["search"],
                       "Tạo chỉ mục tìm kiếm bằng Tachyon", lambda out: self._search(data, out))
        if "route" in steps:
            self._step("route", [key, _tag("route")], OUTPUTS["route"],
                       "Tạo đồ thị đường bằng Valhalla", lambda out: self._route(data, out))

    def data(self, pbf, refresh):
        out = self.root / "data/vietnam.osm.pbf"
        if pbf:  # file người dùng đưa vào được coi là đã sửa bằng osmvn fix
            src = Path(pbf).resolve()
            if not src.exists():
                raise StackError(f"Không thấy file {src}")
            if src != out:
                self._step("data", [str(src), self._sig(src)], "data/vietnam.osm.pbf",
                           f"Chép {src.name}", lambda o: shutil.copyfile(src, o))
            return out
        if out.exists() and not refresh:
            return out
        self.log("• Tải dữ liệu OSM từ Geofabrik và sửa biển đảo, tỉnh thành")
        out.parent.mkdir(parents=True, exist_ok=True)
        raw = out.with_name("vietnam-latest.osm.pbf")
        download(raw, progress=progress_printer())
        self._step("data", [self._sig(raw)], "data/vietnam.osm.pbf", "Sửa dữ liệu bằng osmvn",
                   lambda o: fix(raw, o, overwrite=True))
        return out

    def _tiles(self, data, out):
        _fetch(WATER_URL, self.root / "data/water-polygons-split-3857.zip", log=self.log)
        src = _fetch(SCHEMA_URL, self.root / "data/openmaptiles.orig.yaml", SCHEMA_SHA, self.log)
        text = src.read_text(encoding="utf-8").replace("berlin-latest.osm.pbf", f"/w/data/{data.name}")
        text = text.replace("path: water-polygons", "path: /w/data/water-polygons")
        (self.root / "data/openmaptiles.yaml").write_text(text, encoding="utf-8")
        shutil.rmtree(self.root / "tmp/tiles", ignore_errors=True)
        (self.root / "tmp/tiles").mkdir(parents=True)
        self.docker("tiles", "cp", "--mode", "bulk", "--config", "/w/data/openmaptiles.yaml",
                    "--output-file", self._in(out), "--format", "mvt", "--max-zoom", "14",
                    "--bbox", self.bbox, "--memory", "512MiB", "--temp-dir", "/w/tmp/tiles")

    def _search(self, data, out):
        tmp = out.parent / "new"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        src = data.with_name("search.osm.pbf")
        searchdata.build(str(data), src)
        self.docker("search", "build", "--pbf", self._in(src), "--cc", "vn", "--out", self._in(tmp))
        os.replace(tmp / "vn.idx", out)
        shutil.rmtree(tmp)
        src.unlink()

    def _route(self, data, out):
        self.log("  mất từ 3 đến 10 phút với cả nước")
        shutil.copyfile(HERE / "valhalla.sh", self.root / "valhalla.sh")
        self.docker("route", "bash", "/w/valhalla.sh", "build", self._in(data), self._in(out), "/w/tmp/route")

    def assets(self):
        for name, sha in FONTS.items():
            _fetch(FONT_URL + name, self.root / "fonts" / name, sha, self.log)
        web = self.root / "web"
        web.mkdir(exist_ok=True)
        if not all((web / f).exists() for f in MAPLIBRE_FILES):
            tgz = _fetch(MAPLIBRE_URL, self.root / "tmp/maplibre.tgz", log=self.log)
            if hashlib.sha1(tgz.read_bytes()).hexdigest() != MAPLIBRE_SHA1:
                tgz.unlink()
                raise StackError("File MapLibre tải về bị lỗi. Chạy lại lệnh.")
            with tarfile.open(tgz) as t:
                for f in MAPLIBRE_FILES:
                    (web / f).write_bytes(t.extractfile(f"package/dist/{f}").read())
        for f in HERE.glob("web/*"):
            shutil.copyfile(f, web / f.name)
        _json(web / "style.json", build_style(TILES_URL))

    def write_config(self):
        shutil.copyfile(HERE / "Caddyfile", self.root / "Caddyfile")
        (self.root / "compose.yaml").write_text(self.compose_file(), encoding="utf-8")
        state = self._state()
        state["options"] = {"services": self.services, "bind": self.bind, "port": self.port}
        _json(self.state_file, state)

    def compose_file(self):
        cmd = {
            "tiles": ["/w/tiles/vietnam.mbtiles", "--font", "/w/fonts"],
            "search": ["serve", "--data", "/w/search", "--listen", "0.0.0.0:8789"],
            "route": ["bash", "/w/valhalla.sh", "serve", "/w/route/valhalla.tar"],
        }
        services = {}
        for name in self.services:
            mounts = {"tiles": ["tiles", "fonts"], "search": ["search"], "route": ["route", "valhalla.sh"]}[name]
            services[name] = {"image": IMAGES[name], "restart": "unless-stopped", "command": cmd[name],
                              "volumes": [f"./{m}:/w/{m}:ro" for m in mounts]}
        env = {name.upper(): f"{name}:{INNER[name]}" for name in SERVICES}
        services["web"] = {"image": IMAGES["web"], "restart": "unless-stopped",
                           "ports": [f"{self.bind}:{self.port}:8080"],
                           "environment": {**env, "SERVICES": " ".join(self.services)},
                           "volumes": ["./web:/w/web:ro", "./Caddyfile:/etc/caddy/Caddyfile:ro"]}
        # JSON cũng là YAML hợp lệ, nên không cần thêm thư viện yaml.
        return "# Sinh bởi `osmvn map up`, đừng sửa tay.\n" + json.dumps(
            {"name": "osmvn-map", "services": services}, indent=2, ensure_ascii=False) + "\n"

    # --- chạy và theo dõi ------------------------------------------------

    def down(self):
        self._need_compose()
        self.compose("down")

    def status(self):
        """Trả về {service: chạy được hay không}."""
        self._need_compose()
        return {"web": _alive(self.url), **{s: _alive(f"{self.url}/{s}/{HEALTH[s]}") for s in self.services}}

    def wait(self, seconds=180):
        end = time.monotonic() + seconds
        while bad := [s for s, ok in self.status().items() if not ok]:
            if time.monotonic() > end:
                raise StackError(f"Service chưa chạy: {', '.join(bad)}. Xem lỗi: "
                                 f"docker compose -f {self.root / 'compose.yaml'} logs {' '.join(bad)}")
            time.sleep(2)

    def compose(self, *args):
        _run(["docker", "compose", "-f", str(self.root / "compose.yaml"), *args])

    def docker(self, service, *args):
        if self.native:
            return _run([BINARIES[service], *args])
        cmd = ["docker", "run", "--rm", "-v", f"{self.root}:/w"]
        if hasattr(os, "getuid"):  # để file tạo ra thuộc về người chạy lệnh, không phải root
            cmd += ["--user", f"{os.getuid()}:{os.getgid()}"]
        _run([*cmd, IMAGES[service], *args])

    def check_docker(self):
        try:
            _run(["docker", "compose", "version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            _run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except StackError:
            raise StackError("Cần Docker đang chạy và có Docker Compose. "
                             "Cài tại https://docs.docker.com/get-docker/") from None

    def check_port(self):
        """Báo ngay nếu cổng đang bị chương trình khác giữ, thay vì sau khi dựng xong."""
        host = "localhost" if self.bind == "0.0.0.0" else self.bind
        if _in_use(host, self.port) and not self._owns_port():
            raise StackError(f"Cổng {self.port} đang có chương trình khác dùng. "
                             "Chọn cổng khác, ví dụ: osmvn map up --port 9000")

    def _owns_port(self):
        if self._state().get("options", {}).get("port") != self.port or not (self.root / "compose.yaml").exists():
            return False
        return bool(_output(["docker", "compose", "-f", str(self.root / "compose.yaml"), "ps", "-q", "web"]))

    def check_resources(self, refresh):
        """Chỉ nhắc, không chặn, vì máy yếu hơn mức này vẫn có thể dựng xong."""
        if not refresh and all((self.root / OUTPUTS[s]).exists() for s in self.services):
            return
        free = shutil.disk_usage(self.root).free / 1e9
        if free < FREE_GB:
            self.log(f"Lưu ý: ổ đĩa còn {free:.0f} GB, nên có {FREE_GB} GB. Vẫn dựng tiếp.")
        ram = int(_output(["docker", "info", "--format", "{{.MemTotal}}"]) or 0) / 1e9
        if 0 < ram < RAM_GB and {"tiles", "route"} & set(self.services):
            self.log(f"Lưu ý: Docker chỉ được cấp {ram:.1f} GB RAM, nên có 4 GB. Vẫn dựng tiếp, "
                     "nếu dừng với mã 137 thì tăng RAM trong phần cài đặt của Docker rồi chạy lại.")

    def pull(self):
        """Tải đủ image trước khi dựng, để registry bị chặn thì biết ngay."""
        for name in [*self.services, "web"]:
            try:
                _output(["docker", "image", "inspect", "--format", "{{.Id}}", IMAGES[name]])
            except StackError:
                self.log(f"• Tải image {_tag(name)}")
                try:
                    _run(["docker", "pull", "-q", IMAGES[name]], stdout=subprocess.DEVNULL)
                except StackError:
                    raise StackError(f"Không tải được image {_tag(name)}, xem thông báo của Docker ở trên. "
                                     "Thường do mất mạng, hoặc Docker chỉ cho dùng một số image.") from None

    def _need_compose(self):
        if not (self.root / "compose.yaml").exists():
            raise StackError(f"Chưa có bản đồ ở {self.root}. Chạy `osmvn map up` trước.")

    # --- tránh làm lại việc đã xong ---------------------------------------

    def _step(self, name, inputs, output, title, build):
        """Chỉ dựng lại khi đầu vào đổi. Dựng xong mới thay file cũ, nên bản đồ đang chạy không bị hỏng."""
        out = self.root / output
        sig = hashlib.sha256(json.dumps(inputs).encode()).hexdigest()
        state = self._state()
        if out.exists() and state.get(name) == sig:
            self.log(f"✓ {title} (đã có)")
            return
        self.log(f"• {title}")
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name("new-" + out.name)
        tmp.unlink(missing_ok=True)
        t = time.monotonic()
        build(tmp)
        os.replace(tmp, out)
        state[name] = sig
        _json(self.state_file, state)
        self.log(f"✓ {title} ({time.monotonic() - t:.0f} giây, {out.stat().st_size / 1e6:.0f} MB)")

    def _state(self):
        return json.loads(self.state_file.read_text(encoding="utf-8")) if self.state_file.exists() else {}

    @staticmethod
    def _sig(path):
        st = path.stat()
        return [st.st_size, st.st_mtime_ns]

    def _in(self, path):
        return "/w/" + path.relative_to(self.root).as_posix()


def _tag(service):
    return IMAGES[service].split("@")[0]


def _json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def _alive(url):
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            return r.status == 200
    except OSError:
        return False
