"""Tải dữ liệu OSM Việt Nam từ Geofabrik."""
import hashlib
import os
import urllib.request

URL = "https://download.geofabrik.de/asia/vietnam-latest.osm.pbf"
UA = {"User-Agent": "osmvn"}


def download(dst="vietnam-latest.osm.pbf", url=URL, progress=None):
    """Tải và đối chiếu MD5. Bỏ qua nếu file đã có và đúng bản mới nhất."""
    dst = os.fspath(dst)
    with urllib.request.urlopen(urllib.request.Request(url + ".md5", headers=UA), timeout=60) as r:
        want = r.read().decode().split()[0]
    if os.path.exists(dst) and _md5(dst) == want:
        return dst
    tmp = dst + ".part"
    h, done = hashlib.md5(), 0
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        while chunk := r.read(1 << 20):
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    if h.hexdigest() != want:
        os.remove(tmp)
        raise OSError("MD5 không khớp, file tải về bị lỗi. Thử lại sau.")
    os.replace(tmp, dst)
    return dst


def _md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()
