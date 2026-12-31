# Quy tắc dữ liệu

Trang này giải thích lib quyết định sửa, xoá hay giữ một đối tượng như thế nào.

## Vùng xử lý

Có ba vùng trong [`zones.json`](../src/osmvn/data/zones.json):

| Vùng | Phạm vi | Mức xử lý |
|---|---|---|
| `hoang_sa` | Quần đảo Hoàng Sa | Đầy đủ |
| `truong_sa` | Quần đảo Trường Sa, và các bãi ngầm ở thềm lục địa phía nam | Đầy đủ |
| `bien_dong` | Phần còn lại ngoài khơi | Dọn tên Trung Quốc, bỏ ranh giới do Trung Quốc và Đài Loan vẽ, giữ ranh giới biển của các nước láng giềng |

Các bãi Tư Chính, Phúc Nguyên, Phúc Tần, Huyền Trân, Quế Đường và Vũng Mây nằm trên thềm lục địa phía nam của Việt Nam, **không thuộc quần đảo Trường Sa**. Lib chỉ xử lý chung một đa giác cho gọn. Trong dữ liệu, chúng có `"shelf": true` và nhãn không ghi thuộc Đặc khu Trường Sa.

Các đa giác này chỉ để chọn dữ liệu, **không phải đường biên giới hay ranh giới pháp lý**. Chúng tránh Palawan, Borneo, Hải Nam và các đảo ven bờ Việt Nam.

## Đặt tên

Theo thứ tự ưu tiên:

1. Khớp với bảng đảo bằng tên Việt, Anh, phiên âm hoặc chữ Hán, trong bán kính 40 km. Dùng tên trong bảng.
2. Đối tượng có tên gốc là tên Trung Quốc và không khớp bảng. Bỏ toàn bộ tên, kể cả `name:vi`, vì `name:vi` lúc này thường chỉ là bản dịch ("Trường học Vĩnh Hưng"). Đá và bãi được giữ `name:en` nếu đó là tên quốc tế.
3. Có `name:vi` và `name` chưa phải tiếng Việt. Dùng `name:vi`.
4. Còn lại giữ nguyên.

Hải đăng, chùa, trường học và công trình khác không bao giờ bị đổi thành tên đảo.

Cơ quan, đơn vị hành chính và công trình quân sự mang tên Trung Quốc bị bỏ cả thẻ phân loại, nên không còn hiện trên bản đồ. Đường sá và nhà cửa vẫn giữ hình, chỉ mất tên.

## Ranh giới

- Relation ranh giới nằm trọn trong hai quần đảo bị xoá.
- Relation lớn hơn, như Tỉnh Khánh Hòa, chỉ bị cắt phần nằm trong hai quần đảo.
- Way vừa là ranh giới vừa là bờ biển hay rạn san hô thì chỉ mất thẻ ranh giới.

### Vì sao bỏ cả vòng ranh giới của Việt Nam

Toàn bộ quần đảo Trường Sa là của Việt Nam, nhưng OSM chỉ vẽ ranh giới Việt Nam quanh một số đảo. Giữ lại các vòng thiếu này thì người xem sẽ hiểu sai rằng phần còn lại không thuộc Việt Nam. Vì vậy lib bỏ hết các vòng và thể hiện chủ quyền bằng nhãn "Quần đảo Trường Sa (Việt Nam)".

Hệ quả:

- File không còn ranh giới Đặc khu Trường Sa.
- Tra ngược toạ độ (reverse geocoding) ở ngoài đảo sẽ không ra tên nước hay tỉnh.
- Nhãn do lib thêm có `is_in` ghi rõ đặc khu, tỉnh và Việt Nam.

## Đường lưỡi bò

Nhận diện bằng tên: "nine-dash line", "đường lưỡi bò", "đường chín đoạn", "九段线" và các biến thể mười, mười một đoạn. Đường vẽ không có tên sẽ không bị phát hiện.

## Tỉnh thành

Áp dụng cho relation `admin_level=4`, theo [`provinces.json`](../src/osmvn/data/provinces.json):

- 34 đơn vị cấp tỉnh theo [Nghị quyết 202/2025/QH15](https://thuvienphapluat.vn/van-ban/Bo-may-hanh-chinh/Nghi-quyet-202-2025-QH15-660927.aspx).
- [Đồng Nai](https://baochinhphu.vn/quoc-hoi-thong-qua-nghi-quyet-thanh-lap-thanh-pho-dong-nai-truc-thuoc-trung-uong-hieu-luc-tu-30-4-2026-102260424101215806.htm) là thành phố từ 30/4/2026, [Quảng Ninh](https://luatvietnam.vn/tin-van-ban-moi/tu-hom-nay-viet-nam-co-8-thanh-pho-truc-thuoc-trung-uong-186-112026-article.html) từ 1/9/2026, [Bắc Ninh](https://www.vietnam.vn/tu-20-9-2026-bac-ninh-chinh-thuc-la-thanh-pho-truc-thuoc-trung-uong) từ 20/9/2026.
- Relation mang tên một trong 29 tỉnh đã sáp nhập bị xoá.
- Nhãn `place=state` mang tên tỉnh cũ, như "Kon Tum", bị bỏ. Thành phố, phường trùng tên với tỉnh cũ vẫn được giữ.

Lib sửa tên, không vẽ lại ranh giới tỉnh. Hình dạng tỉnh lấy nguyên từ OSM.

## Nhãn thêm vào

Thực thể trong bảng mà file chưa có sẽ được thêm một node với `source=osmvn`. Hai nhãn quần đảo là "Quần đảo Hoàng Sa (Việt Nam)" và "Quần đảo Trường Sa (Việt Nam)". Id của node mới nối tiếp id lớn nhất trong file.

## Nguồn tên và toạ độ

Nguồn chính là danh mục địa danh kèm [Thông tư 33/2024/TT-BTNMT](https://mae.gov.vn/van-ban-phap-luat-514.htm) ngày 15/12/2024 của Bộ Tài nguyên và Môi trường ([bản PDF](https://mae.gov.vn/noidung/Lists/VBQPPL/Attachments/514/1_DanhMuc_TT_DiaDanh_BanHanh.pdf)). Bảng có đủ 50 mục của Hoàng Sa và 133 mục của Trường Sa, giữ nguyên tên, toạ độ được chuyển từ VN-2000 sang WGS84. Khi tên quen dùng khác danh mục, lib theo danh mục và giữ tên cũ làm tên phụ để nhận dạng, ví dụ Đá Men Di thành Đá An Lão.

Danh mục không có tên quốc tế. Tên quốc tế, phiên âm và chữ Hán chỉ dùng để nhận dạng đối tượng trong OSM, được ghép theo toạ độ và các nguồn sau. Đây cũng là nguồn tên của 14 thực thể ngoài danh mục:

- [Bảng tên thực thể của Centre for International Law, NUS](https://cil.nus.edu.sg/wp-content/uploads/2017/08/Table-of-Shallow-Features-Names.pdf)
- Wikipedia: [Paracel Islands](https://en.wikipedia.org/wiki/Paracel_Islands), [Spratly Islands](https://en.wikipedia.org/wiki/Spratly_Islands)
- Thẻ `name:vi` trong OpenStreetMap
- Một phần do người biên soạn điền, chưa gắn nguồn

Phần ghép tên quốc tế có thể còn sai ở những đá, bãi nhỏ nằm sát nhau. Đề xuất sửa kèm nguồn luôn được hoan nghênh.
