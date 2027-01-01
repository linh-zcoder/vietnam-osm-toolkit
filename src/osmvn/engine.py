"""Đọc file OSM hai lượt: lượt một lập danh sách việc cần sửa, lượt hai ghi file mới."""
from __future__ import annotations

import os
import re
import tempfile
from collections import Counter
from dataclasses import dataclass, field

import osmium

from .rules import Rules, has_han, zone_of

# Đơn vị hành chính Trung Quốc lập ra cho Biển Đông: xoá cả khi còn phần nằm ngoài vùng xử lý
CN_UNITS = re.compile("三沙|西沙|中沙")


def _sea_claim(tags):
    """Đơn vị hoặc ranh giới Trung Quốc vẽ ra ở Biển Đông, nhận theo thẻ nên không cần biết toạ độ."""
    if "boundary" not in tags:
        return False
    # 4603: mã đơn vị "Tam Sa". Cần mã vì Quảng Châu cũng có một quận tên 南沙
    if CN_UNITS.search(tags.get("name", "")) or tags.get("division_code", "").startswith("4603"):
        return True
    return tags["boundary"] in ("disputed", "claim") and {"VN", "CN"} <= set(re.split(r"[;, ]+", tags.get("claimed_by", "")))


ID_GAP = 1  # id node thêm mới = id lớn nhất trong file + 1...; giữ id nhỏ để không phình cache của planetiler/tilemaker


def _is_province(tags):
    return tags.get("boundary") == "administrative" and tags.get("admin_level") == "4"


@dataclass
class Report:
    counts: Counter = field(default_factory=Counter)
    changes: list = field(default_factory=list)
    provinces_found: list = field(default_factory=list)
    provinces_missing: list = field(default_factory=list)

    def add(self, kind, obj="", detail=""):
        self.counts[kind] += 1
        self.changes.append((kind, obj, detail))


class _Scan(osmium.SimpleHandler):
    def __init__(self, rules):
        super().__init__()
        self.rules = rules
        self.max_node = 0
        self.nodes = {}      # id node trong vùng -> zone
        self.ways = {}       # id way -> (zone, nằm trọn trong vùng?, (lon, lat))
        self.boundary_ways = {}  # way ranh giới chạm vùng -> tags
        self.rels = {}       # id -> (tags, members)
        self.locs = {}

    def node(self, n):
        self.max_node = max(self.max_node, n.id)
        loc = n.location
        if not loc.valid() or loc.lon < 109.2:
            return
        z = zone_of(loc.lon, loc.lat)
        if z:
            self.nodes[n.id] = z
            self.locs[n.id] = (loc.lon, loc.lat)

    def way(self, w):
        refs = [r.ref for r in w.nodes]
        hit = [r for r in refs if r in self.nodes]
        if not hit:
            return
        lon = sum(self.locs[r][0] for r in hit) / len(hit)
        lat = sum(self.locs[r][1] for r in hit) / len(hit)
        self.ways[w.id] = (self.nodes[hit[0]], len(hit) == len(refs), (lon, lat))
        tags = dict(w.tags)
        if self.rules.is_claim_boundary(tags):
            self.boundary_ways[w.id] = tags

    def relation(self, r):
        members = [(m.type, m.ref, m.role) for m in r.members]
        tags = dict(r.tags)
        if tags.get("type") in ("boundary", "multipolygon", "collection", "site", "cluster", "group") or any(
                k in tags for k in ("boundary", "place", "natural")) or any(
                (t == "w" and ref in self.ways) or (t == "n" and ref in self.nodes) for t, ref, _ in members) or \
                self.rules.is_nine_dash(tags) or _sea_claim(tags):  # kể cả khi thành phần nằm ngoài vùng, hoặc ngoài file
            self.rels[r.id] = (tags, members)


