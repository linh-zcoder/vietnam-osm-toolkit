"""Sinh src/osmvn/data/places.json và docs/danh-sach-dao.md. Sửa bảng ở đây rồi chạy: python tools/build_data.py"""
import json, re, pathlib
HS, TS = "hoang_sa", "truong_sa"
# zone; tên Việt; tên Anh; pinyin; chữ Hán; vĩ độ; kinh độ; loại place; tên khác (;)
T = """
hoang_sa|Đảo Phú Lâm|Woody Island|Yongxing Dao|永兴岛;永興島|16 50 04|112 20 15|island|
hoang_sa|Đảo Đá|Rocky Island|Shi Dao;Shidao|石岛;石島|16 50 40|112 20 50|islet|Hòn Đá
hoang_sa|Đảo Tây|West Sand|Xi Shazhou|西沙洲|16 58 39|112 12 43|islet|Cồn Cát Tây
hoang_sa|Đảo Cây|Tree Island|Zhaoshu Dao;Zhaoshudao|赵述岛;趙述島|16 58 48|112 16 16|islet|Đảo Cù Mộc
hoang_sa|Đảo Bắc|North Island|Bei Dao|北岛;北島|16 57 50|112 18 34|islet|
hoang_sa|Đảo Trung|Middle Island|Zhong Dao|中岛;中島|16 57 18|112 19 28|islet|
hoang_sa|Đảo Nam|South Island|Nan Dao|南岛;南島|16 56 47|112 20 04|islet|
hoang_sa|Cồn Cát Bắc|North Sand|Bei Shazhou|北沙洲|16 56 16|112 20 30|islet|
hoang_sa|Cồn Cát Trung|Middle Sand|Zhong Shazhou|中沙洲|16 56 03|112 20 37|islet|
hoang_sa|Cồn Cát Nam|South Sand|Nan Shazhou|南沙洲|16 55 45|112 20 45|islet|
hoang_sa|Bãi Bình Sơn|Iltis Bank|Yinshuo Tan;Yin Shuo Tan|银砾滩;银铄滩|16 46 00|112 13 00|shoal|
hoang_sa|Đảo Quang Ảnh|Money Island|Jinyin Dao|金银岛;金銀島|16 26 52|111 30 30|islet|Đảo Vĩnh Lạc
hoang_sa|Đá Hải Sâm|Antelope Reef|Lingyang Jiao|羚羊礁|16 27 50|111 35 20|reef|
hoang_sa|Đảo Hữu Nhật|Robert Island|Ganquan Dao|甘泉岛;甘泉島|16 30 20|111 35 07|islet|Đảo Cam Tuyền
hoang_sa|Đảo Hoàng Sa|Pattle Island|Shanhu Dao|珊瑚岛;珊瑚島|16 32 02|111 36 25|island|
hoang_sa|Đảo Ốc Hoa||Quanfu Dao|全富岛;全富島|16 34 29|111 40 24|islet|
hoang_sa|Bãi Xà Cừ|Observation Bank|Yin Yu;Yinyu|银屿;銀嶼|16 34 50|111 42 30|islet|Cồn Quan Sát;Silver Islet
hoang_sa|Đảo Ba Ba||Yagong Dao|鸭公岛;鴨公島|16 34 00|111 41 11|islet|
hoang_sa|Đảo Duy Mộng|Drummond Island|Jinqing Dao|晋卿岛;晉卿島|16 27 50|111 44 30|islet|
hoang_sa|Đảo Quang Hòa|Duncan Island|Chenhang Dao|琛航岛;琛航島|16 27 05|111 42 45|island|Đảo Quang Hòa Đông
hoang_sa|Đảo Quang Hòa Tây|Palm Island|Guangjin Dao|广金岛;廣金島|16 27 04|111 42 07|islet|
hoang_sa|Bãi Châu Nhai|Bremen Bank|Binmei Tan|滨湄滩;濱湄灘|16 20 00|112 25 40|shoal|
hoang_sa|Bãi Quảng Nghĩa|Jehangire Bank|Zhanhan Tan|湛涵滩;湛涵灘|16 19 40|112 41 10|shoal|
hoang_sa|Bãi Thủy Tề|Neptuna Bank|Beibian Lang|北边廊;北邊廊|16 30 50|112 32 42|shoal|Neptuna Banks
hoang_sa|Hòn Tháp|Pyramid Rock|Gaojian Shi|高尖石|16 34 37|112 38 32|islet|
hoang_sa|Đảo Linh Côn|Lincoln Island|Dong Dao|东岛;東島|16 39 40|112 44 08|island|
hoang_sa|Đá Lồi|Discovery Reef|Huaguang Jiao|华光礁;華光礁|16 13 52|111 41 35|reef|
hoang_sa|Đảo Bạch Quy|Passu Keah|Panshi Yu|盘石屿;盤石嶼|16 03 24|111 45 42|islet|
hoang_sa|Bãi Ốc Tai Voi|Herald Bank|Songtao Tan|嵩焘滩;嵩燾灘|15 43 00|112 13 00|shoal|
hoang_sa|Đá Bông Bay|Bombay Reef|Langhua Jiao|浪花礁|16 02 41|112 31 06|reef|
hoang_sa|Đá Chim Én|Vuladdore Reef|Yuzhuo Jiao|玉琢礁|16 20 50|112 01 30|reef|Đá Chim Yến
hoang_sa|Bãi Gò Nổi|Dido Bank|Xidu Tan|西渡滩;西渡灘|16 49 00|112 53 00|shoal|
hoang_sa|Đá Bắc|North Reef|Bei Jiao|北礁|17 05 25|111 30 13|reef|
hoang_sa|Đảo Tri Tôn|Triton Island|Zhongjian Dao|中建岛;中建島|15 47 00|111 12 00|island|
hoang_sa|Nhóm An Vĩnh|Amphitrite Group|Xuande Qundao|宣德群岛;宣德群島;宣德環礁|16 53 00|112 17 00|archipelago|Nhóm Tuyên Đức
hoang_sa|Nhóm Lưỡi Liềm|Crescent Group|Yongle Qundao|永乐群岛;永樂群島;永樂環礁|16 30 00|111 40 00|archipelago|Nhóm Nguyệt Thiềm
truong_sa|Đảo Song Tử Đông|Northeast Cay|Beizi Dao|北子岛;北子島|11 27 16|114 21 20|island|Parola
truong_sa|Đảo Song Tử Tây|Southwest Cay|Nanzi Dao|南子岛;南子島|11 25 49|114 19 52|island|Pugad
truong_sa|Đá Nam|South Reef|Nailuo Jiao|奈罗礁;奈羅礁|11 23 07|114 18 06|reef|
truong_sa|Đá Bắc|North Reef|Gongshi Jiao|贡士礁;貢士礁|11 27 43|114 23 33|reef|North Danger Reef North
truong_sa|Bãi Đinh Ba|Trident Shoal|Yongdeng Ansha|永登暗沙|11 27 24|114 40 32|shoal|
truong_sa|Bãi Núi Cầu|Lys Shoal|Lesi Ansha|乐斯暗沙;樂斯暗沙|11 20 51|114 36 15|shoal|
truong_sa|Đảo Thị Tứ|Thitu Island|Zhongye Dao|中业岛;中業島|11 03 18|114 17 09|island|Pag-asa;Pag-asa Island;Pagasa Island
truong_sa|Đá Xu Bi|Subi Reef|Zhubi Jiao;Zhubi Dao|渚碧礁;渚碧岛|10 55 30|114 05 00|reef|Đá Su Bi;Zamora Reef
truong_sa|Đảo Bến Lạc|West York Island|Xiyue Dao|西月岛;西月島|11 05 04|115 01 31|island|Đảo Dừa;Likas Island
truong_sa|Đá Cá Nhám|Irving Reef|Huoai Jiao|火艾礁|10 52 28|114 55 08|reef|Balagtas Reef
truong_sa|Đảo Loại Ta|Loaita Island|Nanyue Dao|南钥岛;南鑰島|10 40 08|114 25 25|island|Kota Island
truong_sa|Đảo Loại Ta Tây|Loaita Cay|Nanyao Shazhou|南钥沙洲;南鑰沙洲|10 43 42|114 21 04|islet|Panata Island
truong_sa|Đá An Nhơn|Lankiam Cay|Yangxin Shazhou|杨信沙洲;楊信沙洲|10 42 39|114 32 02|islet|Kota Cay
truong_sa|Đảo Ba Bình|Itu Aba|Taiping Dao|太平岛;太平島|10 22 40|114 21 54|island|Đảo Thái Bình;Itu Aba Island;Taiping Island;Ligaw Island
truong_sa|Bãi Bàn Than|Zhongzhou Reef|Zhongzhou Jiao|中洲礁|10 23 14|114 24 49|reef|
truong_sa|Đá Hợp|Hopps Reef|Lusha Jiao|鲁沙礁;魯沙礁|10 15 04|115 22 01|reef|
truong_sa|Đá Phật Tự|Hardy Reef|Banlu Jiao|半路礁|10 07 23|116 08 36|reef|
truong_sa|Đá Khúc Giác|Iroquois Reef|Houteng Jiao|鲎藤礁;鱟藤礁|10 37 37|116 10 35|reef|
truong_sa|Đá Long Điền|Boxall Reef|Niuchelun Jiao|牛车轮礁;牛車輪礁|09 36 05|116 09 58|reef|
truong_sa|Bãi Cái Mép|Bombay Shoal|Pengbo Ansha|蓬勃暗沙|09 27 27|116 55 36|reef|
truong_sa|Bãi Đồi Mồi|Royal Captain Shoal|Jianzhang Jiao|舰长礁;艦長礁|09 02 44|116 39 48|reef|
truong_sa|Đá Men Di|Menzies Reef|Mengzi Jiao|蒙自礁|11 09 03|114 47 48|reef|
truong_sa|Đá Sác Lốt|Royal Charlotte Reef|Huanglu Jiao|皇路礁|06 56 36|113 34 49|reef|
truong_sa|Đảo Sơn Ca|Sand Cay|Dunqian Shazhou|敦谦沙洲;敦謙沙洲|10 22 34|114 28 48|island|
truong_sa|Đảo Nam Yết|Namyit Island|Hongxiu Dao|鸿庥岛;鴻庥島|10 10 49|114 21 39|island|
truong_sa|Đá Núi Thị|Petley Reef|Bolan Jiao|舶兰礁;舶蘭礁|10 24 22|114 35 02|reef|Đá Thị
truong_sa|Đá Én Đất|Eldad Reef|Anda Jiao|安达礁;安達礁|10 20 36|114 42 10|reef|
truong_sa|Đá Ga Ven|Gaven Reefs|Nanxun Jiao;Nanxun Dao|南薰礁;南薰岛|10 11 27|114 14 02|reef|Gaven Reef;Gaven Reefs North
truong_sa|Đá Lớn|Discovery Great Reef|Daxian Jiao|大现礁;大現礁|10 03 29|113 51 16|reef|Great Discovery Reef
truong_sa|Đá Nhỏ|Discovery Small Reef|Xiaoxian Jiao|小现礁;小現礁|09 59 53|114 00 16|reef|Small Discovery Reef
truong_sa|Đảo Sinh Tồn|Sin Cowe Island|Jinghong Dao|景宏岛;景宏島|09 52 45|114 19 00|island|
truong_sa|Đảo Sinh Tồn Đông|Grierson Reef|Ranqing Shazhou|染青沙洲|09 54 09|114 33 51|islet|Sin Cowe East Island
truong_sa|Đá Gạc Ma|Johnson South Reef|Chigua Jiao;Chigua Dao|赤瓜礁;赤瓜岛|09 43 09|114 16 56|reef|Mabini Reef;Johnson Reef
truong_sa|Đá Cô Lin|Collins Reef|Guihan Jiao|鬼喊礁|09 46 14|114 15 27|reef|Johnson North Reef
truong_sa|Đá Len Đao|Lansdowne Reef|Qiong Jiao|琼礁;瓊礁|09 46 45|114 22 12|reef|
truong_sa|Đá Tư Nghĩa|Hughes Reef|Dongmen Jiao;Dongmen Dao|东门礁;東門礁;东门岛|09 54 40|114 29 50|reef|
truong_sa|Đá Ken Nan|McKennan Reef|Ximen Jiao|西门礁;西門礁|09 53 49|114 27 40|reef|Kennan Reef
truong_sa|Đá Ba Đầu|Whitsun Reef|Niue Jiao|牛轭礁;牛軛礁|09 59 29|114 38 57|reef|Julian Felipe Reef
truong_sa|Đá Chữ Thập|Fiery Cross Reef|Yongshu Jiao;Yongshu Dao|永暑礁;永暑岛|09 36 59|112 58 16|reef|Kagitingan Reef
truong_sa|Đá Châu Viên|Cuarteron Reef|Huayang Jiao;Huayang Dao|华阳礁;華陽礁;华阳岛|08 51 43|112 50 14|reef|Calderon Reef
truong_sa|Đá Đông|East Reef|Dong Jiao|东礁;東礁|08 49 34|112 35 44|reef|East London Reef;London East Reef
truong_sa|Đảo Trường Sa Đông|Central Reef|Zhong Jiao|中礁|08 55 53|112 20 59|islet|Central London Reef;London Central Reef
truong_sa|Đá Tây|West Reef|Xi Jiao|西礁|08 51 47|112 13 26|reef|West London Reef;London West Reef
truong_sa|Đảo Trường Sa|Spratly Island|Nanwei Dao|南威岛;南威島|08 38 42|111 55 11|island|Đảo Trường Sa Lớn;Storm Island
truong_sa|Đá Lát|Ladd Reef|Riji Jiao|日积礁;日積礁|08 40 05|111 40 28|reef|
truong_sa|Đảo Phan Vinh|Pearson Reef|Bisheng Jiao|毕生礁;畢生礁|08 57 27|113 40 16|islet|
truong_sa|Đá Tốc Tan|Alison Reef|Liumen Jiao|六门礁;六門礁|08 48 29|113 59 04|reef|
truong_sa|Đá Núi Le|Cornwallis South Reef|Nanhua Jiao|南华礁;南華礁|08 43 01|114 10 57|reef|
truong_sa|Đá Tiên Nữ|Pigeon Reef|Wumie Jiao|无乜礁;無乜礁|08 51 32|114 39 22|reef|Tennent Reef
truong_sa|Đá Núi Môn|Maralie Reef|Shipan Zai|石盘仔;石盤仔|09 12 26|113 39 49|reef|Bittern Reef
truong_sa|Đảo An Bang|Amboyna Cay|Anbo Shazhou|安波沙洲|07 53 36|112 55 16|islet|
truong_sa|Đá Thuyền Chài|Barque Canada Reef|Bai Jiao|柏礁|08 10 20|113 18 22|reef|Bãi Thuyền Chài
truong_sa|Đá Vành Khăn|Mischief Reef|Meiji Jiao;Meiji Dao|美济礁;美濟礁;美济岛|09 54 23|115 32 12|reef|Panganiban Reef
truong_sa|Bãi Cỏ Mây|Second Thomas Shoal|Renai Jiao|仁爱礁;仁愛礁|09 44 57|115 51 47|reef|Ayungin Shoal;Ayungin
truong_sa|Bãi Suối Ngà|First Thomas Shoal|Xinyi Jiao|信义礁;信義礁|09 19 42|115 55 53|reef|
truong_sa|Bãi Sa Bin|Sabina Shoal|Xianbin Jiao|仙宾礁;仙賓礁|09 45 30|116 29 27|reef|Escoda Shoal
truong_sa|Bãi Trăng Khuyết|Half Moon Shoal|Banyue Jiao|半月礁|08 54 16|116 16 30|reef|Hasa-Hasa Shoal
truong_sa|Đá Suối Ngọc|Alicia Annie Reef|Xiane Jiao|仙娥礁|09 22 42|115 26 41|reef|
truong_sa|Đảo Vĩnh Viễn|Nanshan Island|Mahuan Dao;Ma Huan Dao|马欢岛;馬歡島|10 44 03|115 48 11|islet|Lawak Island
truong_sa|Đảo Bình Nguyên|Flat Island|Feixin Dao|费信岛;費信島|10 49 05|115 49 25|islet|Patag Island
truong_sa|Đá Công Đo|Commodore Reef|Siling Jiao|司令礁|08 21 58|115 13 06|reef|Rizal Reef
truong_sa|Bãi Thám Hiểm|Investigator Shoal|Yuya Ansha|榆亚暗沙;榆亞暗沙|08 07 36|114 41 08|shoal|
truong_sa|Đá Kỳ Vân|Mariveles Reef|Nanhai Jiao|南海礁|07 58 38|113 54 47|reef|Terumbu Mantanani
truong_sa|Đá Én Ca|Erica Reef|Boji Jiao|簸箕礁|08 06 24|114 07 57|reef|Terumbu Siput
truong_sa|Bãi Kiêu Ngựa|Ardasier Bank|Andu Tan|安渡滩;安渡灘|07 44 53|114 14 42|shoal|Ardasier Reef;Terumbu Ubi
truong_sa|Đá Suối Cát|Dallas Reef|Guangxing Jiao|光星礁|07 37 13|113 47 40|reef|Terumbu Laya
truong_sa|Đá Hoa Lau|Swallow Reef|Danwan Jiao|弹丸礁;彈丸礁|07 22 29|113 49 27|reef|Layang-Layang;Pulau Layang-Layang
truong_sa|Bãi Cỏ Rong|Reed Tablemount|Liyue Tan|礼乐滩;禮樂灘|11 21 58|116 46 05|shoal|Reed Bank;Recto Bank
truong_sa|Cụm Sinh Tồn|Union Banks|Jiuzhang Qunjiao|九章群礁|09 49 00|114 25 00|archipelago|Union Reefs
truong_sa|Cụm Nam Yết|Tizard Bank|Zhenghe Qunjiao|郑和群礁;鄭和群礁|10 18 00|114 27 00|archipelago|Tizard Banks
truong_sa|Cụm Song Tử|North Danger Reef|Shuangzi Qunjiao|双子群礁;雙子群礁|11 25 00|114 21 00|archipelago|
truong_sa|Cụm Loại Ta|Loaita Bank|Daoming Qunjiao|道明群礁|10 45 00|114 30 00|archipelago|
truong_sa|Cụm Thị Tứ|Thitu Reefs|Zhongye Qunjiao|中业群礁;中業群礁|11 03 29|114 16 21|archipelago|
"""
VN = """
dk1|Bãi Tư Chính|Vanguard Bank|Wanan Tan|万安滩;萬安灘|07 29 26|109 44 34|shoal|
dk1|Bãi Phúc Nguyên|Prince Consort Bank|Xiwei Tan|西卫滩;西衛灘|07 53 48|109 58 29|shoal|
dk1|Bãi Phúc Tần|Prince of Wales Bank|Guangya Tan|广雅滩;廣雅灘|08 07 49|110 31 24|shoal|
dk1|Bãi Huyền Trân|Alexandra Bank|Renjun Tan|人骏滩;人駿灘|08 01 17|110 36 42|shoal|
dk1|Bãi Quế Đường|Grainger Bank|Lizhun Tan|李准滩;李準灘|07 48 19|110 28 33|shoal|
dk1|Bãi Vũng Mây|Rifleman Bank|Nanwei Tan|南薇滩;南薇灘|07 46 10|111 39 02|shoal|
"""
def dms(s):
    d, m, x = map(float, s.split()); return round(d + m/60 + x/3600, 6)
