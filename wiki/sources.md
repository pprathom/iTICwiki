---
page_type: "sources"
generated: true
updated: "2026-12-30"
reviewer: "ทีม iTIC Wiki"
---

# แหล่งข้อมูลและไฟล์ที่สร้าง (Sources & artifacts)

> **สรุปสั้น:** ข้อมูลดิบคือ `data/incidents/event2026.csv` (ไม่ได้แก้ไข) ไฟล์ที่วิเคราะห์ได้คือ `derived/incidents_clean.parquet` และเอกสารวิกิทั้งหมดสร้างจากสคริปต์ `scripts/build_wiki.py`

## ไฟล์ต้นทาง (raw — ห้ามแก้)

| รายการ | ค่า |
| --- | --- |
| path | `data/incidents/event2026.csv` |
| ขนาดไฟล์ | 54,901,868 bytes |
| SHA-256 | `9ed1417ce7a065315750ef40afb50d16657532d2563ea7a0becf5a034fc0399a` |
| encoding | UTF-8 with BOM (`utf-8-sig`) |
| จำนวนแถว | 72,501 แถว (+ header 1 บรรทัด; ฟิลด์มี multiline) |
| คอลัมน์ | `eid, title, title_en, description, description_en, latitude, longitude, type, start, stop, contributor` |
| ช่วงข้อมูล | 2026-01-01T00:05:00 ถึง 2026-11-30T23:53:00 |
| วันที่ build | 2026-12-30 |

## ไฟล์ที่สร้าง (derived)

| ไฟล์ | ขนาด | SHA-256 (16 ตัวแรก) |
| --- | --- | --- |
| `derived/incidents_clean.parquet` | 13,579,483 bytes | `c245c3fc3d4b768f…` |
| `derived/incidents_clean.csv.gz` | 8,330,376 bytes | `21d58f1ea77293bf…` |
| `derived/stats.json` | 76,650 bytes | `d5e2012c09c3dc2d…` |
| `derived/geocodes.parquet` | 154,269 bytes | `7451cac9fbea8b05…` |
| `derived/geocodes.csv.gz` | 85,051 bytes | `13f1d339cc27d00e…` |

- `derived/incidents_clean.parquet` — ตารางหลัก 68,012 แถว (1 แถว/1 eid) ดู schema ที่ [schema.md](datasets/incidents-2026/schema.md)
- `derived/incidents_clean.csv.gz` — สำเนา CSV แบบ gzip
- `derived/stats.json` — ค่าสรุปทั้งหมดที่ใช้สร้างหน้า wiki
- `derived/geocodes.parquet` / `geocodes.csv.gz` — ตาราง geocode อ้างอิง จังหวัด/อำเภอ/ตำบล (ดูหัวข้อ geocode ใน [schema.md](datasets/incidents-2026/schema.md))


## แหล่งอ้างอิงภายนอก

- ขอบเขตจังหวัดไทย (GeoJSON แบบ simplified 77 จังหวัด): `apisit/thailand.json` → `thailandWithName.json` (คัดลอกไว้ที่ `scripts/data/thailand_provinces.geojson`) ใช้เฉพาะการจับคู่พิกัด→จังหวัด

- รหัส geocode จังหวัด/อำเภอ/ตำบล: `scripts/data/geocodes/provinces.csv` + `areas.csv` (ตารางรหัส/ชื่อทางการ ไม่มี PII) ใช้เป็นตารางอ้างอิง ไม่ได้ผูกกับ records โดยตรง

- ชื่อประเภทเหตุการณ์และ hotspot: อนุมานจากข้อความในชุดข้อมูลเอง ไม่มีแหล่งภายนอก


## วิธีสร้างใหม่

```bash
python scripts/build_wiki.py
# หรือระบุไฟล์อื่น
python scripts/build_wiki.py --input data/incidents/event2026.csv
```

- [ชุดข้อมูลรายงานเหตุการณ์ 2569](datasets/incidents-2026/overview.md) | [ชุดข้อมูลทั้งหมด](datasets/index.md) | [หน้าแรกของวิกิ](index.md) | [log.md](log.md)