class Plan:
    def __init__(self, scan, rules, report):
        self.scan, self.rules, self.report = scan, rules, report
        self.drop_ways, self.drop_rels = set(), set()
        self.strip_ways, self.vn_ways = set(), set()
        self.rel_members = {}
        self.rel_zone = {}
        self._build()

    def _build(self):
        s, rules, rep = self.scan, self.rules, self.report
        way_rels = {}
        for rid, (tags, members) in s.rels.items():
            for t, ref, _ in members:
                if t == "w":
                    way_rels.setdefault(ref, set()).add(rid)

        dash = {rid for rid, (tags, _) in s.rels.items() if rules.is_nine_dash(tags)}
        for rid, (tags, members) in s.rels.items():
            geo = [(t, r) for t, r, _ in members if t in "nw"]
            inside = [(t, r) for t, r in geo if (t == "w" and r in s.ways) or (t == "n" and r in s.nodes)]
            whole = inside and len(inside) == len(geo)
            if whole or inside and (rules.is_physical(tags) and len(inside) * 2 > len(geo)
                                    or "boundary" not in tags and has_han(tags.get("name", ""))):
                t, r = inside[0]
                self.rel_zone[rid] = s.ways[r][0] if t == "w" else s.nodes[r], self._centre(inside)
            if rid in dash:
                self.drop_rels.add(rid)
                rep.add("bo_duong_luoi_bo", f"r{rid}", tags.get("name", ""))
                # chỉ xoá way không dùng chung với relation nào khác ngoài các đường lưỡi bò
                self.drop_ways.update(r for t, r in geo if t == "w" and way_rels[r] <= dash)
                continue
            if _sea_claim(tags) and not rules.is_physical(tags):
                self.drop_rels.add(rid)
                rep.add("bo_don_vi_hanh_chinh", f"r{rid}", tags.get("name", ""))
                continue
            if not inside or rules.is_physical(tags) or not (
                    rules.is_claim_boundary(tags) or tags.get("boundary") in rules.AREA_BOUNDARIES):
                continue
            # Trong hai quần đảo bỏ mọi vòng ranh giới, kể cả của Việt Nam: OSM chỉ khoanh
            # lẻ tẻ vài đảo, để lại thì bản đồ hoá ra chia cắt quần đảo.
            inside = [(t, r) for t, r in inside if (s.ways[r][0] if t == "w" else s.nodes[r]) != "bien_dong"] \
                if rules.is_vietnamese_admin(tags) or not self._foreign_here(tags, inside, strict=True) else inside
            if not inside:
                continue
            whole = len(inside) == len(geo)
            if whole or CN_UNITS.search(tags.get("name", "")):
                self.drop_rels.add(rid)
                rep.add("bo_don_vi_hanh_chinh", f"r{rid}", tags.get("name", ""))
            else:
                cut = set(inside)
                self.rel_members[rid] = [m for m in members if (m[0], m[1]) not in cut]
                rep.add("cat_don_vi_hanh_chinh", f"r{rid}", f"{tags.get('name', '')}: bỏ {len(cut)} thành phần")

        for rid, (tags, _) in s.rels.items():
            if _is_province(tags) and rid not in self.drop_rels:
                p, state = rules.provinces.classify(tags)
                if state == "old":
                    self.drop_rels.add(rid)
                    rep.add("bo_tinh_cu", f"r{rid}", f"{tags.get('name', '')} -> {p['name']}")
                elif state == "current":
                    rep.provinces_found.append(p["name"])
        rep.provinces_found = sorted(set(rep.provinces_found))
        rep.provinces_missing = [p["name"] for p in rules.provinces.items if p["name"] not in rep.provinces_found]

        for wid, tags in s.boundary_ways.items():
            at_sea = s.ways[wid][0] == "bien_dong"
            if at_sea and any(rules.is_vietnamese_admin(s.rels[r][0]) for r in way_rels.get(wid, ())):
                self.vn_ways.add(wid)
                continue
            if at_sea and not any(
                    self._foreign_here(s.rels[r][0], [("w", wid)], strict=True) for r in way_rels.get(wid, ())) \
                    and not self._foreign_here(tags, [("w", wid)], strict=True):
                continue
            if rules.strip_boundary(tags):
                self.strip_ways.add(wid)
            else:
                self.drop_ways.add(wid)
            rep.add("bo_net_ranh_gioi", f"w{wid}", tags.get("name", ""))

    def _foreign_here(self, tags, inside, strict=False):
        """Ngoài hai quần đảo chỉ bỏ ranh giới của Trung Quốc/Đài Loan, để yên vùng biển của nước khác."""
        s = self.scan
        if not strict and any((s.ways[r][0] if t == "w" else s.nodes[r]) != "bien_dong" for t, r in inside):
            return True
        claim = " ".join(tags.get(k, "") for k in ("claimed_by", "controlled_by", "country", "ISO3166-1"))
        return (has_han(tags.get("name", "")) or self.rules.places.chinese_given(tags.get("name", ""))
                or "CN" in claim or "TW" in claim)

    def _centre(self, items):
        s = self.scan
        pts = [s.ways[r][2] if t == "w" else s.locs[r] for t, r in items]
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _label_nodes(rules, present, first_id):
    """Nhãn cho các thực thể chưa có trong dữ liệu gốc."""
    where = {"hoang_sa": "Đặc khu Hoàng Sa, Thành phố Đà Nẵng, Việt Nam",
             "truong_sa": "Đặc khu Trường Sa, Tỉnh Khánh Hòa, Việt Nam"}
    nid = first_id
    for f in rules.places.features:
        if (f["zone"], f["vi"]) in present:
            continue
        tags = {"place": f["place"], "name": f.get("label", f["vi"]), "name:vi": f["vi"], "source": "osmvn"}
        if "wikidata" in f:
            tags["wikidata"] = f["wikidata"]
        if f["place"] in ("reef", "shoal"):
            del tags["place"]
            tags["natural"] = f["place"]
        if f["en"]:
            tags["name:en"] = f["en"]
        if "shelf" not in f:  # thềm lục địa phía nam không thuộc Đặc khu Trường Sa
            tags["is_in"] = where[f["zone"]]
        yield osmium.osm.mutable.Node(id=nid, version=1, visible=True, location=(f["lon"], f["lat"]), tags=tags), f
        nid += ID_GAP


