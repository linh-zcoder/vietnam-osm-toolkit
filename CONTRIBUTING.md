# Đóng góp cho osmvn

Cảm ơn bạn đã muốn giúp. Issue và pull request viết tiếng Việt hoặc tiếng Anh đều được.

Dự án thể hiện bản đồ theo lập trường chính thức của Việt Nam. Phạm vi này không thay đổi qua issue.

## Sửa hoặc bổ sung tên đảo

1. Sửa bảng trong `tools/build_data.py`. Mỗi dòng gồm: số thứ tự trong danh mục (hoặc `x`), tên Việt, tên quốc tế, phiên âm, chữ Hán, vĩ độ, kinh độ, loại, tên khác.
2. Chạy `python tools/build_data.py` để sinh lại dữ liệu và danh sách trong `docs/`.
3. Mở pull request **kèm nguồn**.

Thứ tự ưu tiên của nguồn: danh mục kèm [Thông tư 33/2024/TT-BTNMT](https://mae.gov.vn/van-ban-phap-luat-514.htm), văn bản và bản đồ khác của cơ quan nhà nước Việt Nam, sau đó là tài liệu học thuật, rồi đến Wikipedia và OSM.

Không sửa trực tiếp `places.json`, vì file này được sinh tự động.

## Sửa code

```bash
git clone https://github.com/linh-zcoder/vietnam-osm-toolkit && cd vietnam-osm-toolkit
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
```

- Mỗi lỗi được sửa cần một test dựng lại lỗi đó. Tốt nhất là dùng thẻ thật lấy từ OSM.
- Luật mới đặt ở `rules.py`, phần đọc ghi file ở `engine.py`.
- Chạy `fix` hai lần liên tiếp phải cho kết quả như nhau.
- Ghi thay đổi vào `CHANGELOG.md`.

## Sửa trên OSM hay sửa ở đây?

Lỗi thực tế như vị trí, hình dạng hay lỗi chính tả nên sửa thẳng trên OpenStreetMap để mọi người cùng hưởng. Còn cách thể hiện biển đảo theo quy định của Việt Nam thì sửa ở đây, vì OSM có quy ước vẽ riêng cho cả thế giới và thường hoàn tác những thay đổi kiểu này.

## Phát hành (dành cho người quản lý)

1. Đổi phiên bản trong `pyproject.toml` và `src/osmvn/__init__.py`, thêm mục cùng số phiên bản vào `CHANGELOG.md`.
2. Tạo tag `vX.Y.Z` rồi đẩy lên. Workflow `release.yml` tạo bản phát hành trên GitHub, lấy ghi chú từ `CHANGELOG.md`, rồi đăng lên PyPI.

Muốn đăng lên PyPI, cần khai báo [trusted publisher](https://pypi.org/manage/account/publishing/) một lần: project `osmvn`, owner `linh-zcoder`, repo `vietnam-osm-toolkit`, workflow `release.yml`, environment `pypi`. Chưa khai báo thì bản phát hành trên GitHub vẫn được tạo, chỉ bước PyPI báo lỗi. Khai báo xong thì chạy lại bước đó.
