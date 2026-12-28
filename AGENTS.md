# AGENTS.md — กติกาสำหรับ AI agent ที่ดูแล iTIC Traffic Wiki

วิกินี้เป็น **LLM Wiki** (รูปแบบ raw → derived → wiki): ข้อมูลดิบอยู่ที่ `data/`, ข้อมูลทำความสะอาดอยู่ที่ `derived/`, หน้าความรู้อยู่ที่ `wiki/`
ทุกหน้าอัตโนมัติสร้างจาก `scripts/build_wiki.py` — **ห้ามแก้ไฟล์ใน `wiki/` หรือ `derived/` ด้วยมือ** ให้แก้สคริปต์แล้วรันใหม่

## โครงสร้าง
- `data/incidents/event2026.csv` — raw source (symlink; ห้ามแก้/ย้าย) build ล่าสุด: 2026-12-29, 68,012 records
- `scripts/build_wiki.py` — ETL + page generator (pandas, geopandas, pyarrow)
- `scripts/data/thailand_provinces.geojson` — ขอบเขตจังหวัด simplified (apisit/thailand.json)
- `derived/` — parquet หลัก, csv.gz, stats.json, README.md
- `wiki/` — หน้าความรู้: `index.md`, `overview.md`, `schema.md`, `hotspots.md`, `queries.md`, `sources.md`, `log.md`, `types/`, `provinces/`, `months/`
- `ui/` — static web UI: reader + Obsidian-style knowledge graph + dashboard (แผนที่จังหวัด/กราฟ ECharts) — `index.html`, `styles.css`, `app.js`, `vendor/` (d3, marked, echarts; hand-written/static; แก้ได้) และ `ui/data.js` (generated — pages + link graph + summary + `charts` จาก `build_dashboard_payload()`; ห้ามแก้มือ ให้รัน `scripts/build_wiki.py`)
- `llms.txt` — จุดเข้าแบบ llmstxt.org; `README.md` — คู่มือมนุษย์

## กติกา
1. **อย่าแก้ raw data** — ถ้ามีไฟล์ CSV ใหม่ ให้วางใต้ `data/incidents/` แล้วรัน `python scripts/build_wiki.py --input <path>`; ต้องอัปเดต metadata ประเภทจังหวัดในสคริปต์ถ้ามีจังหวัด/ประเภทใหม่
2. **หน้าทุกหน้าใน wiki/ มี YAML frontmatter** (`page_type`, `generated: true`, ...) ใช้กรอง/parse ได้
3. ห้าม hardcode ตัวเลขในหน้าวิกิ ให้คำนวณจาก `df`/`stats` เสมอ (หน้าเป็น deterministic จากข้อมูล + `TODAY`)
4. ข้อความหลักเป็นภาษาไทย ศัพท์เทคนิค/ชื่อฟิลด์เป็นอังกฤษ; ทุกหน้าต้องมีลิงก์กลับ `index.md` หรือหน้าหมวด (`types/index.md` ฯลฯ)
5. ตัวเลขทุกรายการ = **จำนวนรายงาน (records)** หลัง dedupe ด้วย `eid` ไม่ใช่จำนวนเหตุการณ์ไม่ซ้ำเชิงกายภาพ — ระบุข้อจำกัดนี้เมื่อสรุป
6. **`stop` ส่วนใหญ่ = `start` + 60 นาที (ค่าเริ่มต้นระบบ)** — ห้ามใช้ `duration_min` เป็นระยะเวลาจริง
7. ทุกครั้งที่ build ให้เพิ่มบันทึกใน `wiki/log.md` (สคริปต์ทำให้อัตโนมัติ)
8. **ห้าม commit ข้อมูลดิบหรือ `derived/` ขึ้น public repo** — `data/incidents/*.csv` และ `derived/` มีอีเมลผู้รายงาน (PII) และไฟล์ใหญ่ `.gitignore` ตัดไว้แล้ว; อย่าลบ `mask_contributor()` ใน `write_overview()` เพราะ `wiki/overview.md` ถูกฝังลง `ui/data.js` ที่เผยแพร่สาธารณะ

## วิธี build
```bash
python scripts/build_wiki.py                       # ใช้ค่าเริ่มต้น data/incidents/event2026.csv
python scripts/build_wiki.py --input path/to.csv   # ระบุไฟล์เอง
```

## Workflow: ตอบคำถามจากข้อมูล
1. อ่าน `wiki/index.md` → เลือกหน้า: ภาพรวม=`overview.md`, นิยาม=`schema.md`, ประเภท=`types/<slug>.md`, จังหวัด=`provinces/<slug>.md`, เดือน=`months/YYYY-MM.md`
2. ถ้าต้องการตัวเลขเฉพาะเจาะจง ให้ query `derived/incidents_clean.parquet` (DuckDB/pandas — ดู `wiki/queries.md`) แทนการบวกมือจากตาราง
3. ระบุข้อจำกัด: จำนวนรายงาน vs เหตุการณ์จริง, `stop` ค่าเริ่มต้น 60 นาที, ช่วงข้อมูล ม.ค.–พ.ย. 2026, อคติผู้รายงาน (RVP/DOH Admin ฯลฯ)

## Workflow: เพิ่ม/แก้ความรู้
- แก้สูตร/ข้อความใน `scripts/build_wiki.py` (ฟังก์ชัน `write_*`) → รันสคริปต์ → ตรวจ `wiki/index.md` และหน้า related
- UI อยู่ที่ `ui/` (`index.html`, `app.js`, `styles.css` เป็น static แก้มือได้; `ui/data.js` เป็น generated จาก `write_ui_data()` — ห้ามแก้มือ) หลังแก้ wiki/สคริปต์ให้รัน build เพื่ออัปเดต `ui/data.js` (หน้า + ลิงก์กราฟ + `charts` สำหรับแดชบอร์ด/แผนที่ ที่คำนวณใน `build_dashboard_payload(df, stats)`)
- ข้อสังเกตที่มนุษย์/AI เขียนเองให้ใส่ใน `wiki/notes/` (ไม่ถูกเขียนทับ) และลิงก์จาก `wiki/log.md`
- ห้ามลบหรือเขียนทับ `data/`

## ข้อเท็จจริงสำคัญของชุดข้อมูลปัจจุบัน
- raw 72,501 แถว → 68,012 eid; แถวซ้ำเป๊ะ 4,477; eid ขัดแย้ง 12
- ช่วงข้อมูล 2026-01-01 ถึง 2026-11-30; 334 วัน; 18 ประเภท; 77 จังหวัด (+ unknown 123); 172 ผู้รายงาน
- stop เป็นค่าเริ่มต้น 60 นาที 59,233 รายการ (87.1%); รายงานอัปเดต 5,618 รายการ (8.3%)
- พิกัดนอกประเทศ/0,0: 123 รายการ; จังหวัดไม่ทราบ: 123 รายการ

## ไฟล์ที่เกี่ยวข้อง
- [llms.txt](llms.txt), [README.md](README.md), [wiki/index.md](wiki/index.md), [wiki/schema.md](wiki/schema.md), [wiki/queries.md](wiki/queries.md)
