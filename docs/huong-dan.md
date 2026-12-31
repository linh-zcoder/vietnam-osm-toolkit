# Hướng dẫn sử dụng

## Các lệnh

### `osmvn build`

Tải `vietnam-latest.osm.pbf` từ Geofabrik, đối chiếu MD5 rồi sửa. File gốc được giữ lại và chỉ tải lại khi Geofabrik có bản mới.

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

Tìm những chỗ còn sai. In mỗi lỗi một dòng, thoát mã 0 khi đạt và mã 1 khi còn lỗi, nên dùng được trong CI.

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
| `bo_tinh_cu` | Xoá ranh giới tỉnh đã sáp nhập |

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

**`MD5 không khớp`.** Geofabrik đang thay file đúng lúc tải. Chạy lại sau vài phút.

**File Geofabrik có đủ hai quần đảo không?** Chưa được xác nhận. Phần đảo thiếu sẽ có nhãn do lib thêm vào, nhưng không có đường bờ. Muốn đủ hình, hãy cắt từ file OSM toàn cầu bằng `osmium extract` với vùng phủ tới kinh độ 118.
