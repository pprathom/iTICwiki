---
page_type: "schema"
pillar: "datasets"
generated: true
updated: "2026-12-30"
reviewer: "ทีม iTIC Wiki"
---

# Schema — โครงสร้างข้อมูลและนิยาม

> **สรุปสั้น:** ไฟล์ต้นทาง `data/incidents/event2026.csv` เป็น CSV (UTF-8 with BOM) 11 คอลัมน์; ไฟล์ที่ทำความสะอาดแล้ว `derived/incidents_clean.parquet` เพิ่มคอลัมน์ที่คำนวณไว้ (จังหวัด ภูมิภาค เวลา hotspot ฯลฯ)

## 1) ฟิลด์ในไฟล์ต้นทาง (`event2026.csv`)

| คอลัมน์ | ชนิด | ความหมาย | หมายเหตุ |
| --- | --- | --- | --- |
| `eid` | integer | รหัสเหตุการณ์/รายงาน | ไม่ซ้ำทุกแถวโดยสมบูรณ์ — มีแถวซ้ำและ eid ซ้ำ (ดู overview) |
| `title` | string (ไทย) | หัวเรื่องสั้นของเหตุการณ์ | มักขึ้นต้นด้วยประเภท เช่น 'อุบัติเหตุ ...', 'น้ำท่วม ...' |
| `title_en` | string (อังกฤษ) | หัวเรื่องภาษาอังกฤษ | หายไป 789 รายการ |
| `description` | string (ไทย) | รายละเอียดเหตุการณ์ (หลายบรรทัดได้) | หายไป 3 รายการ |
| `description_en` | string (อังกฤษ) | รายละเอียดภาษาอังกฤษ | หายไป 8,040 รายการ |
| `latitude` | float | ละติจูด (WGS84) | มี 0,0 และค่านอกประเทศไทยบางรายการ |
| `longitude` | float | ลองจิจูด (WGS84) |  |
| `type` | integer | รหัสประเภทเหตุการณ์ (1–20 เฉพาะที่มีในข้อมูล) | ดูตารางรหัสด้านล่าง |
| `start` | datetime `YYYY-MM-DD HH:MM:SS` | วันเวลาที่เริ่ม/รายงานเหตุการณ์ | ใช้เป็นแกนเวลาหลัก |
| `stop` | datetime | วันเวลาที่ระบบปิดรายการ (ไม่ใช่เวลาสิ้นสุดจริงเสมอไป) | ส่วนใหญ่ = start + 60 นาที (ค่าเริ่มต้นระบบ) |
| `contributor` | string | บัญชีผู้ส่งรายงาน | มีทั้งบัญชีเจ้าหน้าที่ หน่วยงาน และประชาชน |

## 2) คอลัมน์ที่เพิ่มใน `derived/incidents_clean.parquet`

หนึ่งแถวต่อหนึ่ง `eid` (dedupe: เก็บแถวที่มีข้อมูลครบที่สุดถ้าซ้ำ) เรียงตาม `start`

