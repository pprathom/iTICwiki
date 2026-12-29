---
page_type: "about"
pillar: "about"
generated: false
updated: "2026-12-29"
---

# วิธีใช้วิกิและการถามคำถาม

## เลือกหน้าให้ตรงกับคำถาม

| ถ้าถามว่า | ไปที่ |
| --- | --- |
| iTIC คืออะไร วิกินี้ใช้อย่างไร คำนี้หมายถึงอะไร | [about/index.md](index.md) |
| มาตรฐาน/วิธี/เครื่องมือ/ระบบ คืออะไร (DRRS, ThaiRAP/iRAP, SUMO, Accidents API, RAIS) | [../knowledge/index.md](../knowledge/index.md) |
| โครงการหรือการนำไปใช้จริงเป็นอย่างไร (เช่น โครงการของ กทม.) | [../topics/index.md](../topics/index.md) |
| ตัวเลข/ตาราง/รายจังหวัด/รายเดือนของชุดข้อมูล | [../datasets/index.md](../datasets/index.md) |

## หน้าเขียนมือกับหน้าสร้างอัตโนมัติ

- **หน้าเขียนมือ** (`generated: false`) — `about/`, `knowledge/`, `topics/`, `datasets/index.md`, `datasets/accidents-api/`, `notes/` แก้ไขได้โดยตรงในไฟล์ Markdown
- **หน้าสร้างอัตโนมัติ** (`generated: true`) — ทุกหน้าภายใต้ `datasets/incidents-2026/` รวมถึง `wiki/index.md`, `wiki/sources.md`, `ui/data.js`, `README.md`, `llms.txt`, `AGENTS.md` ถูกเขียนทับโดย `scripts/build_wiki.py` ห้ามแก้มือ ให้แก้สคริปต์แล้วรัน `python scripts/build_wiki.py`
- ทุกครั้งที่แก้หน้าเขียนมือ ให้เพิ่มบันทึกใน [../log.md](../log.md)

## Workflow: ตอบคำถามจากข้อมูล

1. เปิด [../index.md](../index.md) แล้วเลือกเสาที่ตรงกับคำถาม
2. ตัวเลขสรุป อ่านจากหน้าใน `datasets/incidents-2026/` (overview, types, provinces, months, hotspots) — หน้าพวกนี้คำนวณใหม่ทุกครั้งที่ build
3. ตัวเลขเฉพาะเจาะจง ให้ query `derived/incidents_clean.parquet` โดยตรง (DuckDB/pandas) ตัวอย่างอยู่ใน [../datasets/incidents-2026/queries.md](../datasets/incidents-2026/queries.md) แทนการบวกมือจากตาราง
4. ระบุข้อจำกัดทุกครั้ง:
   - ตัวเลข = **จำนวนรายงาน (records)** หลัง dedupe ด้วย `eid` ไม่ใช่จำนวนเหตุการณ์ไม่ซ้ำเชิงกายภาพ
   - `stop` ส่วนใหญ่เป็น `start` + 60 นาที (ค่าเริ่มต้นระบบ) ห้ามใช้ `duration_min` เป็นระยะเวลาจริง
   - ข้อมูลรายงานเหตุการณ์ครอบคลุม ม.ค.–พ.ย. 2026 และมีอคติจากผู้รายงาน (RVP, DOH Admin ฯลฯ)
   - ตัวเลขจากชุดข้อมูลคนละชุดกัน (เช่น `event2026.csv` กับ Accidents API หรือ HAIMS) ห้ามนำมาบวกกัน

## คำถามที่พบบ่อยและหน้านำทาง

- "ปี 2569 เกิดอุบัติเหตุเท่าไร" → [../datasets/incidents-2026/types/accident.md](../datasets/incidents-2026/types/accident.md) และ [../datasets/incidents-2026/overview.md](../datasets/incidents-2026/overview.md)
- "น้ำท่วมจังหวัดไหนมาก" → [../datasets/incidents-2026/types/flooding.md](../datasets/incidents-2026/types/flooding.md) และ [../datasets/incidents-2026/provinces/index.md](../datasets/incidents-2026/provinces/index.md)
- "DRRS คืออะไร ใช้โค้ดที่ไหน" → [../knowledge/drrs.md](../knowledge/drrs.md)
- "ThaiRAP/ผลประเมินของกรมทางหลวง" → [../knowledge/thairap.md](../knowledge/thairap.md)
- "SUMO/Digital Twin" → [../knowledge/digital-twin-sumo.md](../knowledge/digital-twin-sumo.md)

## การดูแลวิกิ

- กติกาสำหรับ AI agent อยู่ที่ `AGENTS.md` ที่รากโปรเจกต์
- ห้าม commit ข้อมูลดิบ `data/incidents/*.csv` หรือ `derived/` ขึ้น repo สาธารณะ เพราะมีอีเมลผู้รายงาน (PII) และไฟล์ขนาดใหญ่
- อีเมลผู้รายงานในหน้าที่เผยแพร่ถูก mask ด้วย `mask_contributor()`

- [เกี่ยวกับ iTIC Wiki](index.md)
- [หน้าแรกของวิกิ](../index.md)
