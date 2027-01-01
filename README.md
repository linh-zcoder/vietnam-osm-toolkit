<h1 align="center">Vietnam OSM Toolkit</h1>

<p align="center">
Bản đồ OpenStreetMap Việt Nam để tự host, đúng biển đảo và đủ 34 tỉnh thành.<br>
<b>Tiếng Việt</b> · <a href="README.en.md">English</a>
</p>

<p align="center">
<a href="https://github.com/linh-zcoder/vietnam-osm-toolkit/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/linh-zcoder/vietnam-osm-toolkit/actions/workflows/ci.yml/badge.svg"></a>
<img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-blue">
<a href="LICENSE"><img alt="Code: MIT" src="https://img.shields.io/badge/code-MIT-green"></a>
<a href="DATA_LICENSE.md"><img alt="Data: ODbL" src="https://img.shields.io/badge/data-ODbL-orange"></a>
</p>

Dữ liệu OSM gốc hiện Hoàng Sa và Trường Sa với tên tiếng Trung và ranh giới "Tam Sa", còn có cả đường lưỡi bò. Ai tự host bản đồ cho người dùng Việt Nam cũng phải dò và sửa tay, rồi làm lại mỗi lần cập nhật.

`osmvn` làm việc đó tự động, theo lập trường chính thức của Việt Nam: Hoàng Sa và Trường Sa là của Việt Nam. Tên đảo theo danh mục địa danh nhà nước, kèm [Thông tư 33/2024/TT-BTNMT](https://mae.gov.vn/van-ban-phap-luat-514.htm).

| Hoàng Sa | Trường Sa |
|---|---|
| ![Hoàng Sa: bản đồ OSM gốc sai, bản đã sửa đúng](docs/images/hoang-sa.png) | ![Trường Sa: bản đồ OSM gốc sai, bản đã sửa đúng](docs/images/truong-sa.png) |

<sub>Khung đỏ ở trên là bản gốc, **sai**. Khung xanh ở dưới là bản đã sửa, **đúng**. Dữ liệu ngày 21/12/2026, cắt từ file OSM toàn cầu. © những người đóng góp OpenStreetMap, ODbL.</sub>

**Mục lục:** [Chọn cách dùng](#chọn-cách-dùng) · [Yêu cầu máy](#yêu-cầu-máy) · [Cài đặt](#cài-đặt) · [Sửa dữ liệu](#cách-1-chỉ-sửa-dữ-liệu) · [Dựng bản đồ](#cách-2-dựng-cả-bản-đồ) · [Lib sửa những gì](#lib-sửa-những-gì) · [Nguồn dữ liệu](#nguồn-dữ-liệu-osm) · [Giới hạn](#giới-hạn-cần-biết)

## Chọn cách dùng

| Bạn cần | Dùng | Nhận được |
|---|---|---|
| Dữ liệu đúng để đưa vào hệ thống bản đồ đang có | `osmvn build` hoặc `osmvn fix` | File `.osm.pbf` đã sửa, đọc được bằng planetiler, tilemaker, osm2pgsql và các công cụ khác |
| Một bản đồ chạy được ngay trên máy chủ của mình | `osmvn map up` | Trang bản đồ, tìm kiếm và chỉ đường, không cần API key |

## Yêu cầu máy

Mức dưới đây tính cho dữ liệu cả nước.

| | Chỉ sửa dữ liệu | Dựng cả bản đồ |
|---|---|---|
| Phần mềm | Python 3.10 trở lên | [Docker](https://docs.docker.com/get-docker/) có Docker Compose. Thêm Python 3.10 trở lên nếu dùng lệnh `osmvn` |
| CPU | 1 nhân | 2 nhân 64-bit, x86 hoặc ARM. Máy x86 cần có AVX2 |
| RAM | 1 GB | 4 GB để dựng, 1 GB để chạy |
| Ổ đĩa trống | 2 GB | 10 GB cho `osmvn map up`, 20 GB cho `docker build` |
| Thời gian, gồm cả tải | 5 đến 8 phút | Khoảng 12 phút với máy 4 nhân, 20 đến 30 phút với 2 nhân |

Máy chủ dưới 4 GB RAM vẫn chạy được bản đồ nếu [dựng ở máy khác rồi chép sang](docs/tu-host.md#dựng-ở-máy-khác-rồi-chép-sang). Số đo chi tiết: [sửa dữ liệu](docs/huong-dan.md#yêu-cầu-máy-chủ), [dựng bản đồ](docs/tu-host.md#yêu-cầu-máy).

## Cài đặt

Nên cài trong môi trường ảo, vì Ubuntu và Debian bản mới không cho `pip` cài thẳng vào hệ thống.

```bash
python3 -m venv osmvn-env
source osmvn-env/bin/activate      # Windows: osmvn-env\Scripts\activate
pip install osmvn
osmvn --version
```

Nếu Ubuntu báo thiếu `venv`, chạy `sudo apt install python3-venv` trước.

## Cách 1: chỉ sửa dữ liệu

```bash
# Tải bản mới nhất từ Geofabrik rồi sửa
osmvn build -o vietnam.osm.pbf

# Kiểm tra lại. In "Đạt" khi không còn lỗi, còn lỗi thì thoát mã 1, không đọc được file thì mã 2
osmvn check vietnam.osm.pbf
```

Để lưu kết quả cho CI, dùng [`osmvn check vietnam.osm.pbf --json > kiem-tra.json`](docs/huong-dan.md#osmvn-check-file).

Khi `build` xong, bạn sẽ thấy bảng tóm tắt như thế này. Số liệu lấy từ file Geofabrik ngày 31/12/2026:

```text
bo_don_vi_hanh_chinh: 4
bo_duong_luoi_bo: 3
bo_net_ranh_gioi: 17
bo_tinh_cu: 2
cat_don_vi_hanh_chinh: 17
sua_the: 76
them_nhan: 185
tỉnh thành: 34/34
-> vietnam.osm.pbf
```

Đã có sẵn file `.osm.pbf` thì dùng `fix`. File gốc không bị thay đổi.

```bash
osmvn fix vietnam-latest.osm.pbf -o vietnam-da-sua.osm.pbf --report thay-doi.csv
```

`thay-doi.csv` ghi từng thay đổi để bạn kiểm tra lại. [Cách đọc](docs/huong-dan.md#đọc-file-báo-cáo).

Dùng trong Python:

```python
import osmvn

report = osmvn.fix("vietnam-latest.osm.pbf", "vietnam-py.osm.pbf")
print(report.counts)
print(report.provinces_missing)   # [] khi đủ 34 tỉnh thành
```

Bước tiếp theo là [tạo tile từ file đã sửa](docs/huong-dan.md#tạo-tile-từ-file-đã-sửa).

## Cách 2: dựng cả bản đồ

| Cả nước, đủ Hoàng Sa và Trường Sa | Tìm kiếm và chỉ đường |
|---|---|
| ![Bản đồ Việt Nam với nhãn hai quần đảo](docs/images/ban-do-ca-nuoc.png) | ![Chỉ đường ở Thành phố Hồ Chí Minh](docs/images/chi-duong.png) |

```bash
osmvn map up                 # đủ bản đồ, tìm kiếm, chỉ đường
osmvn map up tiles search    # hoặc chỉ những service bạn cần
```

Lệnh này tải dữ liệu, sửa, dựng rồi chạy bằng Docker. Xong thì mở <http://localhost:8080>. Bị ngắt giữa chừng thì chạy lại lệnh cũ.

| Service | Việc | Công cụ |
|---|---|---|
| `tiles` | Tile, font và style | Martin |
| `search` | Tìm địa điểm, đổi toạ độ thành địa chỉ | Tachyon |
| `route` | Chỉ đường xe máy, ô tô, xe đạp, đi bộ | Valhalla |

```bash
osmvn map status    # xem service nào đang chạy
osmvn map update    # tải dữ liệu mới và dựng lại
osmvn map down      # dừng, giữ nguyên dữ liệu
```

Không muốn cài Python thì dùng Dockerfile, chỉ cần Docker:

```bash
docker build -t ban-do https://github.com/linh-zcoder/vietnam-osm-toolkit.git
docker run -d --name ban-do --restart unless-stopped -p 127.0.0.1:8080:8080 ban-do
```

Mặc định chỉ máy bạn mở được bản đồ. Cách đưa lên tên miền, gọi API từ ứng dụng và xử lý lỗi nằm trong [hướng dẫn dựng bản đồ](docs/tu-host.md).

## Lib sửa những gì

| Phần | Cách xử lý |
|---|---|
| **Đảo, đá, bãi** | Đổi về tên Việt Nam theo [bảng 197 thực thể](docs/danh-sach-dao.md), trong đó 183 thực thể theo danh mục nhà nước. Thực thể chưa có trong file thì thêm nhãn |
| **Tên Trung Quốc** | Ở ngoài khơi, bỏ chữ Hán, tên phiên âm (Yongxing, Sansha) và tên Việt dịch từ tên Trung Quốc (Tam Sa, Vĩnh Hưng) |
| **Đường lưỡi bò** | Xoá đường, nhãn và relation mang tên này |
| **Ranh giới** | Xoá các đơn vị hành chính lập trái phép như "Tam Sa" và mọi vòng ranh giới trong hai quần đảo. Đường bờ biển được giữ |
| **Tên biển** | "South China Sea" thành "Biển Đông" |
| **Tỉnh thành** | Chuẩn hoá theo 34 đơn vị cấp tỉnh, gồm cả Đồng Nai, Quảng Ninh, Bắc Ninh lên thành phố năm 2026. Bỏ ranh giới và nhãn tỉnh cũ còn sót |

Tên tiếng Trung trên đất liền, như chùa và hội quán ở Chợ Lớn, được giữ nguyên. Thêm `--zh all` nếu muốn dọn cả file.

Kết quả đo trên dữ liệu cả nước ngày 21/12/2026, cắt từ file toàn cầu:

| | Trước | Sau |
|---|---:|---:|
| Đối tượng ngoài khơi còn chữ Hán | 713 | 0 |
| Nét ranh giới ngoài khơi | 89 | 0 |
| Tỉnh thành nhận diện được | 34/34 | 34/34 |

Lý do đằng sau từng cách xử lý nằm trong [quy tắc dữ liệu](docs/quy-tac-du-lieu.md).

## Nguồn dữ liệu OSM

| Nguồn | Nội dung | Cập nhật |
|---|---|---|
| [Geofabrik Việt Nam](https://download.geofabrik.de/asia/vietnam.html) | File Việt Nam, khoảng 340 MB. `osmvn build` và `osmvn map up` tải file này | Hằng ngày |
| [Planet OSM](https://planet.openstreetmap.org/) | File toàn cầu, khoảng 97 GB | Hằng tuần |
| [OSM trên AWS](https://registry.opendata.aws/osm/) | Bản sao chính thức của Planet OSM, không cần tài khoản | Hằng tuần |

File Geofabrik **không có dữ liệu Hoàng Sa và thiếu phần lớn Trường Sa**. Lib thêm nhãn cho mọi đảo còn thiếu, nhưng không thêm được rạn san hô hay công trình trên đảo. Muốn đủ hình, hãy [cắt từ file toàn cầu](docs/huong-dan.md#cắt-việt-nam-từ-file-toàn-cầu).

## Giới hạn cần biết

- **Không thay cho thẩm định.** Lib giúp dữ liệu đúng hơn, nhưng bản đồ xuất bản vẫn phải theo quy định của pháp luật Việt Nam về đo đạc và bản đồ.
- **Tên ngoài danh mục.** 14 thực thể trong bảng, như Bãi Cỏ Mây và Bãi Tư Chính, không có trong hai mục Hoàng Sa và Trường Sa của danh mục. Tên của chúng lấy từ nguồn khác và được đánh dấu riêng.
- **Tên nước ngoài còn lại.** Vài bãi, đá không có trong bảng vẫn hiện tên theo OSM, ví dụ Brown Reef hay Kota Reef.
- **Đường lưỡi bò.** Lib nhận diện theo tên. Đường không có tên và không thuộc relation có tên sẽ không bị phát hiện.
- **Ranh giới Đặc khu Trường Sa.** File đã sửa không còn ranh giới này. [Lý do](docs/quy-tac-du-lieu.md#vì-sao-bỏ-cả-vòng-ranh-giới-của-việt-nam).
- **Lớp ngoài OSM.** Nếu bạn tự tạo tile, công cụ có thể vẽ thêm dữ liệu Natural Earth ở zoom thấp, và lib không sửa được lớp đó. [Cách kiểm tra](docs/huong-dan.md#kiểm-tra-lớp-natural-earth).
- **Bản đồ tự host.** Đã chạy trọn bộ trên Linux (x86-64, ARM64) và macOS chip Apple. Chưa thử trên Windows. [Các giới hạn khác](docs/tu-host.md#giới-hạn).

## Tài liệu

- [Hướng dẫn sử dụng](docs/huong-dan.md): mọi lệnh và tuỳ chọn, tạo tile, cập nhật định kỳ, xử lý sự cố
- [Dựng bản đồ tự host](docs/tu-host.md): cài đặt, gọi API, đưa lên máy chủ
- [Quy tắc dữ liệu](docs/quy-tac-du-lieu.md): lib quyết định sửa hay giữ như thế nào
- [Danh sách đảo, đá, bãi](docs/danh-sach-dao.md): tên, toạ độ, số thứ tự trong danh mục
- [API Python](docs/api.md)
- [Lịch sử thay đổi](CHANGELOG.md)

## Đóng góp

Thấy tên sai, thiếu đảo hay lệnh chạy lỗi, hãy [mở issue](https://github.com/linh-zcoder/vietnam-osm-toolkit/issues/new/choose). Sửa tên thì kèm nguồn. Muốn gửi code, đọc [hướng dẫn đóng góp](CONTRIBUTING.md) trước.

## Giấy phép

Code theo giấy phép [MIT](LICENSE). Dữ liệu bản đồ theo [ODbL](DATA_LICENSE.md): bản đồ dùng file này phải ghi "© những người đóng góp OpenStreetMap". Các service của `osmvn map` có [giấy phép riêng](docs/tu-host.md#giới-hạn), đều cho dùng tự do.
