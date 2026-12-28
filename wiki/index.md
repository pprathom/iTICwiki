---
page_type: "index"
generated: true
updated: "2026-12-29"
records: 68012
---

# iTIC Traffic Incident Wiki — สารบัญ (Index)

> **สรุปสั้น:** วิกิสำหรับ LLM/มนุษย์ สรุปข้อมูลเหตุการณ์จราจร iTIC ปี 2026 (ม.ค.–พ.ย.) จาก `data/incidents/event2026.csv` — 72,501 แถวดิบ → **68,012** รายงานไม่ซ้ำ, 18 ประเภท, 77 จังหวัด, 172 ผู้รายงาน

## เริ่มอ่านตรงนี้

| หน้า | เนื้อหา |
| --- | --- |
| [overview.md](overview.md) | ภาพรวม ตัวเลขสำคัญ แนวโน้ม ภูมิภาค ผู้รายงาน คุณภาพข้อมูล และข้อควรระวัง |
| [schema.md](schema.md) | นิยามทุกคอลัมน์ รหัสประเภททั้ง 18 รหัส กฎทำความสะอาด ข้อจำกัด |
| [hotspots.md](hotspots.md) | 60 สถานที่/เส้นทางที่ถูกรายงานบ่อยที่สุด |
| [queries.md](queries.md) | ตัวอย่าง DuckDB SQL และ pandas สำหรับดึงข้อมูลเอง |
| [sources.md](sources.md) | ที่มาไฟล์ SHA-256 และไฟล์ derived ทั้งหมด |
| [log.md](log.md) | บันทึกการ build/แก้ไขวิกิ |

## ประเภทเหตุการณ์ (Incident types)

| รหัส | ประเภท | จำนวน | สัดส่วน |
| --- | --- | --- | --- |
| 3 | [อุบัติเหตุ (Traffic accident)](types/accident.md) | 39,874 | 58.6% |
| 6 | [น้ำท่วม (Flooding)](types/flooding.md) | 10,482 | 15.4% |
| 15 | [เพลิงไหม้ (Fire / short circuit)](types/fire.md) | 7,290 | 10.7% |
| 1 | [รถเสีย (Vehicle breakdown)](types/vehicle-breakdown.md) | 4,086 | 6.0% |
| 10 | [รถติด (Traffic congestion)](types/congestion.md) | 1,888 | 2.8% |
| 20 | [เหตุสั่นสะเทือน (Vibration / earthquake alert)](types/vibration.md) | 1,309 | 1.9% |
| 5 | [ฝนตก (Rain / heavy rain)](types/heavy-rain.md) | 1,297 | 1.9% |
| 12 | [ระวังเหตุ/สิ่งกีดขวาง (Hazard warning)](types/hazard-warning.md) | 954 | 1.4% |
| 8 | [ประกาศ/กิจกรรม (Announcement / advisory)](types/announcement.md) | 468 | 0.7% |
| 18 | [เบี่ยงจราจร (Traffic diversion)](types/traffic-diversion.md) | 82 | 0.1% |
| 13 | [งานพิธี/กิจกรรม (Ceremony / event)](types/ceremony-event.md) | 72 | 0.1% |
| 19 | [ถนนปิด (Road closure)](types/road-closure.md) | 72 | 0.1% |
| 7 | [การชุมนุม (Assembly / protest)](types/assembly.md) | 43 | 0.1% |
| 9 | [ด่านตรวจ (Checkpoint)](types/checkpoint.md) | 39 | 0.1% |
| 2 | [ก่อสร้าง (Road construction)](types/road-construction.md) | 25 | 0.0% |
| 16 | [ร้องเรียน (Complaint)](types/complaint.md) | 16 | 0.0% |
| 11 | [จิปาถะ (Miscellaneous)](types/misc.md) | 10 | 0.0% |
| 14 | [ลดราคา (Promotion / sale)](types/promotion.md) | 5 | 0.0% |

→ [หน้าสรุปทุกประเภท](types/index.md)

## จังหวัด (Provinces)

มีหน้าแยกครบทั้ง 77 จังหวัด + กลุ่มไม่ทราบพื้นที่ — ดูตารางทั้งหมดที่ [provinces/index.md](provinces/index.md)

10 จังหวัดแรก: [กรุงเทพมหานคร (29,870)](provinces/bangkok.md), [สมุทรปราการ (5,315)](provinces/samut-prakan.md), [ระยอง (3,048)](provinces/rayong.md), [ปทุมธานี (1,998)](provinces/pathum-thani.md), [ปราจีนบุรี (1,801)](provinces/prachin-buri.md), [นนทบุรี (1,732)](provinces/nonthaburi.md), [สมุทรสาคร (1,483)](provinces/samut-sakhon.md), [สงขลา (1,376)](provinces/songkhla.md), [เชียงใหม่ (1,345)](provinces/chiang-mai.md), [ฉะเชิงเทรา (1,329)](provinces/chachoengsao.md)


## เดือน (Months)

[มกราคม 2569](months/2026-01.md) | [กุมภาพันธ์ 2569](months/2026-02.md) | [มีนาคม 2569](months/2026-03.md) | [เมษายน 2569](months/2026-04.md) | [พฤษภาคม 2569](months/2026-05.md) | [มิถุนายน 2569](months/2026-06.md) | [กรกฎาคม 2569](months/2026-07.md) | [สิงหาคม 2569](months/2026-08.md) | [กันยายน 2569](months/2026-09.md) | [ตุลาคม 2569](months/2026-10.md) | [พฤศจิกายน 2569](months/2026-11.md)


→ [หน้าสรุปทุกเดือน](months/index.md)


## ข้อมูลเชิงเครื่อง (Machine-readable)

- `derived/incidents_clean.parquet` — ตารางหลัก (68,012 แถว, 1 แถว/1 eid) พร้อมคอลัมน์คำนวณ
- `derived/incidents_clean.csv.gz` — สำเนา CSV แบบ gzip
- `derived/stats.json` — ค่าสรุปทั้งหมด (ใช้สร้างวิกิ)
- `scripts/build_wiki.py` — สคริปต์สร้างวิกิและ derived ทั้งหมด
- `ui/index.html` — UI อ่านวิกิ + กราฟความรู้แบบ Obsidian (เปิดได้ทันทีในเบราว์เซอร์)
- `llms.txt` — จุดเริ่มต้นสำหรับ LLM (llmstxt.org)
- `AGENTS.md` — กติกาการดูแลวิกิสำหรับ AI agent


## แผนผังโฟลเดอร์

```text
data/incidents/event2026.csv        # raw (symlink, ห้ามแก้)
scripts/build_wiki.py               # ETL + generator
scripts/data/thailand_provinces.geojson
derived/                            # parquet, csv.gz, stats.json, README.md
wiki/index.md                       # หน้าปัจจุบัน
wiki/overview.md, schema.md, hotspots.md, queries.md, sources.md, log.md
wiki/types/      index.md + 18 หน้า
wiki/provinces/  index.md + 77 จังหวัด + unknown
wiki/months/     index.md + 11 เดือน
```

## ความรู้และแหล่งข้อมูล

- [แหล่งข้อมูล API และองค์กร](knowledge/index.md)

## หน้าเรื่อง

- [หน้าเรื่องทั้งหมด](topics/index.md)