| คอลัมน์ | ชนิด | ที่มา/นิยาม |
| --- | --- | --- |
| คอลัมน์ต้นทางทั้งหมด 11 ตัว | — | คงค่าเดิม (ยกเว้น `start`/`stop` เป็น timestamp) |
| `type_th`, `type_en`, `type_slug` | string | ชื่อประเภทไทย/อังกฤษ/สลักจากรหัส `type` (ดูตารางรหัส) |
| `duration_min` | float | `(stop - start)` เป็นนาที; ระวังค่าเริ่มต้น 60 นาที |
| `duration_known_min` | float | ระยะเวลาเฉพาะรายการที่ระบุเวลาสิ้นสุด; ว่าง = ไม่ทราบ |
| `stop_is_default` | boolean | true เมื่อ `duration_min == 60` (น่าสงสัยว่าเป็นค่าเริ่มต้นระบบ) |
| `is_update` | boolean | true เมื่อหัวเรื่องมีคำว่า 'คืบหน้า' / 'อัพเดท' / 'อัปเดต' |
| `passability` | string | เฉพาะ `type = 6` (น้ำท่วม): 'ผ่านได้' \| 'ผ่านไม่ได้' \| 'ไม่ระบุ'; ประเภทอื่นเป็นค่าว่าง |
| `geo_valid` | boolean | true เมื่อพิกัดอยู่ในกรอบประเทศไทย (lat 5.5–20.5, lon 97–106) |
| `province_en`, `province_th`, `province_slug`, `region_th` | string | จังหวัด/ภูมิภาคจาก spatial join กับ GeoJSON (within → nearest ≤ 3 กม. → ค้นชื่อจังหวัดในข้อความ); ถ้าไม่ได้ = 'Unknown'/'ไม่ทราบพื้นที่' |
| `start_date` | string `YYYY-MM-DD` | วันที่ของ `start` |
| `month` | string `YYYY-MM` | เดือนของ `start` (สำหรับ group by) |
| `hour` | integer 0–23 | ชั่วโมงของ `start` |
| `weekday_num`, `weekday_th` | integer 0–6 (จันทร์=0), string | วันในสัปดาห์ของ `start` |
| `title_place` | string | ข้อความสถานที่ที่ตัดคำนำหน้าประเภทออกจาก `title` |
| `hotspot` | string | `title_place` ที่ปรับมาตรฐาน: ตัดขาเข้า/ขาออก, ตัดวงเล็บชื่ออื่น, ยุบเลขทางหลวงเป็น 'ทางหลวง N'; ค่าว่าง = ไม่ระบุสถานที่ |

## 3) รหัสประเภทเหตุการณ์ (`type`)

ชื่อประเภทในวิกิอนุมานจากคำนำหน้าหัวเรื่อง ส่วนรหัสทางการ 1–15 ดูตารางด้านล่าง (16, 18, 19, 20 ไม่อยู่ในไฟล์รหัส) — ตรวจสอบตัวอย่างได้ในหน้าแต่ละประเภท

| รหัส | ประเภท | English | จำนวน | สัดส่วน |
| --- | --- | --- | --- | --- |
| 1 | [รถเสีย](types/vehicle-breakdown.md) | Vehicle breakdown | 4,086 | 6.0% |
| 2 | [ก่อสร้าง](types/road-construction.md) | Road construction | 25 | 0.0% |
| 3 | [อุบัติเหตุ](types/accident.md) | Traffic accident | 39,874 | 58.6% |
| 5 | [ฝนตก](types/heavy-rain.md) | Rain / heavy rain | 1,297 | 1.9% |
| 6 | [น้ำท่วม](types/flooding.md) | Flooding | 10,482 | 15.4% |
| 7 | [การชุมนุม](types/assembly.md) | Assembly / protest | 43 | 0.1% |
| 8 | [ประกาศ/กิจกรรม](types/announcement.md) | Announcement / advisory | 468 | 0.7% |
| 9 | [ด่านตรวจ](types/checkpoint.md) | Checkpoint | 39 | 0.1% |
| 10 | [รถติด](types/congestion.md) | Traffic congestion | 1,888 | 2.8% |
| 11 | [จิปาถะ](types/misc.md) | Miscellaneous | 10 | 0.0% |
| 12 | [ระวังเหตุ/สิ่งกีดขวาง](types/hazard-warning.md) | Hazard warning | 954 | 1.4% |
| 13 | [งานพิธี/กิจกรรม](types/ceremony-event.md) | Ceremony / event | 72 | 0.1% |
| 14 | [ลดราคา](types/promotion.md) | Promotion / sale | 5 | 0.0% |
| 15 | [เพลิงไหม้](types/fire.md) | Fire / short circuit | 7,290 | 10.7% |
| 16 | [ร้องเรียน](types/complaint.md) | Complaint | 16 | 0.0% |
| 18 | [เบี่ยงจราจร](types/traffic-diversion.md) | Traffic diversion | 82 | 0.1% |
| 19 | [ถนนปิด](types/road-closure.md) | Road closure | 72 | 0.1% |
| 20 | [เหตุสั่นสะเทือน](types/vibration.md) | Vibration / earthquake alert | 1,309 | 1.9% |

