"""Sinh src/osmvn/data/places.json và docs/danh-sach-dao.md. Sửa bảng ở đây rồi chạy: python tools/build_data.py"""
import json
import math
import pathlib

# Mỗi dòng: số thứ tự|tên Việt|tên quốc tế|pinyin;...|chữ Hán;...|vĩ độ|kinh độ|loại|tên khác;...
#
# Số thứ tự B1..B50, C1..C133 là mục trong danh mục kèm Thông tư 33/2024/TT-BTNMT. Tên và toạ độ của
# các dòng này chép nguyên văn từ danh mục (hệ VN-2000). Dòng ghi "x" không có trong danh mục, toạ độ WGS84.
HOANG_SA = """
B1|Đá Bắc|North Reef|Bei Jiao|北礁|17 06 00|111 30 48|reef|
B2|Cụm Lưỡi Liềm|Crescent Group|Yongle Qundao|永乐群岛;永樂群島;永樂環礁|16 30 00|111 40 00|archipelago|Nhóm Lưỡi Liềm;Nhóm Nguyệt Thiềm
B3|Đảo Quang Ảnh|Money Island|Jinyin Dao|金银岛;金銀島|16 26 57|111 30 20|islet|Đảo Vĩnh Lạc
B4|Đá Hải Sâm|Antelope Reef|Lingyang Jiao|羚羊礁|16 28 00|111 35 30|reef|
B5|Đảo Hữu Nhật|Robert Island|Ganquan Dao|甘泉岛;甘泉島|16 30 26|111 35 02|islet|Đảo Cam Tuyền
B6|Đảo Hoàng Sa|Pattle Island|Shanhu Dao|珊瑚岛;珊瑚島|16 32 08|111 36 22|island|
B7|Đảo Ốc Hoa||Quanfu Dao|全富岛;全富島|16 34 10|111 39 44|islet|
B8|Bãi Xà Cừ|Observation Bank|Yin Yu;Yinyu|银屿;銀嶼|16 34 54|111 42 54|islet|Cồn Quan Sát;Silver Islet
B9|Đảo Ba Ba||Yagong Dao|鸭公岛;鴨公島|16 34 03|111 41 06|islet|
B10|Đảo Lưỡi Liềm||||16 30 30|111 46 12|islet|
B11|Đảo Duy Mộng|Drummond Island|Jinqing Dao|晋卿岛;晉卿島|16 27 53|111 44 23|islet|
B12|Đảo Quang Hòa|Duncan Island|Chenhang Dao|琛航岛;琛航島|16 27 10|111 42 36|island|Đảo Quang Hòa Đông
B13|Bãi Ngự Bình||Yongnan Ansha;Yongnan Shoal|永南暗沙|16 27 19|111 39 18|shoal|
B14|Đá Lồi|Discovery Reef|Huaguang Jiao|华光礁;華光礁|16 15 00|111 41 00|reef|
B15|Đảo Bạch Quy|Passu Keah|Panshi Yu|盘石屿;盤石嶼|16 03 30|111 46 54|islet|
B16|Đá Chim Én|Vuladdore Reef|Yuzhuo Jiao|玉琢礁|16 20 48|112 02 36|reef|Đá Chim Yến
B17|Cụm An Vĩnh|Amphitrite Group|Xuande Qundao|宣德群岛;宣德群島;宣德環礁|16 53 36|112 17 18|archipelago|Nhóm An Vĩnh;Nhóm Tuyên Đức
B18|Bãi Bình Sơn|Iltis Bank|Yinshuo Tan;Yin Shuo Tan|银砾滩;银铄滩|16 46 36|112 13 12|shoal|
B19|Bãi Bình Sơn Đông||||16 44 51|112 15 51|shoal|
B20|Cồn Cát Tây|West Sand|Xi Shazhou|西沙洲|16 58 45|112 12 36|islet|Đảo Tây
B21|Đá Trương Nghĩa||||16 58 36|112 15 48|reef|
B22|Đảo Cây|Tree Island|Zhaoshu Dao;Zhaoshudao|赵述岛;趙述島|16 58 52|112 16 11|islet|Đảo Cù Mộc
B23|Đảo Bắc|North Island|Bei Dao|北岛;北島|16 58 00|112 18 18|islet|
B24|Đảo Trung|Middle Island|Zhong Dao|中岛;中島|16 57 24|112 19 21|islet|
B25|Đảo Nam|South Island|Nan Dao|南岛;南島|16 56 56|112 19 54|islet|
B26|Cồn Cát Nam||Dongxin Shazhou|东新沙洲|16 55 27|112 20 38|islet|
B27|Bãi Cát Nam|South Sand|Nan Shazhou|南沙洲|16 55 52|112 20 38|islet|
B28|Bãi Cát Trung|Middle Sand|Zhong Shazhou|中沙洲|16 56 08|112 20 30|islet|Cồn Cát Trung
B29|Đảo Cát|North Sand|Bei Shazhou|北沙洲|16 56 22|112 20 23|islet|Cồn Cát Bắc
B30|Đảo Đá|Rocky Island|Shi Dao;Shidao|石岛;石島|16 50 46|112 20 44|islet|Hòn Đá
B31|Đảo Phú Lâm|Woody Island|Yongxing Dao|永兴岛;永興島|16 50 12|112 20 00|island|
B32|Bãi Đèn Pha||Shanhudong Ansha|珊瑚东暗沙|16 32 05|111 37 34|shoal|
B33|Đá Sơn Kỳ||||16 34 48|111 40 35|reef|
B34|Đá Trà Tây||Xianshe Yu|咸舍屿|16 32 51|111 42 49|reef|
B35|Bãi Châu Nhai|Bremen Bank|Binmei Tan|滨湄滩;濱湄灘|16 19 36|112 25 24|shoal|
B36|Bãi Thủy Tề Nam lớn||||16 29 33|112 29 49|shoal|
B37|Bãi Thủy Tề Nam nhỏ||||16 27 47|112 28 38|shoal|
B38|Đá Bông Bay|Bombay Reef|Langhua Jiao|浪花礁|16 02 00|112 30 00|reef|
B39|Bãi cạn Gò Nổi|Dido Bank|Xidu Tan|西渡滩;西渡灘|16 49 20|112 53 04|shoal|Bãi Gò Nổi
B40|Đảo Linh Côn|Lincoln Island|Dong Dao|东岛;東島|16 40 18|112 43 36|island|
B41|Đá Hòn Tháp Bắc||||16 35 38|112 37 53|reef|
B42|Hòn Tháp|Pyramid Rock|Gaojian Shi|高尖石|16 34 42|112 38 26|islet|
B43|Bãi Thủy Tề Bắc||||16 33 01|112 35 23|shoal|
B44|Bãi Thủy Tề|Neptuna Bank|Beibian Lang|北边廊;北邊廊|16 31 29|112 32 45|shoal|Neptuna Banks
B45|Bãi Quảng Nghĩa Bắc||||16 25 13|112 37 53|shoal|
B46|Bãi Quảng Nghĩa|Jehangire Bank|Zhanhan Tan|湛涵滩;湛涵灘|16 19 36|112 41 00|shoal|
B47|Bãi Châu Nhai Đông||||16 21 08|112 32 20|shoal|
B48|Đảo Tri Tôn|Triton Island|Zhongjian Dao|中建岛;中建島|15 47 09|111 11 51|island|
B49|Bãi ngầm Ốc Tai Voi|Herald Bank|Songtao Tan|嵩焘滩;嵩燾灘|15 43 49|112 13 52|shoal|Bãi Ốc Tai Voi
x|Đảo Quang Hòa Tây|Palm Island|Guangjin Dao|广金岛;廣金島|16 27 04|111 42 07|islet|
"""
TRUONG_SA = """
C1|Cụm Song Tử|North Danger Reef|Shuangzi Qunjiao|双子群礁;雙子群礁|11 25 24|114 21 24|archipelago|
C2|Đá Bắc|North Reef|Gongshi Jiao|贡士礁;貢士礁|11 28 00|114 23 36|reef|North Danger Reef North
C3|Đảo Song Tử Đông|Northeast Cay|Beizi Dao|北子岛;北子島|11 27 14|114 21 11|island|Parola
C4|Đảo Song Tử Tây|Southwest Cay|Nanzi Dao|南子岛;南子島|11 25 48|114 19 47|island|Pugad
C5|Đá Nam|South Reef|Nailuo Jiao|奈罗礁;奈羅礁|11 23 20|114 17 48|reef|
C6|Bãi Đinh Ba|Trident Shoal|Yongdeng Ansha|永登暗沙|11 30 06|114 38 48|shoal|
C7|Bãi Núi Cầu|Lys Shoal|Lesi Ansha|乐斯暗沙;樂斯暗沙|11 20 42|114 34 14|shoal|
C8|Cụm Thị Tứ|Thitu Reefs|Zhongye Qunjiao|中业群礁;中業群礁|11 02 54|114 15 42|archipelago|
C9|Đá Vĩnh Hảo|Eastern Reef|||11 05 36|114 22 30|reef|
C10|Bãi đá Tri Lễ||Tiexian Jiao|铁线礁|11 03 42|114 13 18|reef|Sandy Cay;Sandy Cay Reef
C11|Bãi đá Tri Lễ Đông||||11 04 36|114 15 25|reef|Sandy Cay 1
C12|Đá Hoài Ân|Sandy Cay|||11 03 22|114 12 12|reef|Sandy Cay 3
C13|Bãi đá Xen Đi||||11 02 59|114 11 26|reef|
C14|Đá Trâm Đức||Meijiu Jiao|梅九礁|11 03 30|114 19 24|reef|Meijiu Reef
C15|Đá Trâm Đức Bắc||||11 03 56|114 19 16|reef|
C16|Đá Trâm Đức Nam||||11 03 17|114 20 23|reef|
C17|Đảo Thị Tứ|Thitu Island|Zhongye Dao|中业岛;中業島|11 03 12|114 17 06|island|Pag-asa;Pag-asa Island;Pagasa Island
C18|Đá Cái Vung||||11 02 16|114 10 27|reef|
C19|Đá An Lão|Menzies Reef|Mengzi Jiao|蒙自礁|11 09 06|114 47 54|reef|Đá Men Di
C20|Bãi Đường|||长滩;長灘|11 01 18|114 41 48|shoal|
C21|Đảo Bến Lạc|West York Island|Xiyue Dao|西月岛;西月島|11 04 58|115 01 18|island|Đảo Dừa;Likas Island
C22|Đá Đền Cây Cỏ|Western Reef|Fulusi Jiao|福禄寺礁|10 13 56|113 38 11|reef|
C23|Đá Lớn|Discovery Great Reef|Daxian Jiao|大现礁;大現礁|10 03 42|113 51 06|reef|Great Discovery Reef
C24|Đá Xu Bi|Subi Reef|Zhubi Jiao;Zhubi Dao|渚碧礁;渚碧岛|10 55 06|114 04 48|reef|Đá Su Bi;Zamora Reef
C25|Cụm Loại Ta|Loaita Bank|Daoming Qunjiao|道明群礁|10 45 24|114 31 06|archipelago|
C26|Bãi Loại Ta Nam|Loaita Nan|Shuanghuang Shazhou|双黄沙洲|10 42 19|114 19 41|shoal|Kota Magbanua Reef
C27|Đảo Loại Ta Tây|Loaita Cay|Nanyao Shazhou|南钥沙洲;南鑰沙洲|10 43 50|114 21 02|islet|Panata Island
C28|Đảo Loại Ta|Loaita Island|Nanyue Dao|南钥岛;南鑰島|10 40 09|114 25 20|island|Kota Island
C29|Đá Sa Huỳnh||||10 40 42|114 27 36|reef|Kota Reef 2
C30|Đá An Nhơn Nam||||10 41 24|114 29 42|reef|Kota Reef 3
C31|Đá An Nhơn|Lankiam Cay|Yangxin Shazhou|杨信沙洲;楊信沙洲|10 42 44|114 32 00|islet|Kota Cay
C32|Đá An Nhơn Bắc||Kugui Jiao|库归礁|10 46 14|114 35 28|reef|Kugui Reef
C33|Đá Cá Nhám|Irving Reef|Huoai Jiao|火艾礁|10 52 48|114 55 18|reef|Balagtas Reef
C34|Đá Tân Châu||||10 51 05|114 52 30|reef|
C35|Cụm Nam Yết|Tizard Bank|Zhenghe Qunjiao|郑和群礁;鄭和群礁|10 18 06|114 25 00|archipelago|Tizard Banks
C36|Đá Ga Ven|Gaven Reefs|Nanxun Jiao;Nanxun Dao|南薰礁;南薰岛|10 12 42|114 13 24|reef|Gaven Reef;Gaven Reefs North
C37|Đá Lạc|Gaven Reefs South|Xiaonanxun Jiao|小南熏礁;小南薰礁|10 09 54|114 15 06|reef|
C38|Đảo Nam Yết|Namyit Island|Hongxiu Dao|鸿庥岛;鴻庥島|10 10 48|114 21 54|island|
C39|Đảo Ba Bình|Itu Aba|Taiping Dao|太平岛;太平島|10 22 42|114 21 51|island|Đảo Thái Bình;Itu Aba Island;Taiping Island;Ligaw Island
C40|Đá Bàn Than|Zhongzhou Reef|Zhongzhou Jiao|中洲礁|10 23 14|114 24 47|reef|Bãi Bàn Than
C41|Đảo Sơn Ca|Sand Cay|Dunqian Shazhou|敦谦沙洲;敦謙沙洲|10 22 36|114 28 42|island|
C42|Đá Núi Thị|Petley Reef|Bolan Jiao|舶兰礁;舶蘭礁|10 24 42|114 35 09|reef|Đá Thị
C43|Đá Én Đất|Eldad Reef|Anda Jiao|安达礁;安達礁|10 21 18|114 41 48|reef|
C44|Đá Nhỏ|Discovery Small Reef|Xiaoxian Jiao|小现礁;小現礁|09 59 55|114 00 09|reef|Small Discovery Reef
C45|Đá Long Hải|Livock Reef|Sanjiao Jiao|三角礁|10 11 30|115 18 00|reef|Livrock Reef;Đá ngầm Tam Giác
C46|Đá Lục Giang|Hopps Reef|Lusha Jiao|鲁沙礁;魯沙礁|10 15 12|115 22 06|reef|Đá Hợp
C47|Cụm Bình Nguyên|||罗孔环礁|10 43 48|115 51 00|reef|
C48|Đảo Bình Nguyên|Flat Island|Feixin Dao|费信岛;費信島|10 49 00|115 49 14|islet|Patag Island
C49|Đảo Vĩnh Viễn|Nanshan Island|Mahuan Dao;Ma Huan Dao|马欢岛;馬歡島|10 44 03|115 48 06|islet|Lawak Island
C50|Cụm Hải Sâm|Jackson Atoll|Wufang Jiao|五方礁|10 29 48|115 45 42|reef|
C51|Đá Hoa|Hoare Reef|||10 32 07|115 43 47|reef|
C52|Đá Triêm Đức|Dickinson Reef|||10 32 12|115 47 16|reef|
C53|Đá Ninh Cơ|Deane Reef||五方西|10 30 00|115 42 20|reef|
C54|Đá Hội Đức|Hampson Reef||五方尾|10 27 55|115 43 26|reef|
C55|Đá Định Tường|Petch Reef|||10 27 44|115 46 45|reef|
C56|Cụm Hồ Tràm|Amy Douglas Bank|Antang Tan|安塘滩;安塘灘|10 53 48|116 19 30|reef|
C57|Đá Hợp Kim|Hopkins Reef|||10 48 30|116 05 30|reef|Dumara Reef
C58|Đá Ba Cờ|Baker Reef|||10 43 09|116 09 52|reef|Montes Reef
C59|Đá Khúc Giác|Iroquois Reef|Houteng Jiao|鲎藤礁;鱟藤礁|10 37 06|116 10 18|reef|
C60|Đá Trung Lễ||||10 57 54|116 25 18|reef|
C61|Đá Mỏ Vịt|Hirane Shoal|||10 53 42|116 26 18|reef|
C62|Cụm Đá Bắc||||10 49 42|116 40 30|reef|
C63|Đá Cỏ My||||10 47 38|116 41 19|reef|
C64|Đá Gò Già|Pennsylvania North Reef|||10 48 14|116 51 14|reef|
C65|Cụm Bãi cạn Nam|Southern Reefs|||10 29 30|116 40 42|reef|
C66|Đá Chà Và|Foulerton Reef|Donghua Jiao|东华礁;東華礁|10 33 04|116 55 52|reef|
C67|Đá Tây Nam|Pennsylvania South Reef|||10 18 48|116 29 42|reef|
C68|Đá Phật Tự|Hardy Reef|Banlu Jiao|半路礁|10 07 30|116 08 28|reef|
C69|Bãi Hải Yến||||10 35 12|116 59 54|shoal|
C70|Đá Chữ Thập|Fiery Cross Reef|Yongshu Jiao;Yongshu Dao|永暑礁;永暑岛|09 32 53|112 53 09|reef|Kagitingan Reef
C71|Đá Núi Mon|Maralie Reef|Shipan Zai|石盘仔;石盤仔|09 12 30|113 39 45|reef|Bittern Reef
C72|Cụm Sinh Tồn|Union Banks|Jiuzhang Qunjiao|九章群礁|09 52 54|114 29 18|archipelago|Union Reefs
C73|Đá Cô Lin|Collins Reef|Guihan Jiao|鬼喊礁|09 46 24|114 15 12|reef|Johnson North Reef
C74|Đá Gạc Ma|Johnson South Reef|Chigua Jiao;Chigua Dao|赤瓜礁;赤瓜岛|09 43 12|114 16 36|reef|Mabini Reef;Johnson Reef
C75|Đá Tam Trung||||09 50 25|114 16 29|reef|
C76|Đá Nghĩa Hành|Loveless Reef|||09 51 18|114 16 36|reef|
C77|Đá Sơn Hà|Gent Reef|||09 52 54|114 18 12|reef|
C78|Đảo Sinh Tồn|Sin Cowe Island|Jinghong Dao|景宏岛;景宏島|09 53 09|114 19 45|island|
C79|Đá Nhạn Gia||||09 53 54|114 20 36|reef|
C80|Đá Bình Khê|Edmund Reef|||09 54 00|114 23 06|reef|
C81|Đá Ken Nan|McKennan Reef|Ximen Jiao|西门礁;西門礁|09 54 06|114 27 50|reef|Kennan Reef
C82|Đá Ken Nan Tây||||09 53 42|114 25 36|reef|
C83|Đá Văn Nguyên|Jones Reef|Zhangxi Jiao|漳溪礁|09 50 06|114 27 18|reef|
C84|Đá Phúc Sỹ|Higgens Reef|||09 47 53|114 24 03|reef|Đá Hi Ghen
C85|Đá Len Đao|Lansdowne Reef|Qiong Jiao|琼礁;瓊礁|09 46 44|114 22 16|reef|
C86|Đá Trà Khúc||||09 41 30|114 21 18|reef|
C87|Đá Ninh Hòa||||09 51 03|114 29 23|reef|
C88|Đá Vị Khê|Tetley Reef|||09 52 12|114 30 30|reef|
C89|Đá Bia|Bamford Reef|||09 53 24|114 31 56|reef|
C90|Đá Tư Nghĩa|Hughes Reef|Dongmen Jiao;Dongmen Dao|东门礁;東門礁;东门岛|09 54 49|114 29 44|reef|
C91|Đá Tư Nghĩa Đông||||09 55 06|114 30 54|reef|
C92|Đảo Sinh Tồn Đông|Grierson Reef|Ranqing Shazhou|染青沙洲|09 54 11|114 33 45|islet|Sin Cowe East Island
C93|Đá An Bình|Ross Reef|||09 54 30|114 35 42|reef|
C94|Đá Bình Sơn|Hallet Reef|Anle Jiao|安乐礁;安樂礁|09 56 12|114 31 12|reef|Đá An Lạc
C95|Đá Bãi Khung|Holiday Reef|Changxian Jiao|长线礁;長線礁|09 58 00|114 33 42|reef|Đá ngầm Trường Tuyến
C96|Đá Đức Hòa|Empire Reef|Zhuquan Jiao|主权礁;主權礁|09 58 48|114 35 18|reef|
C97|Đá Ba Đầu|Whitsun Reef|Niue Jiao|牛轭礁;牛軛礁|09 59 18|114 39 00|reef|Julian Felipe Reef
C98|Đá Suối Ngọc|Alicia Annie Reef|Xiane Jiao|仙娥礁|09 22 54|115 26 30|reef|
C99|Đá Vành Khăn|Mischief Reef|Meiji Jiao;Meiji Dao|美济礁;美濟礁;美济岛|09 54 18|115 32 18|reef|Panganiban Reef
C100|Đá Long Điền|Boxall Reef|Niuchelun Jiao|牛车轮礁;牛車輪礁|09 36 08|116 09 53|reef|
C101|Đá Bồ Đề||||09 31 12|116 21 30|reef|
C102|Đá Lát|Ladd Reef|Riji Jiao|日积礁;日積礁|08 40 15|111 40 18|reef|
C103|Đảo Trường Sa|Spratly Island|Nanwei Dao|南威岛;南威島|08 38 48|111 55 06|island|Đảo Trường Sa Lớn;Storm Island
C104|Bãi đá Tây|West Reef|Xi Jiao|西礁|08 51 30|112 13 06|reef|Đá Tây;West London Reef;London West Reef
C105|Đảo Trường Sa Đông|Central Reef|Zhong Jiao|中礁|08 56 06|112 20 54|islet|Central London Reef;London Central Reef
C106|Bãi ngầm Chim Biển|Owen Shoal|Aoyuan Ansha|奥援暗沙;奧援暗沙|08 09 00|111 58 00|shoal|
C107|Bãi ngầm Mỹ Hải|Jubilee Bank|||08 33 00|111 28 00|shoal|
C108|Đá Đông|East Reef|Dong Jiao|东礁;東礁|08 49 42|112 35 48|reef|East London Reef;London East Reef
C109|Đá Châu Viên|Cuarteron Reef|Huayang Jiao;Huayang Dao|华阳礁;華陽礁;华阳岛|08 51 54|112 50 06|reef|Calderon Reef
C110|Bãi đá Thuyền Chài|Barque Canada Reef|Bai Jiao|柏礁|08 11 00|113 18 36|reef|Đá Thuyền Chài;Bãi Thuyền Chài
C111|Đảo Phan Vinh|Pearson Reef|Bisheng Jiao|毕生礁;畢生礁|08 58 37|113 42 26|islet|
C112|Bãi đá Tốc Tan|Alison Reef|Liumen Jiao|六门礁;六門礁|08 48 42|113 59 00|reef|Đá Tốc Tan
C113|Đá Kỳ Vân|Mariveles Reef|Nanhai Jiao|南海礁|07 59 26|113 54 15|reef|Terumbu Mantanani
C114|Đá Núi Le|Cornwallis South Reef|Nanhua Jiao|南华礁;南華礁|08 42 36|114 11 06|reef|
C115|Đá Tiên Nữ|Pigeon Reef|Wumie Jiao|无乜礁;無乜礁|08 51 18|114 39 18|reef|Tennent Reef
C116|Đá Én Ca|Erica Reef|Boji Jiao|簸箕礁|08 06 26|114 07 48|reef|Terumbu Siput
C117|Cụm Thám Hiểm|Investigator Shoal|Yuya Ansha|榆亚暗沙;榆亞暗沙|08 07 06|114 40 00|shoal|Bãi Thám Hiểm
C118|Đá Sâu|||浪口礁|08 07 54|114 34 23|reef|
C119|Đá Gia Hội|||二角礁|08 10 55|114 42 23|reef|
C120|Đá Gia Phú|||线头礁;線頭礁|08 08 05|114 47 45|reef|
C121|Đá Công Đo|Commodore Reef|Siling Jiao|司令礁|08 21 30|115 13 24|reef|Rizal Reef
C122|Bãi ngầm Ngũ Phụng||||08 27 00|115 09 36|shoal|
C123|Đảo An Bang|Amboyna Cay|Anbo Shazhou|安波沙洲|07 53 36|112 55 11|islet|
C124|Đá Suối Cát|Dallas Reef|Guangxing Jiao|光星礁|07 37 21|113 48 04|reef|Terumbu Laya
C125|Đá Kiệu Ngựa|Ardasier Reef|||07 37 42|113 56 06|reef|Terumbu Ubi
C126|Đá Hoa Lau|Swallow Reef|Danwan Jiao|弹丸礁;彈丸礁|07 22 30|113 49 40|reef|Layang-Layang;Pulau Layang-Layang
C127|Bãi cạn Kiệu Ngựa|Ardasier Bank|Andu Tan|安渡滩;安渡灘|07 44 18|114 15 54|shoal|
C128|Đá Vĩnh Tường||||07 11 00|114 49 00|reef|
C129|Bãi ngầm Nguyệt Xương|Dhaulle Shoal|Xiaoyao Ansha|逍遥暗沙|09 32 00|112 25 00|shoal|
C130|Đá Vĩnh Hợp||||11 04 53|117 00 27|reef|
C131|Đá Đồng Thanh||||11 54 54|116 47 04|reef|
C132|Đá Sác Lốt|Royal Charlotte Reef|Huanglu Jiao|皇路礁|06 56 30|113 34 30|reef|
x|Bãi Cái Mép|Bombay Shoal|Pengbo Ansha|蓬勃暗沙|09 27 27|116 55 36|reef|
x|Bãi Đồi Mồi|Royal Captain Shoal|Jianzhang Jiao|舰长礁;艦長礁|09 02 44|116 39 48|reef|
x|Bãi Cỏ Mây|Second Thomas Shoal|Renai Jiao|仁爱礁;仁愛礁|09 44 57|115 51 47|reef|Ayungin Shoal;Ayungin
x|Bãi Suối Ngà|First Thomas Shoal|Xinyi Jiao|信义礁;信義礁|09 19 42|115 55 53|reef|
x|Bãi Sa Bin|Sabina Shoal|Xianbin Jiao|仙宾礁;仙賓礁|09 45 30|116 29 27|reef|Escoda Shoal
x|Bãi Trăng Khuyết|Half Moon Shoal|Banyue Jiao|半月礁|08 54 16|116 16 30|reef|Hasa-Hasa Shoal
x|Bãi Cỏ Rong|Reed Tablemount|Liyue Tan|礼乐滩;禮樂灘|11 21 58|116 46 05|shoal|Reed Bank;Recto Bank
"""
THEM_LUC_DIA = """
x|Bãi Tư Chính|Vanguard Bank|Wanan Tan|万安滩;萬安灘|07 29 26|109 44 34|shoal|
x|Bãi Phúc Nguyên|Prince Consort Bank|Xiwei Tan|西卫滩;西衛灘|07 53 48|109 58 29|shoal|
x|Bãi Phúc Tần|Prince of Wales Bank|Guangya Tan|广雅滩;廣雅灘|08 07 49|110 31 24|shoal|
x|Bãi Huyền Trân|Alexandra Bank|Renjun Tan|人骏滩;人駿灘|08 01 17|110 36 42|shoal|
x|Bãi Quế Đường|Grainger Bank|Lizhun Tan|李准滩;李準灘|07 48 19|110 28 33|shoal|
x|Bãi Vũng Mây|Rifleman Bank|Nanwei Tan|南薇滩;南薇灘|07 46 10|111 39 02|shoal|
"""


