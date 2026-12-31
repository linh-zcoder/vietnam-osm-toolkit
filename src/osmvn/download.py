"""Tải dữ liệu OSM Việt Nam từ Geofabrik."""
import glob
import hashlib
import http.client
import os
import time
import urllib.error
import urllib.request

URL = "https://download.geofabrik.de/asia/vietnam-latest.osm.pbf"
UA = {"User-Agent": "osmvn"}
WAITS = (2, 5, 15, 30, 60)  # giây chờ giữa các lần thử


def download(dst="vietnam-latest.osm.pbf", url=URL, progress=None):
    """Tải và đối chiếu MD5. Bỏ qua nếu file đã có và đúng bản mới nhất.

    Mất kết nối thì tự thử lại và tải tiếp phần còn thiếu, kể cả ở lần chạy sau.
    """
    dst = os.fspath(dst)
    want = _retry(url, lambda: _read_md5(url))
    if os.path.exists(dst) and _md5(dst) == want:
        return dst
    # tên file tạm gắn với phiên bản, để không nối nhầm hai bản khác nhau
    tmp = f"{dst}.{want[:8]}.part"
    for old in glob.glob(glob.escape(dst) + ".*.part"):
        if old != tmp:
            os.remove(old)
    _retry(url, lambda: _fetch(url, tmp, progress), size=lambda: os.path.getsize(tmp) if os.path.exists(tmp) else 0)
    if _md5(tmp) != want:
        os.remove(tmp)
        raise OSError("MD5 không khớp, file tải về bị lỗi. Thử lại sau.")
    os.replace(tmp, dst)
    return dst


def _retry(url, action, size=lambda: 0):
    failures, seen = 0, size()
    while True:
        try:
            return action()
        except (OSError, http.client.HTTPException) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code < 500 and e.code != 429:
                raise OSError(f"Máy chủ trả lỗi {e.code} khi tải {url}") from e
            if size() > seen:  # có tải thêm được thì đếm lại từ đầu
                failures, seen = 0, size()
            if failures == len(WAITS):
                raise OSError(f"Không tải được {url} sau {failures + 1} lần thử ({getattr(e, 'reason', None) or e}). "
                              "Chạy lại sau để tải tiếp, hoặc tự tải file này rồi dùng `osmvn fix`.") from e
            time.sleep(WAITS[failures])
            failures += 1


def _open(url, headers=()):
    return urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **dict(headers)}), timeout=60)


def _read_md5(url):
    with _open(url + ".md5") as r:
        return r.read().decode().split()[0]


def _fetch(url, tmp, progress):
    done = os.path.getsize(tmp) if os.path.exists(tmp) else 0
    try:
        r = _open(url, {"Range": f"bytes={done}-"} if done else {})
    except urllib.error.HTTPError as e:
        if e.code == 416 and done:  # đã đủ file, để bước MD5 quyết định
            return
        raise
    with r:
        if r.status != 206:  # máy chủ không hỗ trợ tải tiếp
            done = 0
        length = r.headers.get("Content-Length")
        total = done + int(length) if length else 0
        with open(tmp, "ab" if done else "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
    if done < total:
        raise ConnectionError(f"mất kết nối ở {done / 1e6:.0f}/{total / 1e6:.0f} MB")


def _md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()