## 4) กฎการทำความสะอาด (ลำดับที่สคริปต์ทำ)

1. อ่าน CSV แบบ `utf-8-sig`: ได้ 72,501 แถว
2. ลบแถวซ้ำทุกคอลัมน์: เหลือ 68,024 แถว (ลบ 4,477)
3. จัดกลุ่มด้วย `eid` และเก็บแถวที่จำนวนฟิลด์ไม่ว่างมากที่สุด (ถ้าเท่ากันเลือก `description_en` ยาวกว่า): ได้ 68,012 แถว (มี 12 eid ที่ข้อมูลต่างกัน)
4. แปลง `start`/`stop` เป็น datetime, คำนวณ `duration_min`, `stop_is_default`, `is_update`, `passability`
5. จับคู่จังหวัดจากพิกัดด้วย GeoJSON (`scripts/data/thailand_provinces.geojson`, ที่มา apisit/thailand.json)
6. สร้าง `month`, `hour`, `weekday_th`, `title_place`, `hotspot`


## 5) รหัส geocode (จังหวัด/อำเภอ/ตำบล)

ตารางอ้างอิงรหัสพื้นที่ไทยเก็บที่ `scripts/data/geocodes/` (`provinces.csv` + `areas.csv`) build ออกมาเป็น `derived/geocodes.parquet` และ `derived/geocodes.csv.gz` — ตารางยาว 1 แถว/1 รหัส คอลัมน์: `level`, `code`, `name_th`, `name_en`, `parent_code`, `province_code`, `province_name`, `district_code`

| level | จำนวน | รูปแบบ `code` | `parent_code` |
| --- | --- | --- | --- |
| `province` | 77 | 2 หลัก (เช่น `10` = กรุงเทพมหานคร) | — |
| `district` | 928 | 4 หลัก = รหัสจังหวัด + 2 หลัก (เช่น `1001` = พระนคร) | รหัสจังหวัด |
| `subdistrict` | 7,436 | 6 หลัก = รหัสอำเภอ + 2 หลัก (เช่น `100101` = พระบรมมหาราชวัง) | รหัสอำเภอ |

- ใช้ join กับชุดข้อมูลอื่นที่มีรหัสพื้นที่ หรือผูกกับ records ด้วยชื่อจังหวัด เช่น `... FROM derived/incidents_clean.parquet i JOIN derived/geocodes.parquet g ON g.level = 'province' AND g.name_th = i.province_th` (ดูตัวอย่างใน [queries.md](queries.md))
- ชุดข้อมูลรายงานเหตุการณ์ 2569 **ไม่มีฟิลด์อำเภอ/ตำบล** — จึงผูกกับ records ได้เฉพาะระดับจังหวัด (ด้วยชื่อ ไม่ใช่รหัส) ส่วนการกำหนดจังหวัดของ records มาจากพิกัดตามข้อ 4
- ต้นทาง `scripts/data/geocodes/*.csv` เป็นตารางรหัส/ชื่อทางการ (ไม่มี PII) — สคริปต์ตรวจสอบความครบ 77 จังหวัด, ความตรงกับ `PROVINCE_META` และกฎ prefix ของรหัสทุกครั้งตอน build


### ตารางรหัสจังหวัด (77 จังหวัด)

เรียงตาม `province_code` — คอลัมน์จังหวัดลิงก์ไปหน้าจังหวัดนั้น และแสดงจำนวนรายงานหลัง dedupe ในชุดรายงานเหตุการณ์ 2569

