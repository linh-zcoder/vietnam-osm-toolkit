"""Dựng bản đồ tự host: tile, tìm kiếm và chỉ đường bằng các service viết bằng Rust, chạy qua Docker."""
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import time
import urllib.request
from pathlib import Path

from ..download import UA, download
from ..engine import fix
from . import searchdata
from .style import build_style

# Ghim phiên bản để hai máy dựng ra cùng một bản đồ. Đổi ở đây khi nâng cấp.
IMAGES = {
    "tiles": "ghcr.io/maplibre/martin:2.1.0",
    "search": "ghcr.io/marselnenaj/tachyon:0.2.21",
    "route": "ghcr.io/geolang/itinera:v0.6.0",
    "web": "joseluisq/static-web-server:2",
}
BINARIES = {"tiles": "martin", "search": "tachyon", "route": "itinera"}
PORTS = {"web": 8080, "tiles": 3000, "search": 8789, "route": 5000}
INNER = {"web": 80, "tiles": 3000, "search": 8789, "route": 3000}
HEALTH = {"web": "/", "tiles": "/health", "search": "/health", "route": "/health"}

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

# Đất liền, Hoàng Sa, Trường Sa và thềm lục địa phía nam.
BBOX = "102.0,6.0,118.0,23.5"
MIN_FREE_GB = 8  # đo được cao nhất 5,2 GB lúc tạo tile, thêm file gốc 0,4 GB, image 0,3 GB và phần dư


class StackError(RuntimeError):
    """Lỗi người dùng tự xử lý được, in ra không kèm traceback."""


def _run(cmd, **kw):
    try:
        subprocess.run(cmd, check=True, **kw)
    except FileNotFoundError:
        raise StackError(f"Không tìm thấy lệnh {cmd[0]}.") from None
    except subprocess.CalledProcessError as e:
        hint = " Có thể do hết RAM, hãy tăng bộ nhớ cho Docker." if e.returncode == 137 else ""
        raise StackError(f"Lệnh lỗi (mã {e.returncode}): {' '.join(map(str, cmd))}{hint}") from None