sp = lambda s: [x.strip() for x in s.split(";") if x.strip()]
feats = [dict(zone="hoang_sa", vi="Quần đảo Hoàng Sa", en="Paracel Islands", pinyin=["Xisha Qundao","Xisha Islands"],
  han=["西沙群岛","西沙群島"], lat=15.95, lon=112.05, place="archipelago", aliases=["Hoàng Sa","Paracel"], label="Quần đảo Hoàng Sa (Việt Nam)", wikidata="Q274388"),
 dict(zone="truong_sa", vi="Quần đảo Trường Sa", en="Spratly Islands", pinyin=["Nansha Qundao","Nansha Islands"],
  han=["南沙群岛","南沙群島"], lat=9.6, lon=113.4, place="archipelago", aliases=["Trường Sa","Spratly","Spratlys","Kalayaan"], label="Quần đảo Trường Sa (Việt Nam)", wikidata="Q215664")]
for line in (T+VN).strip().splitlines():
    if not line.strip(): continue
    z,vi,en,py,han,la,lo,pl,al = line.split("|")
    feats.append(dict(zone="truong_sa" if z=="dk1" else z, vi=vi, en=en, pinyin=sp(py), han=sp(han), lat=dms(la), lon=dms(lo), place=pl, aliases=sp(al)))