| รหัส (`province_code`) | จังหวัด | English | ภาค | รายงาน (records) |
| --- | --- | --- | --- | --- |
| `10` | [กรุงเทพมหานคร](provinces/bangkok.md) | Bangkok | ภาคกลาง | 29,870 |
| `11` | [สมุทรปราการ](provinces/samut-prakan.md) | Samut Prakan | ภาคกลาง | 5,315 |
| `12` | [นนทบุรี](provinces/nonthaburi.md) | Nonthaburi | ภาคกลาง | 1,732 |
| `13` | [ปทุมธานี](provinces/pathum-thani.md) | Pathum Thani | ภาคกลาง | 1,998 |
| `14` | [พระนครศรีอยุธยา](provinces/phra-nakhon-si-ayutthaya.md) | Phra Nakhon Si Ayutthaya | ภาคกลาง | 731 |
| `15` | [อ่างทอง](provinces/ang-thong.md) | Ang Thong | ภาคกลาง | 254 |
| `16` | [ลพบุรี](provinces/lop-buri.md) | Lopburi | ภาคกลาง | 311 |
| `17` | [สิงห์บุรี](provinces/sing-buri.md) | Sing Buri | ภาคกลาง | 55 |
| `18` | [ชัยนาท](provinces/chai-nat.md) | Chai Nat | ภาคกลาง | 112 |
| `19` | [สระบุรี](provinces/saraburi.md) | Saraburi | ภาคกลาง | 744 |
| `20` | [ชลบุรี](provinces/chon-buri.md) | Chon Buri | ภาคตะวันออก | 1,067 |
| `21` | [ระยอง](provinces/rayong.md) | Rayong | ภาคตะวันออก | 3,048 |
| `22` | [จันทบุรี](provinces/chanthaburi.md) | Chanthaburi | ภาคตะวันออก | 388 |
| `23` | [ตราด](provinces/trat.md) | Trat | ภาคตะวันออก | 182 |
| `24` | [ฉะเชิงเทรา](provinces/chachoengsao.md) | Chachoengsao | ภาคตะวันออก | 1,329 |
| `25` | [ปราจีนบุรี](provinces/prachin-buri.md) | Prachin Buri | ภาคตะวันออก | 1,801 |
| `26` | [นครนายก](provinces/nakhon-nayok.md) | Nakhon Nayok | ภาคกลาง | 406 |
| `27` | [สระแก้ว](provinces/sa-kaeo.md) | Sa Kaeo | ภาคตะวันออก | 249 |
| `30` | [นครราชสีมา](provinces/nakhon-ratchasima.md) | Nakhon Ratchasima | ภาคตะวันออกเฉียงเหนือ | 586 |
| `31` | [บุรีรัมย์](provinces/buri-ram.md) | Buri Ram | ภาคตะวันออกเฉียงเหนือ | 35 |
| `32` | [สุรินทร์](provinces/surin.md) | Surin | ภาคตะวันออกเฉียงเหนือ | 185 |
| `33` | [ศรีสะเกษ](provinces/si-sa-ket.md) | Si Sa Ket | ภาคตะวันออกเฉียงเหนือ | 151 |
| `34` | [อุบลราชธานี](provinces/ubon-ratchathani.md) | Ubon Ratchathani | ภาคตะวันออกเฉียงเหนือ | 86 |
| `35` | [ยโสธร](provinces/yasothon.md) | Yasothon | ภาคตะวันออกเฉียงเหนือ | 52 |
| `36` | [ชัยภูมิ](provinces/chaiyaphum.md) | Chaiyaphum | ภาคตะวันออกเฉียงเหนือ | 95 |
| `37` | [อำนาจเจริญ](provinces/amnat-charoen.md) | Amnat Charoen | ภาคตะวันออกเฉียงเหนือ | 27 |
| `38` | [บึงกาฬ](provinces/bueng-kan.md) | Bueng Kan | ภาคตะวันออกเฉียงเหนือ | 35 |
| `39` | [หนองบัวลำภู](provinces/nong-bua-lam-phu.md) | Nong Bua Lam Phu | ภาคตะวันออกเฉียงเหนือ | 111 |
| `40` | [ขอนแก่น](provinces/khon-kaen.md) | Khon Kaen | ภาคตะวันออกเฉียงเหนือ | 486 |
| `41` | [อุดรธานี](provinces/udon-thani.md) | Udon Thani | ภาคตะวันออกเฉียงเหนือ | 674 |
| `42` | [เลย](provinces/loei.md) | Loei | ภาคตะวันออกเฉียงเหนือ | 37 |
| `43` | [หนองคาย](provinces/nong-khai.md) | Nong Khai | ภาคตะวันออกเฉียงเหนือ | 58 |
| `44` | [มหาสารคาม](provinces/maha-sarakham.md) | Maha Sarakham | ภาคตะวันออกเฉียงเหนือ | 287 |
| `45` | [ร้อยเอ็ด](provinces/roi-et.md) | Roi Et | ภาคตะวันออกเฉียงเหนือ | 126 |
| `46` | [กาฬสินธุ์](provinces/kalasin.md) | Kalasin | ภาคตะวันออกเฉียงเหนือ | 25 |
| `47` | [สกลนคร](provinces/sakon-nakhon.md) | Sakon Nakhon | ภาคตะวันออกเฉียงเหนือ | 158 |
| `48` | [นครพนม](provinces/nakhon-phanom.md) | Nakhon Phanom | ภาคตะวันออกเฉียงเหนือ | 97 |
| `49` | [มุกดาหาร](provinces/mukdahan.md) | Mukdahan | ภาคตะวันออกเฉียงเหนือ | 128 |
| `50` | [เชียงใหม่](provinces/chiang-mai.md) | Chiang Mai | ภาคเหนือ | 1,345 |
| `51` | [ลำพูน](provinces/lamphun.md) | Lamphun | ภาคเหนือ | 810 |
| `52` | [ลำปาง](provinces/lampang.md) | Lampang | ภาคเหนือ | 302 |
| `53` | [อุตรดิตถ์](provinces/uttaradit.md) | Uttaradit | ภาคเหนือ | 83 |
| `54` | [แพร่](provinces/phrae.md) | Phrae | ภาคเหนือ | 25 |
| `55` | [น่าน](provinces/nan.md) | Nan | ภาคเหนือ | 83 |
| `56` | [พะเยา](provinces/phayao.md) | Phayao | ภาคเหนือ | 181 |
| `57` | [เชียงราย](provinces/chiang-rai.md) | Chiang Rai | ภาคเหนือ | 574 |
| `58` | [แม่ฮ่องสอน](provinces/mae-hong-son.md) | Mae Hong Son | ภาคเหนือ | 99 |
| `60` | [นครสวรรค์](provinces/nakhon-sawan.md) | Nakhon Sawan | ภาคเหนือ | 706 |
| `61` | [อุทัยธานี](provinces/uthai-thani.md) | Uthai Thani | ภาคเหนือ | 142 |
| `62` | [กำแพงเพชร](provinces/kamphaeng-phet.md) | Kamphaeng Phet | ภาคเหนือ | 193 |
| `63` | [ตาก](provinces/tak.md) | Tak | ภาคเหนือ | 118 |
| `64` | [สุโขทัย](provinces/sukhothai.md) | Sukhothai | ภาคเหนือ | 303 |
| `65` | [พิษณุโลก](provinces/phitsanulok.md) | Phitsanulok | ภาคเหนือ | 892 |
| `66` | [พิจิตร](provinces/phichit.md) | Phichit | ภาคเหนือ | 68 |
| `67` | [เพชรบูรณ์](provinces/phetchabun.md) | Phetchabun | ภาคเหนือ | 319 |
| `70` | [ราชบุรี](provinces/ratchaburi.md) | Ratchaburi | ภาคตะวันตก | 444 |
| `71` | [กาญจนบุรี](provinces/kanchanaburi.md) | Kanchanaburi | ภาคตะวันตก | 1,285 |
| `72` | [สุพรรณบุรี](provinces/suphan-buri.md) | Suphan Buri | ภาคตะวันตก | 658 |
| `73` | [นครปฐม](provinces/nakhon-pathom.md) | Nakhon Pathom | ภาคกลาง | 1,054 |
| `74` | [สมุทรสาคร](provinces/samut-sakhon.md) | Samut Sakhon | ภาคกลาง | 1,483 |
| `75` | [สมุทรสงคราม](provinces/samut-songkhram.md) | Samut Songkhram | ภาคกลาง | 56 |
| `76` | [เพชรบุรี](provinces/phetchaburi.md) | Phetchaburi | ภาคตะวันตก | 136 |
| `77` | [ประจวบคีรีขันธ์](provinces/prachuap-khiri-khan.md) | Prachuap Khiri Khan | ภาคตะวันตก | 519 |
| `80` | [นครศรีธรรมราช](provinces/nakhon-si-thammarat.md) | Nakhon Si Thammarat | ภาคใต้ | 201 |
| `81` | [กระบี่](provinces/krabi.md) | Krabi | ภาคใต้ | 200 |
| `82` | [พังงา](provinces/phangnga.md) | Phangnga | ภาคใต้ | 20 |
| `83` | [ภูเก็ต](provinces/phuket.md) | Phuket | ภาคใต้ | 262 |
| `84` | [สุราษฎร์ธานี](provinces/surat-thani.md) | Surat Thani | ภาคใต้ | 134 |
| `85` | [ระนอง](provinces/ranong.md) | Ranong | ภาคใต้ | 29 |
| `86` | [ชุมพร](provinces/chumphon.md) | Chumphon | ภาคใต้ | 82 |
| `90` | [สงขลา](provinces/songkhla.md) | Songkhla | ภาคใต้ | 1,376 |
| `91` | [สตูล](provinces/satun.md) | Satun | ภาคใต้ | 14 |
| `92` | [ตรัง](provinces/trang.md) | Trang | ภาคใต้ | 38 |
| `93` | [พัทลุง](provinces/phatthalung.md) | Phatthalung | ภาคใต้ | 77 |
| `94` | [ปัตตานี](provinces/pattani.md) | Pattani | ภาคใต้ | 64 |
| `95` | [ยะลา](provinces/yala.md) | Yala | ภาคใต้ | 126 |
| `96` | [นราธิวาส](provinces/narathiwat.md) | Narathiwat | ภาคใต้ | 357 |