def dms(s):
    d, m, x = map(float, s.split())
    return d + m / 60 + x / 3600


def vn2000_to_wgs84(lat, lon):
    """Dịch gốc toạ độ theo tham số quốc gia. Bỏ qua góc xoay và tỷ lệ vì chỉ lệch khoảng một mét."""
    a, e2 = 6378137.0, 0.00669437999014
    la, lo = math.radians(lat), math.radians(lon)
    n = a / math.sqrt(1 - e2 * math.sin(la) ** 2)
    x = n * math.cos(la) * math.cos(lo) - 191.90441429
    y = n * math.cos(la) * math.sin(lo) - 39.30318279
    z = n * (1 - e2) * math.sin(la) - 111.45032835
    p = math.hypot(x, y)
    la = math.atan2(z, p * (1 - e2))
    for _ in range(5):
        n = a / math.sqrt(1 - e2 * math.sin(la) ** 2)
        la = math.atan2(z + e2 * n * math.sin(la), p)
    return math.degrees(la), math.degrees(math.atan2(y, x))


def split(s):
    return [x.strip() for x in s.split(";") if x.strip()]


def feature(zone, line, **extra):
    ref, vi, en, pinyin, han, lat, lon, place, aliases = line.split("|")
    lat, lon = dms(lat), dms(lon)
    if ref != "x":
        lat, lon = vn2000_to_wgs84(lat, lon)
        extra["tt33"] = ref
    return dict(zone=zone, vi=vi, en=en, pinyin=split(pinyin), han=split(han), lat=round(lat, 6), lon=round(lon, 6),
                place=place, aliases=split(aliases), **extra)