def fix(src, dst, *, zh="sea", add_labels=True, overwrite=False):
    """Sửa `src` và ghi ra `dst`. Trả về Report."""
    src, dst = os.fspath(src), os.fspath(dst)
    if os.path.exists(dst) and os.path.samefile(src, dst):
        raise ValueError("File đầu ra phải khác file đầu vào")
    if os.path.exists(dst) and not overwrite:
        raise FileExistsError(dst)
    rules, report = Rules(zh=zh), Report()
    scan = _Scan(rules)
    scan.apply_file(src)
    plan = Plan(scan, rules, report)

    folder, name = os.path.split(dst)
    # Ghi trong thư mục riêng cùng ổ với đích, giữ đuôi file để osmium biết định dạng.
    with tempfile.TemporaryDirectory(dir=folder or ".") as work:
        tmp = os.path.join(work, name)
        with osmium.SimpleWriter(tmp) as writer:
            present = _present(src, scan, plan, rules) if add_labels else set()
            flushed = not add_labels

            def flush():
                for node, f in _label_nodes(rules, present, scan.max_node + 1):
                    writer.add_node(node)
                    report.add("them_nhan", f"n{node.id}", f["vi"])

            # Node không có thẻ được chép thẳng bằng C++, không đi qua Python.
            plain = osmium.filter.EmptyTagFilter().enable_for(osmium.osm.NODE)
            for obj in osmium.FileProcessor(src).with_filter(plain).handler_for_filtered(writer):
                if not flushed and not obj.is_node():
                    flush()
                    flushed = True
                _emit(obj, writer, scan, plan, rules, report)
            if not flushed:
                flush()
        os.replace(tmp, dst)
    return report


def _zone(obj, kind, scan, plan):
    if kind == "n":
        z = scan.nodes.get(obj.id)
        return (z, scan.locs[obj.id]) if z else None
    if kind == "w":
        w = scan.ways.get(obj.id)
        return (w[0], w[2]) if w else None
    return plan.rel_zone.get(obj.id)


def _fix_in_zone(tags, kind, oid, z, plan, rules):
    vn = kind == "w" and oid in plan.vn_ways or kind == "r" and rules.is_vietnamese_admin(tags)
    if vn:
        tags = rules.clean_vietnamese_boundary(tags)
        if kind == "r":
            return tags
    elif z[0] == "bien_dong" and rules.is_claim_boundary(tags):
        vn = True  # ranh giới nước thứ ba ngoài khơi: không đụng tới nét
    return rules.fix_zone_tags(tags, z[0], *z[1], keep_boundary=vn)


def _present(src, scan, plan, rules):
    """Các thực thể đã có sẵn trong dữ liệu (để không thêm nhãn trùng)."""
    found = set()
    for obj in osmium.FileProcessor(src).with_filter(osmium.filter.KeyFilter("place", "natural", "seamark:type", "reef")):
        kind = "n" if obj.is_node() else "w" if obj.is_way() else "r"
        z = _zone(obj, kind, scan, plan)
        group = rules.archipelago(dict(obj.tags))
        if group:
            if kind == "n":
                found.add((group["zone"], group["vi"]))
            continue
        if z and not (kind == "w" and obj.id in plan.drop_ways) and not (kind == "r" and obj.id in plan.drop_rels):
            tags = dict(obj.tags)
            if tags.get("place") in ("city", "town", "village", "county", "district"):
                continue
            f = rules.places.match(tags, z[0], *z[1]) if rules.is_place(tags) else None
            if f:
                found.add((f["zone"], f["vi"]))
    return found


