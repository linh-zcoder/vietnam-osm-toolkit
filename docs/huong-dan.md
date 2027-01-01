# Hướng dẫn sử dụng

## Yêu cầu máy chủ

Mức dưới đây chỉ tính việc tải và sửa dữ liệu, chưa tính tạo tile hay phục vụ bản đồ.

| | Tối thiểu | Ghi chú |
|---|---|---|
| Hệ điều hành | Linux, macOS hoặc Windows 64-bit | Đã chạy thử trên cả ba |
| Python | 3.10 | CI chạy trên 3.10 và 3.13 |
| CPU | 1 nhân | Lib gần như chỉ dùng một nhân, thêm nhân không nhanh hơn nhiều |
| RAM | 1 GB | `fix` dùng cao nhất khoảng 240 MB, `check` khoảng 210 MB |
| Ổ đĩa trống | 2 GB | Đủ cho file gốc, file kết quả và file tạm khi cập nhật |

Số đo lấy từ file cả nước 414 MB ngày 21/12/2026 trên CPU Xeon 2,3 GHz. Khi chỉ cho dùng một nhân, `fix` mất khoảng 5 phút. `check` cũng mất khoảng 5 phút.

## Nguồn dữ liệu OSM

- [Geofabrik Việt Nam](https://download.geofabrik.de/asia/vietnam.html): nguồn mặc định của `osmvn build`. File tải trực tiếp: <https://download.geofabrik.de/asia/vietnam-latest.osm.pbf>.
- [Planet OSM](https://planet.openstreetmap.org/): file toàn cầu của OpenStreetMap, có bản mới hằng tuần.
- [OSM trên AWS](https://registry.opendata.aws/osm/): bản sao chính thức của Planet OSM trên S3, không cần tài khoản.

### Cắt Việt Nam từ file toàn cầu

File Geofabrik không có hình Hoàng Sa và thiếu phần lớn Trường Sa. Dùng cách này khi bạn cần đủ hình đảo. Cần khoảng 100 GB ổ đĩa trống và công cụ [osmium-tool](https://osmcode.org/osmium-tool/).

```bash
curl -LO https://planet.openstreetmap.org/pbf/planet-latest.osm.pbf
osmium extract --bbox 102,6.5,118,23.5 planet-latest.osm.pbf -o vietnam-goc.osm.pbf
osmvn fix vietnam-goc.osm.pbf -o vietnam.osm.pbf
```

Khung này lấy luôn một phần các nước láng giềng. Muốn gọn hơn, thay `--bbox` bằng `--polygon` với file ranh giới của bạn, nhưng nhớ chừa đủ hai quần đảo.

## Các lệnh

### `osmvn build`

Tải `vietnam-latest.osm.pbf` từ Geofabrik, đối chiếu MD5 rồi sửa. File gốc được giữ lại và chỉ tải lại khi Geofabrik có bản mới. Mất kết nối thì lệnh tự thử lại và tải tiếp phần còn thiếu.

| Tuỳ chọn | Mặc định | Ý nghĩa |
|---|---|---|
| `-o`, `--output` | `vietnam-osmvn.osm.pbf` | File kết quả |
| `--cache` | `vietnam-latest.osm.pbf` | Nơi lưu file gốc |

### `osmvn fix FILE -o KẾT_QUẢ`

Sửa một file có sẵn. File đầu vào không bị thay đổi.

### Tuỳ chọn chung của `build` và `fix`

| Tuỳ chọn | Ý nghĩa |
|---|---|
| `--zh sea` | Chỉ dọn tên tiếng Trung ngoài khơi (mặc định) |
| `--zh all` | Dọn tên tiếng Trung trên cả file, kể cả đất liền |
| `--no-labels` | Không thêm nhãn cho đảo còn thiếu |
| `--report FILE.csv` | Ghi từng thay đổi ra CSV |
| `-f`, `--force` | Ghi đè file kết quả đã có |

### `osmvn check FILE`

Tìm những chỗ còn sai. In mỗi lỗi một dòng, thoát mã 0 khi đạt, mã 1 khi còn lỗi và mã 2 khi không đọc được file, nên dùng được trong CI.

Thêm `--json` để in một đối tượng JSON ra stdout. Lệnh sau lưu kết quả vào file riêng cho CI.

```bash
osmvn check vietnam.osm.pbf --json > kiem-tra.json
```

| Mã thoát | Ví dụ kết quả |
|---|---|
| 0 | `{"ok": true, "count": 0, "issues": []}` |
| 1 | `{"ok": false, "count": 1, "issues": [{"code": "bo_tinh_cu", "object": "n7", "detail": "Kon Tum"}]}` |
| 2 | `{"ok": false, "error": "…"}` |

`count` là số lỗi. Mỗi phần tử trong `issues` có mã lỗi `code`, ID đối tượng OSM `object` và chi tiết `detail`. Nếu lỗi áp dụng cho cả file, chẳng hạn thiếu một tỉnh, `object` là `null`. Khi không đọc được file, `error` chứa thông báo lỗi.

## Đọc file báo cáo

CSV có ba cột: loại, đối tượng OSM (`n` là node, `w` là way, `r` là relation) và chi tiết.

| Loại | Ý nghĩa |
|---|---|
| `sua_the` | Đổi tên hoặc thẻ |
| `them_nhan` | Thêm nhãn cho đảo còn thiếu |
| `bo_don_vi_hanh_chinh` | Xoá hẳn một đơn vị hành chính |
| `cat_don_vi_hanh_chinh` | Cắt phần nằm trong hai quần đảo khỏi một đơn vị lớn hơn |
| `bo_net_ranh_gioi` | Xoá một nét ranh giới, hoặc bỏ thẻ ranh giới khỏi đường bờ biển |
| `bo_duong_luoi_bo` | Xoá đối tượng mang tên đường lưỡi bò |
| `bo_tinh_cu` | Xoá ranh giới hoặc nhãn của tỉnh đã sáp nhập |

`check` dùng thêm: `ten_sai_trong_vung`, `ten_bien_sai`, `duong_luoi_bo`, `thieu_tinh`, `thieu_quan_dao`.

Để xem một đối tượng trên OSM, đổi `r2833102` thành `https://www.openstreetmap.org/relation/2833102`.

## Tạo tile từ file đã sửa

Các lệnh dưới đây theo tài liệu của từng công cụ, chưa được kiểm thử cùng `osmvn`. Hãy xem tài liệu gốc cho phiên bản bạn dùng.

[Planetiler](https://github.com/onthegomap/planetiler), với file nằm trong thư mục `data`:

```bash
docker run -v "$(pwd)/data":/data ghcr.io/onthegomap/planetiler:latest \
  --download --osm-path=/data/vietnam.osm.pbf --output=/data/vietnam.pmtiles
```

[Tilemaker](https://github.com/systemed/tilemaker/blob/master/docs/RUNNING.md):

```bash
tilemaker --input vietnam.osm.pbf --output vietnam.mbtiles \
  --config resources/config-openmaptiles.json \
  --process resources/process-openmaptiles.lua
```

### Chọn trường tên trong style

Dùng `name` hoặc `name:vi`. Nếu style dùng `name:latin` hay `name:en`, nhãn sẽ hiện tên quốc tế:

```json
"text-field": ["coalesce", ["get", "name:vi"], ["get", "name"]]
```

### Kiểm tra lớp Natural Earth

Một số công cụ lấy biên giới, bờ biển và tên biển ở zoom thấp từ Natural Earth. Những lớp này không đi qua `osmvn`. Sau khi tạo tile, hãy xem khu vực Biển Đông ở zoom 0 đến 6. Nếu thấy nét ranh giới hay tên lạ, lọc lớp đó trong style hoặc tắt nguồn Natural Earth trong cấu hình.

## Cập nhật định kỳ

Chạy lại `osmvn build` rồi tạo tile mới. Ví dụ với cron, 2 giờ sáng Chủ nhật:

```cron
0 2 * * 0  cd /srv/map && osmvn build -f -o vietnam.osm.pbf && osmvn check vietnam.osm.pbf && ./build-tiles.sh
```

Không áp file diff của OSM lên file đã sửa. Nhãn thêm vào có thể trùng id với node mới của OSM, và các chỗ đã sửa sẽ bị ghi đè.

## Xử lý sự cố

**`thieu_tinh` khi chạy `check`.** File không phủ hết cả nước, hoặc OSM vừa đổi tên một tỉnh. Nếu file phủ cả nước, hãy mở issue.

**`thieu_quan_dao`.** File không có nhãn quần đảo, thường do chưa chạy `fix` hoặc đã dùng `--no-labels`.

**`Không tải được ... sau 6 lần thử`.** Mạng của bạn không vào được Geofabrik, hoặc máy chủ đang bận. Chạy lại lệnh sau để tải tiếp phần dở. Vẫn không được thì tải [file này](https://download.geofabrik.de/asia/vietnam-latest.osm.pbf) bằng trình duyệt hoặc trên mạng khác, chép về rồi chạy `osmvn fix`.

**`MD5 không khớp`.** Geofabrik đang thay file đúng lúc tải. Chạy lại sau vài phút.

**File Geofabrik có đủ hai quần đảo không?** Không. Theo lần chạy ngày 31/12/2026, file này không có dữ liệu Hoàng Sa, và chỉ có một phần Trường Sa. Lib thêm nhãn cho mọi đảo còn thiếu, tổng cộng 185 nhãn trong lần chạy đó, nhưng không thêm được hình. Muốn đủ hình, hãy [cắt từ file toàn cầu](#cắt-việt-nam-từ-file-toàn-cầu).