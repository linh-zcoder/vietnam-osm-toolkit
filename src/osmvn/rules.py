"""Luật sửa thẻ (tag). Không phụ thuộc osmium để dễ kiểm thử và dùng lại."""
from __future__ import annotations

import json
import math
import re
from importlib import resources

from .text import has_han, is_vietnamese, is_zh_key, norm

NAME_KEY = re.compile(r"^(?:(?:alt|old|official|int|short|loc|nat|reg|sorting|local|full)_)?name(?:[:_].+)?$|^(?:seamark|addr|is_in|operator|brand|ref|description|note|inscription)(?:[:_].+)?$")
NINE_DASH = re.compile(
    r"\b(?:nine|ten|eleven|9|10|11)[ -]dash(?:ed)?\b|\bu shaped line\b|duong luoi bo|duong chin doan|九段[线線]|十段[线線]|十一段[线線]|[断斷][续續][线線]|南海[诸諸][岛島]?[归歸][属屬]")
COUNTRY_KEYS = re.compile(r"^(?:addr:(?:country|state|province|city|district|county|postcode|subdistrict)|is_in(?::.+)?|country(?:_code.*)?|ISO3166.*|flag(?::.+)?|postal_code|ref:CN.*|gb_code|china_class)$")
CONTROL_KEYS = ("claimed_by", "disputed_by", "controlled_by", "recognized_by", "recognised_by", "administered_by")
BOUNDARY_KEYS = re.compile(r"^(?:boundary(?:[:_].+)?|admin_level(?::.+)?|border_(?:type|status)|maritime|disputed(?::.+)?|dispute|claimed_by|disputed_by|controlled_by|recogni[sz]ed_by|administered_by|left:.+|right:.+|ISO3166.*)$")
CLAIM_BOUNDARIES = {"administrative", "disputed", "claim", "maritime", "political", "territorial", "baseline"}
SETTLEMENTS = {"city", "town", "village", "hamlet", "municipality", "county", "district", "province", "state", "region", "country", "suburb", "quarter", "neighbourhood", "borough", "locality"}
GOV_AMENITIES = {"townhall", "police", "courthouse", "post_office", "public_building", "prison"}
GEO_KEYS = ("place", "natural", "seamark:type", "geological", "reef")
# Từ gốc (đã norm) chỉ xuất hiện trong tên hành chính/địa danh do Trung Quốc đặt ở khu vực này.
# Tên Hán Việt dịch từ địa danh Trung Quốc: Tam Sa, Tây Sa, Nam Sa, Trung Sa, Vĩnh Hưng...
CN_VI = re.compile(r"\b(?:tam sa|tay sa|nam sa|trung sa|vinh hung|quan dao vinh lac)\b")
CN_WORDS = ("sansha", "xisha", "nansha", "zhongsha", "nanhai", "xuande", "yongle", "qilianyu", "hainan", "qundao", "shazhou", "ansha", "qunjiao")


def load(name):
    return json.loads(resources.files("osmvn").joinpath("data", name).read_text(encoding="utf-8"))


ZONES = {k: v for k, v in load("zones.json").items() if not k.startswith("_")}


def in_polygon(lon, lat, ring):
    inside = False
    x2, y2 = ring[-1]
    for x1, y1 in ring:
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            inside = not inside
        x2, y2 = x1, y1
    return inside


_BOX = {k: (min(p[0] for p in r), min(p[1] for p in r), max(p[0] for p in r), max(p[1] for p in r)) for k, r in ZONES.items()}


def zone_of(lon, lat):
    """'hoang_sa' | 'truong_sa' | 'bien_dong' (ngoài khơi, ngoài hai quần đảo) | None"""
    if lon < 109.2:  # toàn bộ đất liền trừ một dải ven biển: thoát nhanh
        return None
    for z in ("hoang_sa", "truong_sa", "bien_dong"):
        b = _BOX[z]
        if b[0] <= lon <= b[2] and b[1] <= lat <= b[3] and in_polygon(lon, lat, ZONES[z]):
            return z
    return None


def km(lon1, lat1, lon2, lat2):
    x = (lon2 - lon1) * math.cos(math.radians((lat1 + lat2) / 2))
    return 111.2 * math.hypot(x, lat2 - lat1)


