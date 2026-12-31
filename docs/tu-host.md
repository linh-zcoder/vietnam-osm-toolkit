# Dựng bản đồ tự host

Một bản đồ Việt Nam đầy đủ trên máy của bạn: hiển thị, tìm kiếm và chỉ đường, đã sửa biển đảo và tỉnh thành. Khi chạy, bản đồ không gọi dịch vụ bên ngoài và không cần API key.

## Chạy nhanh

Chọn một trong hai cách. Cả hai cho ra cùng một bản đồ ở <http://localhost:8080>.

**Dockerfile**, chỉ cần Docker:

```bash
docker build -t ban-do https://github.com/linh-zcoder/vietnam-osm-toolkit.git
docker run -d --name ban-do --restart unless-stopped -p 127.0.0.1:8080:8080 ban-do
```

**Lệnh `osmvn`**, cần thêm Python, hợp khi bạn cập nhật dữ liệu thường xuyên:

```bash
pip install git+https://github.com/linh-zcoder/vietnam-osm-toolkit
osmvn map up
```

`osmvn map up` bị ngắt giữa chừng thì chạy lại, phần đã xong được bỏ qua.

## Chọn service

| Service | Việc | Công cụ |
|---|---|---|
| `tiles` | Tile, font và style của bản đồ | [Martin](https://github.com/maplibre/martin), viết bằng Rust |
| `search` | Tìm địa điểm, đổi toạ độ thành địa chỉ | [Tachyon](https://github.com/marselnenaj/tachyon), viết bằng Rust |
| `route` | Chỉ đường xe máy, ô tô, xe đạp, đi bộ. Vùng đi tới được | [Valhalla](https://github.com/valhalla/valhalla), viết bằng C++ |

Mặc định chạy cả ba. Ghi tên service để chỉ dựng và chạy những cái bạn cần:

```bash
osmvn map up tiles search
```

Lần sau `up` và `update` nhớ lựa chọn này. Muốn thêm chỉ đường thì ghi đủ `osmvn map up tiles search route`.

Với Dockerfile, thêm `--build-arg SERVICES="tiles search"` vào `docker build`. Image đủ ba service cũng tắt bớt được khi chạy, bằng `-e SERVICES="tiles search"`.

Trang bản đồ mẫu và cổng chung do [Caddy](https://caddyserver.com/) phục vụ, luôn chạy kèm.

## Yêu cầu máy

Mức tối thiểu cho dữ liệu cả nước. Lệnh không chặn máy yếu hơn, chỉ nhắc khi RAM hoặc ổ đĩa có vẻ thiếu.

| Bạn muốn | CPU | RAM | Ổ đĩa trống |
|---|---|---|---|
| Dựng rồi chạy bằng `osmvn map up` | 2 nhân | 4 GB | 10 GB |
| Dựng rồi chạy bằng `docker build` | 2 nhân | 4 GB | 20 GB |
| Chỉ chạy bản đồ đã dựng ở máy khác | 1 nhân | 1 GB | 5 GB |
| Chỉ sửa dữ liệu, không dựng bản đồ | 1 nhân | 1 GB | 2 GB |

- CPU 64-bit, x86 hoặc ARM. Máy x86 cần có AVX2 (đời 2013-2015 trở đi).
- Cần [Docker](https://docs.docker.com/get-docker/). Dùng `osmvn map` thì thêm Python 3.10 trở lên.
- Trên macOS và Windows, RAM ở đây là phần cấp cho Docker, chỉnh trong phần cài đặt của Docker Desktop hay Rancher Desktop. Có máy mặc định chỉ cấp 2 GB.
- Bỏ `route` không giảm được RAM lúc dựng, vì tạo tile là bước nặng nhất.
- `docker build` cần nhiều ổ đĩa hơn vì Docker giữ cache. Dựng xong, chạy `docker builder prune` để lấy lại.

Số đo cả nước, máy 2 nhân. Cột "Máy chủ" là `docker build` trong môi trường giới hạn 2 nhân, 3,8 GB RAM, không swap. Cột "Mac" là máy chip Apple, Docker được cấp 2 nhân, 8 GB, đo với bản trước.

| Bước | Máy chủ | Mac | RAM cao nhất | Kết quả |
|---|---:|---:|---:|---:|
| Sửa dữ liệu, chưa tính tải | | 2 phút | 0,3 GB | 414 MB |
| Tạo tile | 6 phút | 4 phút | 2,6 GB | 430 MB |
| Tạo chỉ mục tìm kiếm | 1 phút | 23 giây | 1,4 GB | 30 MB |
| Tạo đồ thị đường | 4-5 phút | 10 phút | 1,2 GB | 1,2 GB |

Khi mới chạy, cả bốn container dùng khoảng 260 MB. Con số tăng dần tới khoảng 600 MB nếu có nhiều truy vấn đường dài. Bản Dockerfile đã chạy trọn với giới hạn 700 MB.

### Dựng ở máy khác rồi chép sang

Dùng khi máy chủ có dưới 4 GB RAM. Hai máy phải cùng loại chip, x86 hoặc ARM.

```bash
docker build -t ban-do https://github.com/linh-zcoder/vietnam-osm-toolkit.git
docker save ban-do | gzip | ssh user@may-chu 'gunzip | docker load'
```

Trên máy chủ, chỉ cần chạy lệnh `docker run` ở mục [Chạy nhanh](#chạy-nhanh).

## Lệnh

| Lệnh | Việc |
|---|---|
| `osmvn map up [SERVICE ...]` | Dựng phần còn thiếu rồi chạy |
| `osmvn map update` | Tải dữ liệu mới, dựng lại. Bản cũ vẫn chạy cho tới khi dựng xong |
| `osmvn map status` | Xem service nào đang chạy. Thoát mã 1 nếu có service hỏng |
| `osmvn map down` | Dừng, giữ nguyên dữ liệu |

Mọi lệnh nhận `--dir THƯ_MỤC` nếu không muốn dùng thư mục `ban-do`. Lệnh `up` nhận thêm:

| Tuỳ chọn | Ý nghĩa |
|---|---|
| `--port 9000` | Đổi cổng, mặc định 8080 |
| `--bind 0.0.0.0` | Cho máy khác truy cập. Mặc định chỉ máy này |
| `--pbf FILE` | Dùng file đã chạy `osmvn fix`, không tải từ Geofabrik |

Với Dockerfile, đổi cổng bằng `-p`. Cập nhật dữ liệu bằng `docker build --no-cache` rồi tạo lại container. Muốn dùng file có sẵn thì clone repo, đặt file cạnh Dockerfile với tên `vietnam-osmvn.osm.pbf`.

## Dùng trong ứng dụng

Style có nhãn tiếng Việt, dùng được với MapLibre trên web, Android và iOS:

```js
new maplibregl.Map({ container: 'map', style: 'http://localhost:8080/tiles/style/vietnam' })
```

```bash
# Tìm địa điểm
curl 'http://localhost:8080/search/api?q=ho+hoan+kiem&limit=5'

# Toạ độ thành địa chỉ
curl 'http://localhost:8080/search/reverse?lat=21.0285&lon=105.8542'

# Chỉ đường xe máy Hà Nội - Hải Phòng, lời dẫn tiếng Việt
curl -G 'http://localhost:8080/route/route' --data-urlencode 'json={
  "locations": [{"lat": 21.0285, "lon": 105.8542}, {"lat": 20.8449, "lon": 106.6881}],
  "costing": "motor_scooter", "language": "vi-VN"}'

# Vùng xe máy đi tới được trong 15 phút, trả về GeoJSON
curl -G 'http://localhost:8080/route/isochrone' --data-urlencode 'json={
  "locations": [{"lat": 21.0285, "lon": 105.8542}],
  "costing": "motor_scooter", "contours": [{"time": 15}]}'
```

`costing` nhận `motor_scooter`, `auto`, `truck`, `bicycle`, `pedestrian` và các loại khác. Với xe máy, hãy dùng `motor_scooter`, vì `motorcycle` mặc định đi cả cao tốc. Tốc độ chỉnh được bằng `"costing_options": {"motor_scooter": {"top_speed": 60}}`. Ví dụ Hà Nội - Hải Phòng, dữ liệu cuối tháng 12/2026:

| Cách gọi | Quãng đường | Thời gian | Đi cao tốc |
|---|---:|---:|---|
| `motor_scooter` | 105 km | 163 phút | Không |
| `motor_scooter`, `top_speed` 60 | 114 km | 124 phút | Không |
| `motor_scooter`, `top_speed` 70 | 105 km | 100 phút | Không |
| `motorcycle` | 111 km | 75 phút | Có |
| `motorcycle`, `exclude_highways` true | 105 km | 89 phút | Không |
| `auto` | 124 km | 73 phút | Có |

Dưới `/route/` chỉ mở `route`, `isochrone`, `sources_to_targets`, `optimized_route`, `trace_route`, `locate` và `status`. Muốn mở thêm thì sửa `src/osmvn/stack/Caddyfile`.

 Tham số đầy đủ nằm trong tài liệu của [Tachyon](https://github.com/marselnenaj/tachyon#http-api--operations) và [Valhalla](https://valhalla.github.io/valhalla/).

## Đưa lên máy chủ

Đặt một reverse proxy có HTTPS phía trước cổng 8080. Với Caddy, cấu hình chỉ có vậy:

```caddyfile
bando.example.com {
	reverse_proxy localhost:8080
}
```

Bản đồ tự nhận tên miền, không cần dựng lại. Nếu dùng proxy khác, hãy cho nó gửi header `Host` và `X-Forwarded-Proto`. Các API không có đăng nhập, nên hãy giới hạn số request ở proxy trước khi mở công khai.

Cập nhật hằng tuần bằng cron:

```cron
0 2 * * 0  osmvn map update --dir /srv/ban-do
```

## Nguồn dữ liệu

| Dữ liệu | Nguồn |
|---|---|
| OpenStreetMap Việt Nam | [Geofabrik](https://download.geofabrik.de/asia/vietnam.html), cập nhật hằng ngày |
| Vùng biển | [osmdata.openstreetmap.de](https://osmdata.openstreetmap.de/data/water-polygons.html), khoảng 900 MB |
| Cấu trúc tile | [OpenMapTiles](https://openmaptiles.org/schema/), theo cấu hình của Martin |
| Font | [Noto Sans](https://github.com/notofonts/notofonts.github.io) |

Bản đồ phải ghi nguồn "© OpenMapTiles © những người đóng góp OpenStreetMap". Style đã có sẵn dòng này.

## Biển đảo trên bản đồ

- Nhãn Hoàng Sa, Trường Sa và Biển Đông lấy thẳng từ bảng tên của `osmvn`, nên hiện ngay khi nhìn cả nước.
- File Geofabrik không có dữ liệu Hoàng Sa và thiếu phần lớn Trường Sa. Nhãn đảo và kết quả tìm kiếm vẫn đủ, nhưng không có chi tiết trên đảo như đường, nhà.
- Style không vẽ ranh giới trên biển, và tile không dùng Natural Earth. Nếu dùng style khác, hãy tự kiểm tra lại.

## Giới hạn

- **Đã thử tới đâu:** chạy trọn bộ trên Linux x86-64, Linux ARM64 và macOS chip Apple (Rancher Desktop). Trên Windows và Mac chip Intel mới thử phần sửa dữ liệu.
- **Chỉ đường xe máy:** tuyến và thời gian dựa trên thẻ đường của OSM và cách tính chung của Valhalla, chưa chỉnh riêng cho Việt Nam. Đường cấm xe máy theo giờ có thể còn thiếu.
- **Giao thông:** thời gian đi không tính tắc đường.
- **Số nhà:** chỉ tìm được số nhà đã có trong OSM, ở Việt Nam còn thiếu nhiều.
- **Giấy phép:** Valhalla dùng MIT. Martin và Tachyon dùng MIT hoặc Apache-2.0. Caddy dùng Apache-2.0.

## Xử lý sự cố

- **Xem log:** `docker compose -f ban-do/compose.yaml logs`, hoặc `docker logs ban-do` với Dockerfile.
- **Lỗi mã 137:** hết RAM lúc dựng. Tăng bộ nhớ cho Docker hoặc dựng ở máy mạnh hơn. Chạy lại `osmvn map up` thì không phải làm lại phần đã xong.
- **"Không tải được image" kèm "allowed images":** Rancher Desktop đang giới hạn image. Vào Preferences, phần Allowed Images, thêm `ghcr.io/maplibre/martin`, `ghcr.io/marselnenaj/tachyon`, `ghcr.io/valhalla/valhalla` và `caddy`, không ghi phiên bản. Dùng Dockerfile thì thêm cả `python`.
- **"Không xác minh được chứng chỉ" trên macOS:** Python tải từ python.org chưa có chứng chỉ gốc. Chạy file `Install Certificates.command` trong thư mục Python ở Applications.
- **Cổng 8080 đã bị chiếm:** thêm `--port 9000`, hoặc `-p 9000:8080` với Dockerfile.

Vẫn lỗi thì [mở issue](https://github.com/linh-zcoder/vietnam-osm-toolkit/issues/new/choose).