seas = [dict(vi="Biển Đông", en="East Sea", pinyin=["Nan Hai","Nanhai"], han=["南海","南中国海","南中國海","中國南海","中国南海"], aliases=["South China Sea","East Vietnam Sea","West Philippine Sea"], lat=14.0, lon=113.5),
 dict(vi="Vịnh Bắc Bộ", en="Gulf of Tonkin", pinyin=["Beibu Wan","Beibu Gulf"], han=["北部湾","北部灣","东京湾"], aliases=["Tonkin Gulf"], lat=20.0, lon=107.8)]
out = pathlib.Path(__file__).parents[1]/"src/osmvn/data/places.json"
out.write_text(json.dumps(dict(features=feats, seas=seas), ensure_ascii=False, indent=1)+"\n", encoding="utf-8")
rows = ["# Danh sách đảo, đá, bãi", "",
        "File này được sinh từ `tools/build_data.py`, đừng sửa trực tiếp. Toạ độ là vị trí gần đúng để đặt nhãn. Nguồn tên: xem [quy tắc dữ liệu](quy-tac-du-lieu.md#nguồn-tên-và-toạ-độ).", ""]
for zone, title in ((HS, "Hoàng Sa"), (TS, "Trường Sa và thềm lục địa phía nam")):
    sel = [f for f in feats if f["zone"] == zone]
    rows += [f"## {title} ({len(sel)})", "", "| Tên Việt Nam | Tên quốc tế | Vĩ độ | Kinh độ |", "|---|---|---:|---:|"]
    rows += [f"| {f['vi']} | {f['en']} | {f['lat']:.4f} | {f['lon']:.4f} |" for f in sel] + [""]
(out.parents[3]/"docs/danh-sach-dao.md").write_text("\n".join(rows), encoding="utf-8")
print(len(feats), "thực thể")