class Places:
    """Tra tên chuẩn của đảo, đá, bãi và vùng biển."""

    def __init__(self, data=None):
        data = data or load("places.json")
        self.features, self.seas = data["features"], data["seas"]
        self._by_name, self._sea = {}, {}
        cn = set(CN_WORDS)
        for table, items in ((self._by_name, self.features), (self._sea, self.seas)):
            for f in items:
                for n in [f["vi"], f["en"], *f["pinyin"], *f["han"], *f["aliases"]]:
                    if n:
                        table.setdefault(norm(n), []).append(f)
                # 'Sơn Ca', 'Tốc Tan': tên bỏ chữ Đảo/Đá/Bãi, trừ tên quá chung như 'Bắc', 'Lớn'
                short = norm(f["vi"]).split(" ", 1)[-1]
                if items is self.features and " " in short:
                    table.setdefault(short, []).append(f)
                if items is self.features:
                    for p in map(norm, f["pinyin"]):
                        cn.update((p, p.replace(" ", ""), p.split()[0]))
        # Tên đủ dài mới tìm theo cụm từ, để 'Dong Jiao' không bắt nhầm tên khác.
        self._cn = re.compile(r"\b(?:" + "|".join(sorted((re.escape(c) for c in cn if len(c) >= 5 and c != "zhong"), key=len, reverse=True)) + r")\b")

    def chinese_given(self, value):
        """Tên Latinh nhưng phiên âm từ tên Trung Quốc đặt (Yongxing Dao, Sansha...)."""
        n = norm(value)
        return bool(self._cn.search(n) or CN_VI.search(n))

    @staticmethod
    def _names(tags):
        for k, v in tags.items():
            if NAME_KEY.match(k) and "name" in k:
                for part in v.split(";"):
                    yield norm(part)
                    # 'Đảo Phú Lâm (Woody Island)' / 'Woody Island / 永兴岛'
                    for sub in re.split(r"[()/|—–]", part):
                        yield norm(sub)

    def match(self, tags, zone=None, lon=None, lat=None, max_km=40):
        best = None
        for n in self._names(tags):
            for f in self._by_name.get(n, ()):
                if "label" in f or zone and f["zone"] != zone:
                    continue
                limit = 400 if f["place"] == "archipelago" else max_km
                d = 0 if lon is None else km(lon, lat, f["lon"], f["lat"])
                if d <= limit and (best is None or d < best[0]):
                    best = (d, f)
        return best and best[1]

    def match_sea(self, tags):
        if not (tags.get("place") in ("sea", "ocean") or tags.get("natural") in ("bay", "water", "strait", "sea")
                or tags.get("type") == "collection"):
            return None
        for n in self._names(tags):
            if n in self._sea:
                return self._sea[n][0]
        return None


class Provinces:
    def __init__(self, data=None):
        self.items = (data or load("provinces.json"))["provinces"]
        self.current = {self.key(p["name"]): p for p in self.items}
        self.old = {self.key(o): p for p in self.items for o in p["merged"]}

    @staticmethod
    def key(name):
        n = norm(name)
        n = re.sub(r"^(?:tinh|thanh pho|tp|thu do|co do)\s+", "", n)
        n = re.sub(r"\s+(?:province|city|municipality)$", "", n)
        n = {"ho chi minh": "ho chi minh", "sai gon": "ho chi minh", "thua thien hue": "hue"}.get(n, n)
        return n.replace(" ", "")

    def classify(self, tags):
        """(tỉnh, 'current'|'old') hoặc (None, None)."""
        for k in ("name:vi", "name", "name:en"):
            if k in tags:
                n = self.key(tags[k])
                if n in self.current:
                    return self.current[n], "current"
                if n in self.old:
                    return self.old[n], "old"
        return None, None

    @staticmethod
    def full_name(p):
        return f"{p['type']} {p['name']}"


