# Dựng bản đồ tự host

`osmvn map up` dựng một bản đồ Việt Nam đầy đủ trên máy của bạn: hiển thị, tìm kiếm và chỉ đường. Dữ liệu đã được `osmvn` sửa biển đảo và tỉnh thành. Khi chạy, bản đồ không gọi dịch vụ bên ngoài và không cần API key.

| Service | Công cụ, viết bằng Rust | Việc | Cổng |
|---|---|---|---|
| `tiles` | [Martin](https://github.com/maplibre/martin) | Tạo tile từ file PBF, phát tile, font và style | 3000 |
| `search` | [Tachyon](https://github.com/marselnenaj/tachyon) | Tìm địa điểm, API kiểu Photon và Nominatim | 8789 |
| `route` | [Itinera](https://github.com/GeoLang/itinera) | Chỉ đường, vùng đi tới được, ma trận thời gian | 5000 |
| `web` | [static-web-server](https://github.com/static-web-server/static-web-server) | Trang bản đồ mẫu, dùng [MapLibre](https://maplibre.org/) | 8080 |

## Yêu cầu máy

- [Docker](https://docs.docker.com/get-docker/) có Docker Compose, và Python 3.10 trở lên.
- CPU x86-64 đời 2013-2015 trở đi (có AVX2). Chưa chạy được trọn bộ trên ARM64, gồm cả Mac chip M, vì Itinera chưa phát hành image cho ARM.
- RAM 8 GB, nên có 16 GB. Trên macOS và Windows, đây là phần RAM cấp cho Docker.
- Ổ đĩa trống 10 GB cho `osmvn map`, hoặc 20 GB cho `docker build` vì Docker giữ thêm cache. Nên dùng SSD.

Số đo trên máy 4 nhân, 16 GB RAM, x86-64, dữ liệu cả nước tải từ Geofabrik ngày 31/12/2026:

| Bước | Thời gian | Kết quả |
|---|---:|---:|
| Tải từ Geofabrik và sửa | 3 phút 43 giây | |
| Tạo tile, zoom 0-14 | 4 phút 7 giây | 387 MB |
| Tạo chỉ mục tìm kiếm | 39 giây | 28 MB |
| Tạo đồ thị đường | 1 phút 23 giây | 1,4 GB |
| **Tổng, gồm tải và khởi động** | **10 phút 26 giây** | **3,3 GB** |

Lúc dựng, cả máy dùng cao nhất 7,3 GB RAM. Khi đang phục vụ, bản đồ dùng 4-5,5 GB RAM, gần như toàn bộ là của Itinera. Bước tạo tile tạm chiếm nhiều ổ đĩa nhất, khoảng 5,5 GB. `osmvn map up` dừng nếu ổ còn dưới 8 GB. Khi `update`, bản cũ được giữ tới lúc dựng xong nên cần thêm khoảng 2 GB.

Máy chủ chỉ phục vụ cũng nên có 8 GB RAM. Nếu không cần chỉ đường, chạy `docker compose -f ban-do/compose.yaml stop route` thì ba service còn lại dùng dưới 100 MB.

## Cách nhanh nhất: Dockerfile

Chỉ cần Docker, không cần Python. [Dockerfile](../Dockerfile) tải dữ liệu, sửa, dựng rồi gom cả bốn service và dữ liệu vào một image:

```bash
docker build -t ban-do https://github.com/linh-zcoder/vietnam-osm-toolkit.git
docker run -d --name ban-do --restart unless-stopped -p 8080:8080 ban-do
```

Mở <http://localhost:8080>. Mọi thứ đi qua một cổng:

| Địa chỉ | Việc |
|---|---|
| `/` | Trang bản đồ mẫu |
| `/tiles/style/vietnam` | Style cho MapLibre |
| `/search/api?q=ho+hoan+kiem` | Tìm địa điểm |
| `/route/route?from=21.0285,105.8542&to=20.8449,106.6881` | Chỉ đường |

- **Image** nặng 3,5 GB. Có thể `docker push` lên registry riêng hoặc `docker save` để chép sang máy khác, máy đó không phải dựng lại.
- **Đổi cổng hoặc tên miền:** không cần dựng lại, địa chỉ tự lấy theo nơi trình duyệt gọi. Sau proxy HTTPS, proxy phải gửi header `Host` và `X-Forwarded-Proto`. Caddy gửi sẵn.
- **Cổng mở ra mạng:** `-p 8080:8080` cho máy khác truy cập. Chỉ dùng trên máy này thì viết `-p 127.0.0.1:8080:8080`.
- **Máy ít RAM:** thêm `-e ROUTE=off` để tắt chỉ đường, khi đó container dùng dưới 100 MB.
- **Cập nhật dữ liệu:** chạy lại `docker build` với `--no-cache`, rồi tạo lại container.
- **Lấy lại ổ đĩa sau khi dựng:** `docker builder prune` xoá cache của Docker, image vẫn còn.
- **Có sẵn file đã sửa:** clone repo, đặt file cạnh Dockerfile với tên `vietnam-osmvn.osm.pbf` rồi `docker build -t ban-do .`. Khi đó không tải từ Geofabrik.

Phần còn lại của trang này nói về lệnh `osmvn map`, hợp khi bạn muốn cập nhật định kỳ hoặc chạy từng service riêng.

## Cài bằng lệnh `osmvn map`

```bash
pip install git+https://github.com/linh-zcoder/vietnam-osm-toolkit
osmvn map up
```

Lệnh tải dữ liệu, sửa, dựng rồi chạy mọi service. Xong thì mở <http://localhost:8080>.

Nếu bị ngắt giữa chừng, chạy lại lệnh cũ. Phần nào xong rồi sẽ được bỏ qua.

| Lệnh | Việc |
|---|---|
| `osmvn map up [THƯ_MỤC]` | Dựng phần còn thiếu rồi chạy. Thư mục mặc định là `ban-do` |
| `osmvn map update` | Tải dữ liệu mới, dựng lại. Bản cũ vẫn chạy cho tới khi dựng xong |
| `osmvn map status` | Xem service nào đang chạy. Thoát mã 1 nếu có service hỏng |
| `osmvn map down` | Dừng, giữ nguyên dữ liệu |

| Tuỳ chọn của `up` | Ý nghĩa |
|---|---|
| `--pbf FILE` | Dùng file có sẵn, không tải từ Geofabrik. File cần chạy `osmvn fix` trước |
| `--memory 2GiB` | RAM Martin dùng để sắp xếp khi tạo tile |
| `--bind 0.0.0.0` | Mở cổng ra mạng. Mặc định chỉ máy này truy cập được |
| `--public-url URL` | Địa chỉ công khai khi đặt sau tên miền |

`update` cũng nhận `--memory`, `--bind` và `--public-url`. Hãy truyền lại đúng các giá trị đã dùng với `up`.

## Dùng trong ứng dụng

Style có nhãn tiếng Việt, dùng được với MapLibre trên web, Android và iOS:

```js
new maplibregl.Map({ container: 'map', style: 'http://localhost:3000/style/vietnam' })
```

```bash
# Tìm địa điểm
curl 'http://localhost:8789/api?q=ho+hoan+kiem&limit=5'

# Toạ độ thành địa chỉ
curl 'http://localhost:8789/reverse?lat=21.0285&lon=105.8542'

# Chỉ đường Hà Nội - Hải Phòng, toạ độ theo thứ tự vĩ độ,kinh độ
curl 'http://localhost:5000/route?from=21.0285,105.8542&to=20.8449,106.6881&profile=car'

# Vùng đi tới được trong 15 phút
curl 'http://localhost:5000/isochrone?lat=21.0285&lon=105.8542&max_seconds=900'
```

`profile` nhận `car`, `truck`, `bicycle`, `pedestrian`. Tham số đầy đủ nằm trong tài liệu của [Tachyon](https://github.com/marselnenaj/tachyon#http-api--operations) và [Itinera](https://github.com/GeoLang/itinera#api-endpoints).

## Đưa lên máy chủ

```bash
osmvn map up --public-url https://bando.example.com
```

Đặt một reverse proxy phía trước để có HTTPS, ví dụ với [Caddy](https://caddyserver.com/):

```caddyfile
bando.example.com {
	handle_path /tiles/* {
		reverse_proxy localhost:3000
	}
	handle_path /search/* {
		reverse_proxy localhost:8789
	}
	handle_path /route/* {
		reverse_proxy localhost:5000
	}
	reverse_proxy localhost:8080
}
```

Các API này không có đăng nhập. Hãy giới hạn số request ở proxy trước khi mở công khai.

Cập nhật hằng tuần bằng cron:

```cron
0 2 * * 0  osmvn map update /srv/ban-do --public-url https://bando.example.com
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
- File Geofabrik không có dữ liệu Hoàng Sa và thiếu phần lớn Trường Sa. Nhãn đảo và kết quả tìm kiếm vẫn đủ vì lấy từ bảng của `osmvn`, nhưng chi tiết trên đảo như đường, nhà thì không có.
- Style không vẽ ranh giới trên biển.
- Tile không dùng Natural Earth, nên không có lớp dữ liệu nào chưa qua `osmvn` ngoài hình vùng biển.

Nếu dùng style khác với tile này, hãy tự kiểm tra lại các điểm trên.

## Giới hạn

- **Xe máy:** Itinera chưa có chế độ này. Dùng `car` thì đường cấm ô tô bị bỏ qua và thời gian có thể sai.
- **Đường dài:** trong thành phố trả lời trong vài chục mili giây, Hà Nội - Hải Phòng khoảng 1 giây, Hà Nội - TP.HCM khoảng 6 giây. Itinera cần khoảng 10 giây chuẩn bị ở yêu cầu đầu tiên. `osmvn map up` tự làm bước này, nhưng khi máy chủ khởi động lại thì yêu cầu đầu tiên vẫn phải chờ.
- **Không tìm được đường:** một số điểm trả về lỗi 404, nhất là với xe đạp. Hãy xử lý trường hợp này trong ứng dụng.
- **Giao thông:** thời gian đi không tính tắc đường.
- **Số nhà:** chỉ tìm được số nhà đã có trong OSM, ở Việt Nam còn thiếu nhiều.
- **Giấy phép:** Itinera dùng [AGPL-3.0](https://github.com/GeoLang/itinera/blob/main/LICENSE). Nếu bạn sửa mã Itinera rồi cho người khác dùng qua mạng, bạn phải công bố phần sửa. Martin và Tachyon dùng giấy phép MIT hoặc Apache.

## Xử lý sự cố

Bản đồ tự host mới được chạy thử trên Linux x86-64. Cấu hình Caddy, macOS, Windows và việc `update` sang dữ liệu mới hơn thì chưa thử. Gặp lỗi thì [mở issue](https://github.com/linh-zcoder/vietnam-osm-toolkit/issues/new/choose).

Xem log: `docker compose -f ban-do/compose.yaml logs route`.

**Lỗi mã 137.** Hết RAM. Tăng bộ nhớ cho Docker, hoặc dựng trên máy mạnh hơn rồi chép cả thư mục `ban-do` sang máy chủ.

**Cổng đã bị chiếm.** Dừng chương trình đang dùng cổng 8080, 3000, 8789 hoặc 5000. Trên macOS, AirPlay Receiver thường giữ cổng 5000.
