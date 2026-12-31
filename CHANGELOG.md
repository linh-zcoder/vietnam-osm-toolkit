# Lịch sử thay đổi

Theo [Keep a Changelog](https://keepachangelog.com/) và [Semantic Versioning](https://semver.org/).

## [Chưa phát hành]

### Thêm mới

- Lệnh `osmvn map up`, `update`, `status`, `down` dựng bản đồ tự host bằng Martin, Tachyon và Valhalla, chạy sau một cổng, có chỉ đường xe máy. Ghi tên service sau `up` để chỉ chạy những cái cần. Xem [hướng dẫn](docs/tu-host.md).
- `Dockerfile` dựng cả bản đồ thành một image, chạy bằng một lệnh `docker run`.
- `osmvn map up` kiểm tra image, cổng và RAM trước khi dựng. Thiếu RAM hay ổ đĩa thì chỉ nhắc, không chặn.

### Thay đổi

- Lệnh tải tự thử lại và tải tiếp khi mất kết nối, kể cả file vùng biển 900 MB. Thiếu chứng chỉ SSL thì báo ngay cách sửa.
- Tiến trình hiện ngay khi ghi ra file, cron hay CI.
- Dựng được cả nước trên máy 2 nhân, 4 GB RAM.
- `build` và `fix` báo lỗi ngắn gọn thay cho traceback, và `build` dừng trước khi tải nếu file kết quả đã có.

## [0.1.0] - 2026-12-31

### Thêm mới

- Lệnh `build`, `fix`, `check` và API Python tương ứng.
- Bảng 197 thực thể ở Hoàng Sa, Trường Sa và thềm lục địa phía nam, trong đó 183 thực thể theo danh mục kèm Thông tư 33/2024/TT-BTNMT.
- Dọn tên Trung Quốc ngoài khơi, gồm chữ Hán, phiên âm và tên Việt dịch lại.
- Xoá đường lưỡi bò, đơn vị hành chính lập trái phép và vòng ranh giới trong hai quần đảo.
- Chuẩn hoá 34 tỉnh thành, gồm ba thành phố thành lập năm 2026.
- Báo cáo thay đổi dạng CSV.
