---
page_type: log
generated: false
---

# Build & maintenance log

บันทึกการสร้าง/แก้ไขวิกิ (ใหม่สุดอยู่ท้ายสุด) — generated pages ห้ามแก้มือ ให้แก้ `scripts/build_wiki.py` แล้วรันใหม่

## 2026-12-28 — build wiki
- build signature: 2026-12-28 | sha256:9ed1417ce7a0 | records:68012
- input: `data/incidents/event2026.csv` (sha256 `9ed1417ce7a06531…`, 54,901,868 bytes)
- raw rows: 72,501 → records after dedupe: 68,012 (exact dup 4,477, conflicting eids 12)
- coverage: 2026-01-01T00:05:00 → 2026-11-30T23:53:00; 18 types, 77 provinces (+123 unknown), 172 contributors
- generated: 118 wiki pages + derived/incidents_clean.parquet, derived/stats.json, derived/incidents_clean.csv.gz

## 2026-12-29 — topic: Digital Twin และ SUMO
- เพิ่ม `wiki/topics/digital-twin-sumo.md` สรุปสไลด์ Panel II "SUMO Simulation of Urban Mobility" (ดร. ภาสกร ประถมบุตร, 6th iTIC Forum 2026, 1 ธ.ค. 2569) — Digital Twin, TraCI, พฤติกรรมไทย (sublane), ตัวอย่างงาน, สรุป
- อัปเดต `wiki/topics/index.md`, `wiki/topics/drrs.md`, `wiki/knowledge/drrs-platform.md` (ลิงก์ถึงกัน)

## 2026-12-29 — knowledge: ThaiRAP / กรมทางหลวง (HSMS)
- เพิ่ม `wiki/knowledge/thairap.md` สรุปสไลด์ "Road Risk Score สู่การปรับปรุงโครงสร้างพื้นฐานทางหลวงให้ปลอดภัย" (6th iTIC Forum 2026, 1 ธ.ค. 2569, กรมทางหลวง) — สถิติ HAIMS, Star Rating Phase 1–2, Road Risk Score, กรณีศึกษา กม. 151+500, มาตรการ/งบประมาณ, แผนปี 2570
- ลิงก์จาก `wiki/knowledge/index.md`, `wiki/knowledge/drrs-platform.md`, `wiki/topics/drrs.md`

## 2026-12-29 — knowledge: DRRS platform
- เพิ่ม `wiki/knowledge/drrs-platform.md` (Pipeline 3 โปรเจกต์: ThaiRAP → Lens 1, iTIC_FCD → Lens 2, drrs-platform → Lens 3 + diagnosis + ESG; ค่าคงที่/ฟังก์ชัน/จุดต่างจาก paper)
- อัปเดต `wiki/topics/drrs.md` เพิ่ม section "การนำไปใช้จริง (implementation)" + ยืนยันสูตร FSS จาก PDF หน้า 6
- ลิงก์จาก `wiki/knowledge/index.md`; ต้องรัน `python scripts/build_wiki.py` เพื่อให้ UI/`llms.txt` เห็นหน้าใหม่

## 2026-12-29 — build wiki
- build signature: 2026-12-29 | sha256:9ed1417ce7a0 | records:68012
- input: `data/incidents/event2026.csv` (sha256 `9ed1417ce7a06531…`, 54,901,868 bytes)
- raw rows: 72,501 → records after dedupe: 68,012 (exact dup 4,477, conflicting eids 12)
- coverage: 2026-01-01T00:05:00 → 2026-11-30T23:53:00; 18 types, 77 provinces (+123 unknown), 172 contributors
- generated: 124 wiki pages + derived/incidents_clean.parquet, derived/stats.json, derived/incidents_clean.csv.gz

## 2026-12-29 — restructure: iTIC Wiki 4 เสาหลัก
- ปรับโครงสร้างเป็น 4 เสาหลัก: `about/` (index, organization, guide, glossary) · `knowledge/` (drrs รวมทฤษฎี+implementation, thairap, digital-twin-sumo, data-sources, accidents-api, rais) · `topics/` (index, bma-blackspots) · `datasets/` (index, incidents-2026 จาก generator, accidents-api/blackspots)
- ย้ายหน้าชุดข้อมูลที่ generate ไป `wiki/datasets/incidents-2026/` (index, overview, schema, hotspots, queries, types/, provinces/, months/) และให้ `wiki/index.md` เป็น iTIC Hub; เพิ่ม `pillar` ใน frontmatter
- รวม `topics/drrs.md` + `knowledge/drrs-platform.md` เป็น `knowledge/drrs.md` หน้าเดียว; ย้าย `knowledge/organization.md` → `about/organization.md`; `knowledge/blackspots.md` → `datasets/accidents-api/blackspots.md`; `topics/digital-twin-sumo.md` → `knowledge/digital-twin-sumo.md`
- แก้ `scripts/build_wiki.py` (path, hub, dataset index, llms/README/AGENTS, category UI data) + `ui/app.js`, `ui/index.html`, `ui/styles.css` (หมวด about/dataset, sidebar 4 เสา, breadcrumb, ลิงก์แดชบอร์ด)
- รัน `python scripts/build_wiki.py` — 134 md files, 68,012 records; ตรวจลิงก์ .md ภายใน wiki ไม่พบลิงก์เสีย
