# API Python

## `osmvn.download(dst="vietnam-latest.osm.pbf", url=..., progress=None)`

Tải file và đối chiếu MD5 với `url + ".md5"`. Trả về đường dẫn. Bỏ qua việc tải nếu `dst` đã đúng bản mới nhất. `progress(đã_tải, tổng)` được gọi sau mỗi MB.

Mất kết nối thì tự thử lại và tải tiếp phần còn thiếu. Báo `OSError` khi thử nhiều lần vẫn hỏng, hoặc khi MD5 không khớp.

## `osmvn.fix(src, dst, *, zh="sea", add_labels=True, overwrite=False)`

Sửa `src`, ghi ra `dst`, trả về `Report`.

- `FileExistsError` khi `dst` đã có và `overwrite=False`
- `ValueError` khi `dst` trùng `src`, hoặc `zh` không phải `"sea"` hay `"all"`

## `osmvn.check(path)`

Trả về danh sách bộ ba `(loại, đối_tượng, chi_tiết)`. Danh sách rỗng nghĩa là đạt. Ý nghĩa từng loại nằm ở [hướng dẫn](huong-dan.md#đọc-file-báo-cáo).

## `osmvn.Report`

| Thuộc tính | Kiểu | Nội dung |
|---|---|---|
| `counts` | `Counter` | Số thay đổi theo loại |
| `changes` | `list` | Từng thay đổi `(loại, đối_tượng, chi_tiết)` |
| `provinces_found` | `list[str]` | Tỉnh thành nhận diện được |
| `provinces_missing` | `list[str]` | Tỉnh thành còn thiếu |

## `osmvn.Places` và `osmvn.Provinces`

Dùng riêng bảng tên mà không cần file PBF:

```python
from osmvn import Places, Provinces

Places().match({"name": "Woody Island"})["vi"]                  # 'Đảo Phú Lâm'
Provinces().classify({"name": "Tỉnh Bình Dương"})[0]["name"]    # 'Hồ Chí Minh'
```

Thực thể có trong danh mục nhà nước mang khoá `tt33` là số thứ tự trong Thông tư 33/2024/TT-BTNMT, ví dụ `"B31"`.

`match(tags, zone=None, lon=None, lat=None, max_km=40)` trả về thực thể hoặc `None`. Nên truyền toạ độ, vì có những tên trùng nhau giữa hai quần đảo, ví dụ "Đá Bắc".

`classify(tags)` trả về `(tỉnh_hiện_tại, "current" | "old")`, hoặc `(None, None)`.

## `osmvn.Rules`

Bộ luật sửa thẻ, dùng được với dữ liệu không phải PBF như GeoJSON hay bảng PostGIS:

```python
from osmvn import Rules

Rules().fix_zone_tags({"place": "island", "name": "永兴岛"}, "hoang_sa", 112.33, 16.83)
# {'place': 'island', 'name': 'Đảo Phú Lâm', 'name:vi': 'Đảo Phú Lâm', 'name:en': 'Woody Island'}
```

Trước bản 1.0, `Rules` có thể thay đổi giữa các bản phụ.