class Rules:
    AREA_BOUNDARIES = {"historic", "region", "military_district", "religious", "land_area"}

    def __init__(self, zh="sea"):
        if zh not in ("sea", "all"):
            raise ValueError("zh phải là 'sea' hoặc 'all'")
        self.zh = zh
        self.places = Places()
        self.provinces = Provinces()

    # ---- nhận dạng -------------------------------------------------------
    def is_nine_dash(self, tags):
        return any(NINE_DASH.search(norm(v)) or NINE_DASH.search(v.lower())
                   for k, v in tags.items() if "name" in k or k == "wikipedia")

    def is_vietnamese_admin(self, tags):
        name = tags.get("name", "")
        if not name or has_han(name) or "claimed_by" in tags and tags["claimed_by"].upper() != "VN":
            return False
        if self.places.chinese_given(name):
            return False
        n = norm(name)
        return (n in ("viet nam", "vietnam") or self.provinces.classify({"name": name})[1] == "current"
                or bool(re.search(r"\b(?:hoang sa|truong sa|song tu tay|sinh ton)\b", n)))

    @staticmethod
    def is_place(tags):
        """Chính đảo/đá/bãi, không phải hải đăng hay công trình trên đó."""
        return (any(k in tags for k in GEO_KEYS) and tags.get("place") not in SETTLEMENTS - {"locality"}  # đá, bãi hay bị gắn locality
                and not any(k in tags for k in ("man_made", "building", "amenity", "tourism", "historic"))
                and not tags.get("seamark:type", "").startswith(("light", "beacon", "buoy", "landmark", "wreck", "harbour")))

    @staticmethod
    def is_physical(tags):
        """Đảo, đá, bãi thật (không phải đơn vị hành chính)."""
        return "natural" in tags or "place" in tags and tags["place"] not in SETTLEMENTS

    def archipelago(self, tags):
        """Đối tượng đại diện cho cả quần đảo Hoàng Sa / Trường Sa."""
        if "boundary" in tags:
            return None
        for f in self.places.features:
            if "label" in f and tags.get("wikidata") == f["wikidata"]:
                return f
        if tags.get("place") == "archipelago":
            return next((f for n in self.places._names(tags) for f in self.places._by_name.get(n, ()) if "label" in f), None)
        return None

    def is_claim_boundary(self, tags):
        return tags.get("boundary") in CLAIM_BOUNDARIES or any(k in tags for k in CONTROL_KEYS)

    # ---- sửa thẻ ---------------------------------------------------------
    def strip_boundary(self, tags):
        out = {k: v for k, v in tags.items() if not BOUNDARY_KEYS.match(k)}
        # chỉ còn siêu dữ liệu thì coi như không còn gì để vẽ
        if not any(k in out for k in ("natural", "place", "highway", "building", "landuse", "waterway", "man_made", "leisure", "aeroway", "barrier")):
            return {}
        return out

    def fix_sea_name(self, tags):
        f = self.places.match_sea(tags)
        if not f:
            return tags
        out = {k: v for k, v in tags.items() if not is_zh_key(k) and not (NAME_KEY.match(k) and has_han(v))}
        out.update({"name": f["vi"], "name:vi": f["vi"], "name:en": f["en"]})
        for k in ("int_name", "alt_name", "alt_name:en", "official_name", "official_name:en"):
            out.pop(k, None)
        return out

    def clean_vietnamese_boundary(self, tags):
        """Ranh giới thuộc Việt Nam: giữ nét, bỏ thẻ tranh chấp và tên tiếng Trung."""
        out = {k: v for k, v in tags.items()
               if k not in CONTROL_KEYS and not is_zh_key(k) and not k.startswith(("disputed", "dispute", "note"))}
        if out.get("boundary") in ("disputed", "claim"):
            out["boundary"] = "administrative"
        return out

    def fix_zone_tags(self, tags, zone, lon=None, lat=None, keep_boundary=False):
        """Sửa thẻ của một đối tượng ngoài khơi (Hoàng Sa, Trường Sa, Biển Đông)."""
        sea = self.fix_sea_name(tags)
        if sea is not tags:
            return sea
        names = [v for k, v in tags.items() if NAME_KEY.match(k) and "name" in k and not is_zh_key(k)]
        foreign = has_han(tags.get("name", "")) or any(self.places.chinese_given(v) for v in names)
        if tags.get("place") in SETTLEMENTS and re.search(r"^(?:kalayaan|pag ?asa)\b", norm(tags.get("name", ""))):
            foreign = True
        geo = self.is_place(tags)
        place = self.places.match(tags, zone, lon, lat) if geo and zone != "bien_dong" else None
        group = self.archipelago(tags)
        place = group or place

        out = {}
        for k, v in tags.items():
            if is_zh_key(k) or has_han(v) or COUNTRY_KEYS.match(k) and not (v == "VN" or "Việt Nam" in v or v == "Vietnam"):
                continue
            if not keep_boundary and BOUNDARY_KEYS.match(k):
                continue
            if k.split(":")[0] in ("note", "description"):
                continue
            if NAME_KEY.match(k) or k == "wikipedia":
                parts = [p for p in v.split(";") if not self.places.chinese_given(p)]
                if not parts:
                    continue
                v = ";".join(parts)
            out[k] = v

        if foreign and not place:
            # Tên Việt/Anh ở đây chỉ là bản dịch của tên Trung Quốc ("Trường học Vĩnh Hưng"), nên bỏ hết.
            # Riêng đá, bãi thì giữ tên quốc tế ("Cornwallis Reef").
            for k in [k for k in out if "name" in k and NAME_KEY.match(k)]:
                if not ("natural" in tags and k == "name:en"):
                    del out[k]
            if tags.get("place") in SETTLEMENTS or tags.get("amenity") in GOV_AMENITIES or any(
                    k in tags for k in ("office", "government", "military")) or tags.get("landuse") == "military":
                for k in ("place", "office", "government", "military", "amenity", "capital", "population", "operator", "website"):
                    out.pop(k, None)
                if out.get("landuse") == "military":
                    del out["landuse"]
        if place:
            out["name"] = place.get("label", place["vi"])
            out["name:vi"] = place["vi"]
            if place["en"]:
                out["name:en"] = place["en"]
            out.pop("int_name", None)
            if group and "type" in out:
                out.pop("place", None)  # nhãn quần đảo do node riêng đảm nhận, tránh hiện hai lần
        elif "name:vi" in out and not is_vietnamese(out.get("name", "")):
            out["name"] = out["name:vi"]
        return out

    def fix_global(self, tags):
        """Áp cho mọi đối tượng ngoài hai quần đảo."""
        out = self.fix_sea_name(tags)
        if self.archipelago(tags):  # relation quần đảo có thể lấn ra ngoài đa giác xử lý
            return self.fix_zone_tags(tags, None)
        if self.zh == "all" and any(is_zh_key(k) or (NAME_KEY.match(k) and has_han(v)) for k, v in out.items()):
            fixed = {}
            for k, v in out.items():
                if is_zh_key(k):
                    continue
                if NAME_KEY.match(k) and has_han(v):
                    # 'Chùa Bà Thiên Hậu 天后廟' -> giữ phần tiếng Việt
                    v = " ".join(re.sub(r"[()（）\[\]]\s*[()（）\[\]]", "", "".join(c for c in v if not has_han(c))).split()).strip(" -–/;,·")
                    if not re.search(r"\w", v):
                        continue
                fixed[k] = v
            if "name" not in fixed and "name:vi" in fixed:
                fixed["name"] = fixed["name:vi"]
            out = fixed
        return out

    def is_old_province_label(self, tags):
        """Nhãn cấp tỉnh (place=state) của tỉnh đã sáp nhập, hoặc của huyện bị gắn nhầm cấp."""
        return tags.get("place") in ("state", "province") and "name" in tags and (
            self.provinces.classify(tags)[1] == "old" or norm(tags["name"]).startswith("huyen "))

    def fix_province(self, tags):
        """(thẻ mới, trạng thái) cho relation admin_level=4."""
        p, state = self.provinces.classify(tags)
        if state != "current":
            return tags, state
        out = dict(tags)
        full = self.provinces.full_name(p)
        out["name"] = out["name:vi"] = full
        if p["type"] == "Thành phố":
            for k in ("name:en", "official_name", "official_name:vi"):
                if k in out:
                    out[k] = re.sub(r"\bProvince\b", "City", re.sub(r"^Tỉnh\b", "Thành phố", out[k]))
        return out, state