def _emit(obj, writer, scan, plan, rules, report):
    kind = "n" if obj.is_node() else "w" if obj.is_way() else "r"
    oid = obj.id
    if kind == "n" and not obj.tags:
        return writer.add_node(obj)
    if kind == "w" and oid in plan.drop_ways or kind == "r" and oid in plan.drop_rels:
        return None
    add = {"n": writer.add_node, "w": writer.add_way, "r": writer.add_relation}[kind]
    tags = dict(obj.tags)
    new = tags
    z = _zone(obj, kind, scan, plan)

    if rules.is_nine_dash(tags) and kind != "r":
        report.add("bo_duong_luoi_bo", f"{kind}{oid}", tags.get("name", ""))
        if kind == "w":
            return None
        return add(obj.replace(tags={}))
    if kind != "r" and rules.is_old_province_label(tags):
        report.add("bo_tinh_cu", f"{kind}{oid}", tags["name"])
        return add(obj.replace(tags={}))
    if kind == "w" and oid in plan.strip_ways:
        new = rules.strip_boundary(new)
    if z:
        new = _fix_in_zone(new, kind, oid, z, plan, rules)
    else:
        new = rules.fix_global(new)
    if kind == "r" and _is_province(tags):
        new, _ = rules.fix_province(new)

    members = None
    if kind == "r":
        cur = plan.rel_members.get(oid)
        base = cur if cur is not None else [(m.type, m.ref, m.role) for m in obj.members]
        kept = [m for m in base if not (m[0] == "w" and m[1] in plan.drop_ways or m[0] == "r" and m[1] in plan.drop_rels)]
        if cur is not None or len(kept) != len(base):
            members = kept
            if not kept:
                return None
    if new == tags and members is None:
        return add(obj)
    if new != tags:
        a, b = tags.get("name", ""), new.get("name", "")
        report.add("sua_the", f"{kind}{oid}", f"{a} -> {b}" if a != b else a)
    repl = {"tags": new}
    if members is not None:
        repl["members"] = members
    return add(obj.replace(**repl))


def check(path):
    """Trả về danh sách lỗi (loại, đối tượng, chi tiết) còn trong file."""
    rules = Rules()
    scan = _Scan(rules)
    scan.apply_file(os.fspath(path))
    plan = Plan(scan, rules, Report())
    issues = []
    for kind, obj, detail in plan.report.changes:
        issues.append((kind, obj, detail))
    for name in plan.report.provinces_missing:
        issues.append(("thieu_tinh", "", name))
    labels = {f["vi"] for f in rules.places.features if f["place"] == "archipelago" and "label" in f}
    for obj in osmium.FileProcessor(os.fspath(path)):
        if not obj.tags:
            continue
        kind = "n" if obj.is_node() else "w" if obj.is_way() else "r"
        tags = dict(obj.tags)
        ref = f"{kind}{obj.id}"
        if kind != "r" and rules.is_nine_dash(tags):
            issues.append(("duong_luoi_bo", ref, tags.get("name", "")))
        if kind != "r" and rules.is_old_province_label(tags):
            issues.append(("bo_tinh_cu", ref, tags["name"]))
        if kind == "r" and _is_province(tags) and obj.id not in plan.drop_rels:
            fixed, _ = rules.fix_province(tags)
            if fixed != tags:
                changes = [f"{k}: {tags.get(k, '')} -> {v}" for k, v in fixed.items() if tags.get(k) != v]
                issues.append(("ten_tinh_sai", ref, "; ".join(changes)))
        z = _zone(obj, kind, scan, plan)
        if z:
            labels.discard(tags.get("name:vi"))
            if _fix_in_zone(tags, kind, obj.id, z, plan, rules) != tags:
                issues.append(("ten_sai_trong_vung", ref, tags.get("name", "")))
        elif rules.fix_global(tags) != tags:
            issues.append(("ten_bien_sai", ref, tags.get("name", "")))
    issues.extend(("thieu_quan_dao", "", x) for x in sorted(labels))
    return issues