## 6) ข้อจำกัดสำคัญ

- ข้อจำกัดและคุณภาพข้อมูลฉบับเต็มดูที่ [ภาพรวมชุดข้อมูล](overview.md) — ตัวเลขคือจำนวนรายงานหลัง dedupe ไม่ใช่จำนวนเหตุการณ์จริง และ `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที

- [กลับไปภาพรวมชุดข้อมูล](overview.md) | [คู่มือ Query](queries.md) | [ชุดข้อมูลรายงานเหตุการณ์ 2569](index.md) | [หน้าแรกของวิกิ](../../index.md)


## รหัสเหตุการณ์ทางการ

ที่มา: [event_code.csv](https://traffic.longdo.com/feed/doc/event_code.csv)

| รหัส | ชื่อ | TIS-2604 | ISO-14819 | ISO-14819 cancel |
| --- | --- | --- | --- | --- |
| 1 | รถเสีย | B03 | B11 | B97 |
| 2 | ก่อสร้าง | E03 | E11 | E98 |
| 3 | อุบัติเหตุ | B01 | B01 | B98 |
| 5 | ฝนตก | H02 | H07 | H99 |
| 6 | น้ำท่วม | F01 | F05 | F97 |
| 7 | การชุมนุม | P13 | P13 | P91 |
| 8 | ประกาศ | Z01 | P01 | P91 |
| 9 | ด่านตรวจ | P16 | P44 | P97 |
| 10 | รถติด | A07 | A50 | A98 |
| 11 | จิปาถะ | Z02 | P01 | P91 |
| 12 | ระวัง | P06 | P15 | P97 |
| 13 | การจัดงาน | P03 | P01 | P91 |
| 14 | ลดราคา | P04 | P36 | P91 |
| 15 | เพลิงไหม้ | F02 | F16 | F97 |

> ผู้ตรวจทาน: ทีม iTIC Wiki · พบข้อมูลผิดหรือลิงก์เสีย? [แจ้งแก้ไขที่ GitHub Issues](https://github.com/pprathom/iTICwiki/issues/new)