feats = [
    feature("hoang_sa", "B50|Quần đảo Hoàng Sa|Paracel Islands|Xisha Qundao;Xisha Islands|西沙群岛;西沙群島|16 28 00|112 13 30|archipelago|Hoàng Sa;Paracel",
            label="Quần đảo Hoàng Sa (Việt Nam)", wikidata="Q274388"),
    feature("truong_sa", "C133|Quần đảo Trường Sa|Spratly Islands|Nansha Qundao;Nansha Islands|南沙群岛;南沙群島|08 48 30|114 00 18|archipelago|Trường Sa;Spratly;Spratlys;Kalayaan",
            label="Quần đảo Trường Sa (Việt Nam)", wikidata="Q215664"),
]
feats += [feature("hoang_sa", x) for x in HOANG_SA.strip().splitlines()]
feats += [feature("truong_sa", x) for x in TRUONG_SA.strip().splitlines()]
# Các bãi này thuộc thềm lục địa phía nam, không thuộc quần đảo Trường Sa. Chúng chỉ dùng chung đa giác xử lý.
feats += [feature("truong_sa", x, shelf=True) for x in THEM_LUC_DIA.strip().splitlines()]
seas = [dict(vi="Biển Đông", en="East Sea", pinyin=["Nan Hai","Nanhai"], han=["南海","南中国海","南中國海","中國南海","中国南海"], aliases=["South China Sea","East Vietnam Sea","West Philippine Sea"], lat=14.0, lon=113.5),
 dict(vi="Vịnh Bắc Bộ", en="Gulf of Tonkin", pinyin=["Beibu Wan","Beibu Gulf"], han=["北部湾","北部灣","东京湾"], aliases=["Tonkin Gulf"], lat=20.0, lon=107.8)]

