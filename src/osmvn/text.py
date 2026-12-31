"""Chuẩn hoá và nhận dạng tên."""
import re
import unicodedata

HAN = re.compile(r"[\u2e80-\u2fdf\u3005\u3007\u3100-\u312f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0003ffff]")
# name:zh, name:zh-Hant, alt_name:zh, name:zh_pinyin, name:nan-POJ, name:yue...
ZH_KEY = re.compile(r"^(?:.*:)?(?:zh|nan|yue|hak|wuu|cdo|gan|hsn|lzh|cmn|mnp|cjy)(?:[-_:].*)?$", re.I)


def has_han(value):
    return bool(HAN.search(value))


def is_zh_key(key):
    return bool(ZH_KEY.match(key))


def norm(value):
    """'Đảo Phú-Lâm' -> 'dao phu lam'. Chữ Hán được giữ nguyên."""
    value = value.replace("Đ", "D").replace("đ", "d").replace("’", "").replace("'", "")
    value = unicodedata.normalize("NFD", value.lower())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.sub(r"[\W_]+", " ", value).split())


def is_vietnamese(value):
    """Có chữ cái chỉ tiếng Việt mới dùng (đ, ơ, ư, dấu hỏi, dấu nặng...)."""
    return bool(re.search(r"[đơưăạảẠ-ỹĐƠƯĂ]", unicodedata.normalize("NFC", value)))