def _fetch(url, dst, sha256=None, log=print):
    """Tải ra file .part rồi mới đổi tên, để lần chạy bị ngắt không để lại file hỏng."""
    if dst.exists():
        return dst
    log(f"  tải {url}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp, h, done = dst.with_name(dst.name + ".part"), hashlib.sha256(), 0
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        while chunk := r.read(1 << 20):
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
    if total and done != total:
        tmp.unlink()
        raise StackError(f"Tải dở dang: {url}. Chạy lại lệnh để thử lại.")
    if sha256 and h.hexdigest() != sha256:
        tmp.unlink()
        raise StackError(f"SHA-256 không khớp: {url}")
    os.replace(tmp, dst)
    return dst


class Stack:
    def __init__(self, root="ban-do", *, public_url=None, bind="127.0.0.1", bbox=BBOX, memory="2GiB", log=print,
                 native=False):
        self.root = Path(root).resolve()
        self.public_url = public_url.rstrip("/") if public_url else None
        self.bind, self.bbox, self.memory, self.log = bind, bbox, memory, log
        self.native = native  # chạy thẳng martin, tachyon, itinera thay vì qua Docker. Khi đó root phải là /w
        self.state_file = self.root / "state.json"

    def url(self, service):
        """Địa chỉ trình duyệt dùng để gọi một service."""
        if self.public_url:
            return self.public_url + ("" if service == "web" else f"/{service}")
        return f"http://localhost:{PORTS[service]}"

    # --- từng bước -------------------------------------------------------

    def up(self, pbf=None, refresh=False):
        """Dựng những phần còn thiếu rồi chạy. Gọi lại nhiều lần được."""
        self.check_docker()
        self.root.mkdir(parents=True, exist_ok=True)
        free = shutil.disk_usage(self.root).free / 1e9
        if free < MIN_FREE_GB and not (self.root / "tiles/vietnam.mbtiles").exists():
            raise StackError(f"Ổ đĩa còn {free:.0f} GB, cần khoảng {MIN_FREE_GB} GB.")
        self.build(self.data(pbf, refresh))
        self.assets()
        self.write_config()
        self.log("• Chạy các service")
        self.compose("up", "-d", "--force-recreate", "--remove-orphans")
        self.wait()
        # Itinera chuẩn bị chỉ mục ở lần hỏi đầu, mất khoảng 10 giây. Hỏi trước để người dùng khỏi chờ.
        _alive(f"http://localhost:{PORTS['route']}/route?from=21.0285,105.8542&to=21.0245,105.8412", timeout=60)

    def build(self, data, steps=("tiles", "search", "route")):
        key = self._sig(data)
        if "tiles" in steps:
            self._step("tiles", [key, IMAGES["tiles"], self.bbox, SCHEMA_SHA], "tiles/vietnam.mbtiles",
                       "Tạo tile bằng Martin", lambda out: self._tiles(data, out))
        if "search" in steps:
            self._step("search", [key, IMAGES["search"]], "search/vn.idx",
                       "Tạo chỉ mục tìm kiếm bằng Tachyon", lambda out: self._search(data, out))
        if "route" in steps:
            self._step("route", [key, IMAGES["route"]], "route/graph.bin",
                       "Tạo đồ thị đường bằng Itinera", lambda out: self._route(data, out))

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
        out.parent.mkdir(exist_ok=True)
        raw = out.with_name("vietnam-latest.osm.pbf")
        download(raw)
        self._step("data", [self._sig(raw)], "data/vietnam.osm.pbf", "Sửa dữ liệu bằng osmvn",
                   lambda o: fix(raw, o, overwrite=True))
        return out

    def _tiles(self, data, out):
        _fetch(WATER_URL, self.root / "data/water-polygons-split-3857.zip", log=self.log)
        src = _fetch(SCHEMA_URL, self.root / "data/openmaptiles.orig.yaml", SCHEMA_SHA, self.log)
        text = src.read_text(encoding="utf-8").replace("berlin-latest.osm.pbf", f"/w/data/{data.name}")
        text = text.replace("path: water-polygons", "path: /w/data/water-polygons")
        (self.root / "data/openmaptiles.yaml").write_text(text, encoding="utf-8")
        (self.root / "tmp").mkdir(exist_ok=True)
        self.docker("tiles", "cp", "--mode", "bulk", "--config", "/w/data/openmaptiles.yaml",
                    "--output-file", self._in(out), "--format", "mvt", "--max-zoom", "14",
                    "--bbox", self.bbox, "--memory", self.memory, "--temp-dir", "/w/tmp")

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
        # Bỏ qua entrypoint của image: khi chưa có graph.bin, nó ngủ mãi thay vì chạy lệnh.
        self.docker("route", "import", "--input", self._in(data), "--output", self._in(out), entrypoint="itinera")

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
        shutil.copyfile(Path(__file__).parent / "web/index.html", web / "index.html")

    def write_config(self):
        (self.root / "styles").mkdir(exist_ok=True)
        _json(self.root / "styles/vietnam.json", build_style(self.url("tiles")))
        _json(self.root / "web/config.json", {k: self.url(k) for k in ("tiles", "search", "route")})
        (self.root / "compose.yaml").write_text(self.compose_file(), encoding="utf-8")

    def compose_file(self):
        cmd = {
            "tiles": ["/w/tiles/vietnam.mbtiles", "--font", "/w/fonts", "--style", "/w/styles"],
            "search": ["serve", "--data", "/w/search", "--listen", "0.0.0.0:8789", "--cors-origin", "*"],
            "route": ["serve", "--graph", "/w/route/graph.bin", "--bind", "0.0.0.0:3000"],
            "web": None,
        }
        mounts = {"tiles": ["tiles", "fonts", "styles"], "search": ["search"], "route": ["route"]}
        services = {}
        for name, image in IMAGES.items():
            s = {"image": image, "restart": "unless-stopped",
                 "ports": [f"{self.bind}:{PORTS[name]}:{INNER[name]}"]}
            if name == "web":
                s["volumes"] = ["./web:/public:ro"]
                # Mặc định service này nghe trên IPv6 và không khởi động được trên máy tắt IPv6.
                s["environment"] = {"SERVER_HOST": "0.0.0.0", "SERVER_PORT": "80", "SERVER_ROOT": "/public"}
            else:
                s["volumes"] = [f"./{m}:/w/{m}:ro" for m in mounts[name]]
                s["command"] = cmd[name]
            if name == "route":
                s["entrypoint"] = ["itinera"]
            services[name] = s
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
        return {s: _alive(f"http://localhost:{PORTS[s]}{HEALTH[s]}") for s in PORTS}

    def wait(self, seconds=180):
        end = time.monotonic() + seconds
        while bad := [s for s, ok in self.status().items() if not ok]:
            if time.monotonic() > end:
                raise StackError(f"Service chưa chạy: {', '.join(bad)}. Xem lỗi: "
                                 f"docker compose -f {self.root / 'compose.yaml'} logs {' '.join(bad)}")
            time.sleep(2)

    def compose(self, *args):
        _run(["docker", "compose", "-f", str(self.root / "compose.yaml"), *args])

    def docker(self, service, *args, entrypoint=None):
        if self.native:
            return _run([BINARIES[service], *args])
        cmd = ["docker", "run", "--rm", "-v", f"{self.root}:/w"]
        if hasattr(os, "getuid"):  # để file tạo ra thuộc về người chạy lệnh, không phải root
            cmd += ["--user", f"{os.getuid()}:{os.getgid()}"]
        if entrypoint:
            cmd += ["--entrypoint", entrypoint]
        _run([*cmd, IMAGES[service], *args])

    def check_docker(self):
        try:
            _run(["docker", "compose", "version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            _run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except StackError:
            raise StackError("Cần Docker đang chạy và có Docker Compose. "
                             "Cài tại https://docs.docker.com/get-docker/") from None

    def _need_compose(self):
        if not (self.root / "compose.yaml").exists():
            raise StackError(f"Chưa có bản đồ ở {self.root}. Chạy `osmvn map up` trước.")

    # --- tránh làm lại việc đã xong ---------------------------------------

    def _step(self, name, inputs, output, title, build):
        """Chỉ dựng lại khi đầu vào đổi. Dựng xong mới thay file cũ, nên bản đồ đang chạy không bị hỏng."""
        out = self.root / output
        sig = hashlib.sha256(json.dumps(inputs).encode()).hexdigest()
        state = json.loads(self.state_file.read_text()) if self.state_file.exists() else {}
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

    @staticmethod
    def _sig(path):
        st = path.stat()
        return [st.st_size, st.st_mtime_ns]

    def _in(self, path):
        return "/w/" + path.relative_to(self.root).as_posix()


def _json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def _alive(url, timeout=3):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status == 200
    except OSError:
        return False