root = pathlib.Path(__file__).parents[1]
(root / "src/osmvn/data/places.json").write_text(
    json.dumps(dict(features=feats, seas=seas), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

rows = ["# Danh sách đảo, đá, bãi", "",
        "Tên và số thứ tự lấy từ danh mục địa danh kèm [Thông tư 33/2024/TT-BTNMT](https://mae.gov.vn/van-ban-phap-luat-514.htm): "
        "mục B là quần đảo Hoàng Sa, mục C là quần đảo Trường Sa. Dấu – ở cột đầu nghĩa là thực thể không có trong hai mục này, "
        "tên lấy từ [nguồn khác](quy-tac-du-lieu.md#nguồn-tên-và-toạ-độ).", "",
        "Toạ độ là vị trí đặt nhãn trong hệ WGS84, đã chuyển từ VN-2000. Cột tên quốc tế để trống khi chưa tìm được tên "
        "phổ biến, hoặc khi tên đang dùng chỉ là phiên âm tiếng Trung.", "",
        "File này được sinh từ `tools/build_data.py`, đừng sửa trực tiếp.", ""]
for title, intro, sel in (
        ("Quần đảo Hoàng Sa", "Đặc khu Hoàng Sa, thành phố Đà Nẵng.", [f for f in feats if f["zone"] == "hoang_sa"]),
        ("Quần đảo Trường Sa", "Đặc khu Trường Sa, tỉnh Khánh Hòa.", [f for f in feats if f["zone"] == "truong_sa" and "shelf" not in f]),
        ("Thềm lục địa phía nam", "Các bãi ngầm này nằm trên thềm lục địa Việt Nam và **không thuộc** quần đảo Trường Sa.", [f for f in feats if "shelf" in f])):
    rows += [f"## {title} ({len(sel)})", "", intro, "", "| Số TT | Tên Việt Nam | Tên quốc tế | Vĩ độ | Kinh độ |", "|---|---|---|---:|---:|"]
    rows += [f"| {f.get('tt33', '–')} | {f['vi']} | {f['en']} | {f['lat']:.4f} | {f['lon']:.4f} |" for f in sel] + [""]
(root / "docs/danh-sach-dao.md").write_text("\n".join(rows), encoding="utf-8")
print(len(feats), "thực thể")
