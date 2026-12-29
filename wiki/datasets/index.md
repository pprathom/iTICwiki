---
page_type: "dataset_index"
pillar: "datasets"
generated: false
updated: "2026-12-29"
---

# ชุดข้อมูลและผลวิเคราะห์

หน้านี้รวมชุดข้อมูลทุกชุดที่วิกินี้ดูแล — แต่ละชุดมีที่มาและนิยามต่างกัน **ห้ามนำตัวเลขข้ามชุดมาบวกหรือเทียบตรง ๆ**

## ชุดข้อมูลรายงานเหตุการณ์จราจร iTIC ปี 2569 (`event2026.csv`)

ชุดข้อมูลรายงานเหตุการณ์ (อุบัติเหตุ รถเสีย น้ำท่วม ฝนตก เพลิงไหม้ งานก่อสร้าง ประกาศ ฯลฯ) จากระบบ iTIC — หน้าภายในโฟลเดอร์นี้สร้างอัตโนมัติจาก `scripts/build_wiki.py`

| หน้า | เนื้อหา |
| --- | --- |
| [incidents-2026/index.md](incidents-2026/index.md) | หน้าหลักของชุดข้อมูล — สรุปตัวเลขและสารบัญทุกหน้า |
| [incidents-2026/overview.md](incidents-2026/overview.md) | ภาพรวม ตัวเลขสำคัญ แนวโน้ม ภูมิภาค ผู้รายงาน คุณภาพข้อมูล ข้อควรระวัง |
| [incidents-2026/schema.md](incidents-2026/schema.md) | นิยามทุกคอลัมน์ รหัสประเภท กฎทำความสะอาด ข้อจำกัด |
| [incidents-2026/hotspots.md](incidents-2026/hotspots.md) | สถานที่/เส้นทางที่ถูกรายงานบ่อยที่สุด |
| [incidents-2026/queries.md](incidents-2026/queries.md) | ตัวอย่าง DuckDB SQL และ pandas |
| [incidents-2026/types/index.md](incidents-2026/types/index.md) | รายประเภทเหตุการณ์ |
| [incidents-2026/provinces/index.md](incidents-2026/provinces/index.md) | รายจังหวัด |
| [incidents-2026/months/index.md](incidents-2026/months/index.md) | รายเดือน |

## ชุดข้อมูล Accidents API (ผลวิเคราะห์จุดเสี่ยง)

| หน้า | เนื้อหา |
| --- | --- |
| [accidents-api/blackspots.md](accidents-api/blackspots.md) | จัดอันดับจุดเสี่ยงจาก iTIC Accidents API (คนละชุดข้อมูลกับรายงานเหตุการณ์) |
| [../knowledge/accidents-api.md](../knowledge/accidents-api.md) | คู่มือ iTIC Accidents API |

## ไฟล์ข้อมูลเชิงเครื่อง

- `derived/incidents_clean.parquet` — ตารางหลักของชุดรายงานเหตุการณ์ (1 แถว/1 `eid`)
- `derived/incidents_clean.csv.gz` — สำเนา CSV แบบ gzip
- `derived/stats.json` — ค่าสรุปทั้งหมดที่ใช้สร้างวิกิ
- [../sources.md](../sources.md) — ที่มา SHA-256 และไฟล์ derived
- [../log.md](../log.md) — ประวัติการ build/แก้ไข

- [หน้าแรกของวิกิ](../index.md)
