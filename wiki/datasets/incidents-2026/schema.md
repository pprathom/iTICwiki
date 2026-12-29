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
