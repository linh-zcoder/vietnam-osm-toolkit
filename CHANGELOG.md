# Lịch sử thay đổi

Theo [Keep a Changelog](https://keepachangelog.com/) và [Semantic Versioning](https://semver.org/).

## [Chưa phát hành]

### Sửa lỗi

- `fix` và `build` không còn ghi đè file có sẵn mang tên `part-<tên file đầu ra>`, kể cả khi đó là file đầu vào.
- Chặn `--report` trùng với file đầu vào, đầu ra hoặc bản gốc lưu bằng `--cache` trước khi tải và sửa dữ liệu.
- `check` báo `ten_tinh_sai` khi tên trên ranh giới cấp tỉnh chưa khớp với kết quả của `fix`.
- Tính cả node không có thẻ khi cấp ID cho địa điểm tìm kiếm. Lần dựng đầu tiên sau khi nâng cấp sẽ tạo lại chỉ mục tìm kiếm cũ.

## [1.0.0] - 2026-12-31

Bản phát hành đầu tiên.

### Sửa dữ liệu

- Lệnh `build`, `fix`, `check` và API Python tương ứng. Lệnh tải tự thử lại và tải tiếp khi mất kết nối.
- Bảng 197 thực thể ở Hoàng Sa, Trường Sa và thềm lục địa phía nam, trong đó 183 thực thể theo danh mục kèm Thông tư 33/2024/TT-BTNMT.
- Dọn tên Trung Quốc ngoài khơi, gồm chữ Hán, phiên âm và tên Việt dịch lại.
- Xoá đường lưỡi bò, đơn vị hành chính lập trái phép và vòng ranh giới trong hai quần đảo.
- Chuẩn hoá 34 tỉnh thành, gồm ba thành phố thành lập năm 2026.
- Báo cáo thay đổi dạng CSV.

### Dựng bản đồ tự host

- Lệnh `osmvn map up`, `update`, `status`, `down` dựng bản đồ có tìm kiếm và chỉ đường, dùng Martin, Tachyon và Valhalla. Chỉ đường có xe máy và lời dẫn tiếng Việt. Xem [hướng dẫn](docs/tu-host.md).
- Ghi tên service sau `up` để chỉ chạy những cái cần, ví dụ `osmvn map up tiles search`.
- `Dockerfile` dựng cả bản đồ thành một image, người dùng chỉ cần Docker.
- Dựng được cả nước trên máy 2 nhân, 4 GB RAM. `up` kiểm tra image, cổng và RAM trước khi dựng. Thiếu RAM hay ổ đĩa thì chỉ nhắc, không chặn.
