<h1 align="center">Vietnam OSM Toolkit</h1>

<p align="center">
Bản đồ OpenStreetMap Việt Nam để tự host, với biển đảo và tỉnh thành đã được sửa đúng.<br>
<b>Tiếng Việt</b> · <a href="README.en.md">English</a>
</p>

<p align="center">
<a href="https://github.com/linh-zcoder/vietnam-osm-toolkit/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/linh-zcoder/vietnam-osm-toolkit/actions/workflows/ci.yml/badge.svg"></a>
<img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-blue">
<a href="LICENSE"><img alt="Code: MIT" src="https://img.shields.io/badge/code-MIT-green"></a>
<a href="DATA_LICENSE.md"><img alt="Data: ODbL" src="https://img.shields.io/badge/data-ODbL-orange"></a>
</p>

Dữ liệu OSM gốc hiện Hoàng Sa và Trường Sa với tên tiếng Trung và ranh giới "Tam Sa". Ai tự host bản đồ cho người dùng Việt Nam cũng phải dò và sửa tay những chỗ này, rồi làm lại mỗi lần cập nhật.

Gói `osmvn` trong repo này làm việc đó tự động, theo lập trường chính thức của Việt Nam: Hoàng Sa và Trường Sa là của Việt Nam. Tên đảo lấy từ danh mục địa danh do Bộ Tài nguyên và Môi trường ban hành ([Thông tư 33/2024/TT-BTNMT](https://mae.gov.vn/van-ban-phap-luat-514.htm)).

Lib sửa thẳng file `.osm.pbf`, nên planetiler, tilemaker, osm2pgsql và các công cụ khác đọc PBF đều dùng được kết quả.

| Hoàng Sa | Trường Sa |
|---|---|
| ![Hoàng Sa: bản đồ OSM gốc sai, bản đã sửa đúng](docs/images/hoang-sa.png) | ![Trường Sa: bản đồ OSM gốc sai, bản đã sửa đúng](docs/images/truong-sa.png) |

<sub>Dữ liệu OSM ngày 21/12/2026. Khung đỏ ở trên là bản gốc, **sai**. Khung xanh ở dưới là bản đã sửa, **đúng**. © những người đóng góp OpenStreetMap, ODbL.</sub>

## Cài đặt

Cần Python 3.10 trở lên. Máy chủ cho riêng việc tải và sửa dữ liệu cả nước:

| | Tối thiểu | Đo được trên file 414 MB |
|---|---|---|
| CPU | 1 nhân | 1 nhân 2,3 GHz, khoảng 5 phút |
| RAM | 1 GB | Dùng khoảng 240 MB |
| Ổ đĩa trống | 2 GB | File gốc và file kết quả, mỗi file 414 MB |

Bước tạo tile và phục vụ bản đồ cần máy mạnh hơn, tuỳ công cụ bạn chọn. Xem thêm [yêu cầu chi tiết](docs/huong-dan.md#yêu-cầu-máy-chủ).

```bash
pip install git+https://github.com/linh-zcoder/vietnam-osm-toolkit
```

## Nguồn dữ liệu OSM

| Nguồn | Nội dung | Cập nhật |
|---|---|---|
| [Geofabrik Việt Nam](https://download.geofabrik.de/asia/vietnam.html) | File Việt Nam, khoảng 340 MB. `osmvn build` tải file này. Thiếu hình Hoàng Sa và phần lớn Trường Sa | Hằng ngày |
| [Planet OSM](https://planet.openstreetmap.org/) | File toàn cầu, khoảng 97 GB | Hằng tuần |
| [OSM trên AWS](https://registry.opendata.aws/osm/) | Bản sao chính thức của Planet OSM, không cần tài khoản | Hằng tuần |

Cách cắt vùng Việt Nam từ file toàn cầu có trong [hướng dẫn](docs/huong-dan.md#cắt-việt-nam-từ-file-toàn-cầu).

## Dùng nhanh

```bash
# Tải bản mới nhất từ Geofabrik rồi sửa
osmvn build -o vietnam.osm.pbf

# Hoặc sửa file có sẵn, ghi mọi thay đổi ra CSV
osmvn fix vietnam-latest.osm.pbf -o vietnam.osm.pbf --report thay-doi.csv

# Kiểm tra lại. Còn lỗi thì thoát mã 1
osmvn check vietnam.osm.pbf
```

Hoặc trong Python:

```python
import osmvn

report = osmvn.fix("vietnam-latest.osm.pbf", "vietnam.osm.pbf")
print(report.counts)
print(report.provinces_missing)   # [] khi đủ 34 tỉnh thành
```

## Lib sửa những gì

| Phần | Cách xử lý |
|---|---|
| **Đảo, đá, bãi** | Đổi về tên Việt Nam theo [bảng 197 thực thể](docs/danh-sach-dao.md), trong đó 183 thực thể theo danh mục nhà nước. Thực thể chưa có trong OSM thì thêm nhãn |
| **Tên Trung Quốc** | Bỏ chữ Hán, tên phiên âm (Yongxing, Sansha) và tên Việt dịch từ tên Trung Quốc (Tam Sa, Vĩnh Hưng) ở ngoài khơi |
| **Đường lưỡi bò** | Xoá đường, nhãn và relation mang tên này. File Geofabrik ngày 31/12/2026 có ba relation như vậy |
| **Ranh giới** | Xoá các đơn vị hành chính lập trái phép như "Tam Sa" và mọi vòng ranh giới trong hai quần đảo. Đường bờ biển được giữ |
| **Tên biển** | "South China Sea" thành "Biển Đông" |
| **Tỉnh thành** | Chuẩn hoá theo 34 đơn vị cấp tỉnh, gồm cả Đồng Nai, Quảng Ninh, Bắc Ninh lên thành phố năm 2026. Bỏ ranh giới tỉnh cũ còn sót |

Tên tiếng Trung trên đất liền, như chùa và hội quán ở Chợ Lớn, được giữ nguyên. Thêm `--zh all` nếu muốn dọn cả file.

Kết quả đo trên dữ liệu cả nước ngày 21/12/2026, cắt từ file toàn cầu (51 triệu node):

| | Trước | Sau |
|---|---:|---:|
| Đối tượng ngoài khơi còn chữ Hán | 713 | 0 |
| Nét ranh giới ngoài khơi | 89 | 0 |
| Tỉnh thành nhận diện được | 34/34 | 34/34 |

Thời gian chạy khoảng 4 đến 6 phút, chưa tính lúc tải.

## Giới hạn cần biết

- **Không thay cho thẩm định.** Lib giúp dữ liệu đúng hơn, nhưng bản đồ xuất bản vẫn phải theo quy định của pháp luật Việt Nam về đo đạc và bản đồ.
- **Tên ngoài danh mục.** 14 thực thể trong bảng, như Bãi Cỏ Mây và Bãi Tư Chính, không có trong hai mục Hoàng Sa và Trường Sa của danh mục. Tên của chúng lấy từ nguồn khác và được đánh dấu riêng.
- **Hình đảo trong file Geofabrik.** File này không có dữ liệu Hoàng Sa và thiếu phần lớn Trường Sa. `osmvn build` thêm nhãn cho mọi đảo còn thiếu, nhưng không có đường bờ, rạn san hô hay công trình trên đảo. Muốn đủ hình, hãy [cắt từ file toàn cầu](docs/huong-dan.md#cắt-việt-nam-từ-file-toàn-cầu).
- **Đường lưỡi bò.** Lib nhận diện theo tên. Đường không có tên và không thuộc relation có tên sẽ không bị phát hiện.
- **Ranh giới Đặc khu Trường Sa.** File đã sửa không còn ranh giới này. [Lý do](docs/quy-tac-du-lieu.md#vì-sao-bỏ-cả-vòng-ranh-giới-của-việt-nam).
- **Tên nước ngoài còn lại.** Vài bãi, đá không có trong bảng vẫn hiện tên theo OSM, ví dụ Brown Reef hay Kota Reef.
- **Lớp ngoài OSM.** Công cụ tạo tile có thể vẽ thêm dữ liệu Natural Earth ở zoom thấp, và lib không sửa được lớp đó. [Cách kiểm tra](docs/huong-dan.md#kiểm-tra-lớp-natural-earth).

## Tài liệu

- [Hướng dẫn sử dụng](docs/huong-dan.md): lệnh, tạo tile, cập nhật định kỳ, xử lý sự cố
- [Dựng bản đồ tự host](docs/tu-host.md): hiển thị, tìm kiếm và chỉ đường bằng service Rust, cài bằng một lệnh
- [Quy tắc dữ liệu](docs/quy-tac-du-lieu.md): lib quyết định sửa hay giữ như thế nào
- [Danh sách đảo, đá, bãi](docs/danh-sach-dao.md)
- [API Python](docs/api.md)
- [Đóng góp](CONTRIBUTING.md) · [Lịch sử thay đổi](CHANGELOG.md)

## Đóng góp

Phần cần giúp nhất là tên Việt có nguồn cho các bãi, đá chưa có trong bảng. Thấy tên sai hay còn thiếu, hãy [mở issue](https://github.com/linh-zcoder/vietnam-osm-toolkit/issues/new/choose) kèm nguồn.

## Giấy phép

Code theo giấy phép [MIT](LICENSE). Dữ liệu bản đồ theo [ODbL](DATA_LICENSE.md): bản đồ dùng file này phải ghi "© những người đóng góp OpenStreetMap".
