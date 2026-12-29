# AGENTS.md — กติกาสำหรับ AI agent ที่ดูแล iTIC Wiki

วิกินี้เป็น **LLM Wiki** ของมูลนิธิ iTIC (รูปแบบ raw → derived → wiki): ข้อมูลดิบอยู่ที่ `data/`, ข้อมูลทำความสะอาดอยู่ที่ `derived/`, หน้าความรู้อยู่ที่ `wiki/`
**หน้าเขียนมือ** (about, knowledge, topics, datasets/index.md, datasets/accidents-api, notes) แก้ได้โดยตรง — **หน้าชุดข้อมูลรายงานเหตุการณ์ (generated) และ ui/data.js ห้ามแก้มือ** ให้แก้ `scripts/build_wiki.py` แล้วรันใหม่

## โครงสร้าง
- `data/incidents/event2026.csv` — raw source (symlink; ห้ามแก้/ย้าย) build ล่าสุด: 2026-12-30, 68,012 records
- `scripts/build_wiki.py` — ETL + generator (pandas, geopandas, pyarrow) เขียนหน้าชุดข้อมูล + `ui/data.js` + `README.md`, `llms.txt`, `AGENTS.md`
- `scripts/data/thailand_provinces.geojson` — ขอบเขตจังหวัด simplified (apisit/thailand.json)
- `scripts/data/geocodes/` — ตาราง geocode อ้างอิง: `provinces.csv` (77 จังหวัด) + `areas.csv` (อำเภอ/ตำบล) — ไม่มี PII, commit ได้; build ตรวจ prefix รหัส + ความตรงกับ `PROVINCE_META` ทุกครั้ง
- `derived/` — parquet หลัก, csv.gz, stats.json, geocodes (parquet/csv.gz), README.md (ไม่ commit)
- `wiki/` — 4 เสาหลัก:
  - `index.md` (generated) — หน้าแรก iTIC Wiki
  - `about/` — iTIC คืออะไร, วิธีใช้ (`guide.md`), คำศัพท์ (`glossary.md`), องค์กร (`organization.md`) — เขียนมือ, `pillar: about`
  - `knowledge/` — เครื่องมือและมาตรฐาน: `drrs.md` (ทฤษฎีและวิธีใช้), `thairap.md`, `digital-twin-sumo.md`, `data-sources.md`, `accidents-api.md`, `rais.md`, `lively.md` — เขียนมือ, `pillar: knowledge`; แต่ละหน้ามีสรุป 3 บรรทัดก่อนรายละเอียด/สูตร
  - `topics/` — กรณีศึกษา: `bma-blackspots.md`, `highway-4-km151.md`, `flood-sep-oct-2026.md`, `flood-scan-gps.md`, `traffic-scan-tedss.md` — เขียนมือ, `pillar: topics`
  - `datasets/` — `index.md` (เขียนมือ), `incidents-2026/` (generated: `index.md`, `overview.md`, `schema.md`, `hotspots.md`, `queries.md`, `types/`, `provinces/`, `months/`), `accidents-api/blackspots.md` (เขียนมือ) — `pillar: datasets`
  - `sources.md`, `log.md` (generated/append), `notes/` (เขียนมือ ไม่ถูกเขียนทับ)
- `ui/` — static web UI: reader + Obsidian-style knowledge graph + dashboard (แผนที่จังหวัด/กราฟ ECharts) — `index.html`, `styles.css`, `app.js`, `vendor/` (d3, marked, echarts; hand-written/static; แก้ได้) และ `ui/data.js` (generated — pages + link graph + summary + `charts` จาก `build_dashboard_payload()`; ห้ามแก้มือ ให้รัน `scripts/build_wiki.py`)
- `llms.txt` — จุดเข้าแบบ llmstxt.org; `README.md` — คู่มือมนุษย์

## กติกา
1. **อย่าแก้ raw data** — ถ้ามีไฟล์ CSV ใหม่ ให้วางใต้ `data/incidents/` แล้วรัน `python scripts/build_wiki.py --input <path>`; ต้องอัปเดต metadata ประเภทจังหวัดในสคริปต์ถ้ามีจังหวัด/ประเภทใหม่
2. **หน้าทุกหน้าใน wiki/ มี YAML frontmatter** (`page_type`, `pillar`, `generated`, ...) ใช้กรอง/parse ได้; หน้าเขียนมือใช้ `generated: false` + `pillar` ตามโฟลเดอร์
3. ห้าม hardcode ตัวเลขในหน้าวิกิ (โดยเฉพาะหน้าที่ generated) ให้คำนวณจาก `df`/`stats` เสมอ (หน้าเป็น deterministic จากข้อมูล + `TODAY`); หน้าเขียนมืออ้างอิงตัวเลขที่คำนวณไว้ในหน้า datasets ได้
4. ข้อความหลักเป็นภาษาไทย ศัพท์เทคนิค/ชื่อฟิลด์เป็นอังกฤษ; ทุกหน้าต้องมีลิงก์กลับ `index.md` หรือหน้าหมวด (`about/index.md`, `knowledge/index.md`, `topics/index.md`, `datasets/index.md`, `datasets/incidents-2026/index.md` ฯลฯ)
5. ตัวเลขทุกรายการในชุดรายงานเหตุการณ์ = **จำนวนรายงาน (records)** หลัง dedupe ด้วย `eid` ไม่ใช่จำนวนเหตุการณ์ไม่ซ้ำเชิงกายภาพ — ระบุข้อจำกัดนี้เมื่อสรุป
6. **`stop` ส่วนใหญ่ = `start` + 60 นาที (ค่าเริ่มต้นระบบ)** — ห้ามใช้ `duration_min` เป็นระยะเวลาจริง
7. ห้ามนำตัวเลขจากชุดข้อมูลคนละชุดกัน (event2026, Accidents API, HAIMS/ThaiRAP, BMA ฯลฯ) มาบวกหรือเทียบตรง ๆ
8. ทุกครั้งที่ build ให้เพิ่มบันทึกใน `wiki/log.md` (สคริปต์ทำให้อัตโนมัติ); แก้หน้าเขียนมือแล้วให้เพิ่มบันทึกเอง
9. **ห้าม commit ข้อมูลดิบหรือ `derived/` ขึ้น public repo** — `data/incidents/*.csv` และ `derived/` มีอีเมลผู้รายงาน (PII) และไฟล์ใหญ่ `.gitignore` ตัดไว้แล้ว; อย่าลบ `mask_contributor()` ใน `write_overview()` เพราะหน้านี้ถูกฝังลง `ui/data.js` ที่เผยแพร่สาธารณะ
10. หน้าเครื่องมือ/มาตรฐานใน `knowledge/` ต้องมีสรุปภาษาเรียบง่าย 3 บรรทัดก่อนรายละเอียดหรือสูตร; หน้าทุกหน้าต้องมี `reviewer` และลิงก์แจ้งแก้ไข; ข้อจำกัดชุดข้อมูลฉบับเต็มเก็บที่ `wiki/datasets/incidents-2026/overview.md` ที่เดียว

## วิธี build และข้อมูลเชิงเครื่อง
```bash
pip install pandas numpy geopandas pyarrow
python scripts/build_wiki.py                       # ใช้ค่าเริ่มต้น data/incidents/event2026.csv
python scripts/build_wiki.py --input path/to.csv   # ระบุไฟล์เอง
```
- สคริปต์เขียนทับหน้า generated (`wiki/index.md`, `wiki/datasets/incidents-2026/**`, `wiki/sources.md`), `derived/`, `ui/data.js`, `README.md`, `llms.txt`, `AGENTS.md` และเพิ่มบันทึกใน `wiki/log.md`; **ไม่แตะ** หน้าเขียนมือและไฟล์ static `ui/index.html`, `ui/app.js`, `ui/styles.css`
- `derived/incidents_clean.parquet` — ตารางหลัก 1 แถว/1 `eid` พร้อมคอลัมน์คำนวณ; `derived/incidents_clean.csv.gz` — สำเนา CSV gzip; `derived/stats.json` — ค่าสรุปทั้งหมด; `derived/geocodes.parquet` + `.csv.gz` — ตารางรหัส geocode จังหวัด/อำเภอ/ตำบล (ตารางอ้างอิงจาก `scripts/data/geocodes/`)
- ตัวเลขเฉพาะเจาะจงให้ query parquet (DuckDB/pandas) ตามตัวอย่างใน `wiki/datasets/incidents-2026/queries.md` แทนการบวกมือ
- UI อยู่ที่ `ui/index.html`, `ui/app.js`, `ui/styles.css` (static แก้มือได้) และอ่าน `ui/data.js` (generated; ห้ามแก้มือ)

## กติกาการ commit และการเผยแพร่
- **ห้าม commit** `data/incidents/*.csv` หรือ `derived/` — มีอีเมลผู้รายงาน (PII) และไฟล์ใหญ่ `.gitignore` ตัดไว้แล้ว
- ตรวจ `git status` ก่อน commit; หน้าเขียนมือต้องมี `generated: false`, `pillar`, `reviewer` และส่วน "ผู้ตรวจทาน/แจ้งแก้ไข" ท้ายหน้า
- หน้าทุกหน้าต้องมีชื่อผู้ตรวจทานและลิงก์แจ้งแก้ไข (GitHub Issues) — generated pages ได้จาก `frontmatter()`/`review_footer()` อัตโนมัติ
- ข้อจำกัดฉบับเต็มอยู่ที่ `wiki/datasets/incidents-2026/overview.md` เท่านั้น หน้าอื่นให้ลิงก์มาที่หน้านี้แทนการคัดลอกซ้ำ
- รายละเอียดภายใน/โค้ดที่ยังไม่เผยแพร่ให้เก็บใน `private/` (อยู่ใน `.gitignore`) ห้ามใส่ใน `wiki/` หรือ `wiki/notes/`

## Workflow: ตอบคำถาม
1. เปิด `wiki/index.md` → เริ่มจากคำถาม หรือเลือกหมวด: `about/` (iTIC/วิธีใช้/ศัพท์), `knowledge/` (เครื่องมือและมาตรฐาน: DRRS/ThaiRAP/SUMO/API), `topics/` (กรณีศึกษา), `datasets/` (ชุดข้อมูล)
2. ตัวเลขชุดรายงานเหตุการณ์: อ่านหน้าภายใต้ `wiki/datasets/incidents-2026/` (overview, schema, types/<slug>.md, provinces/<slug>.md, months/YYYY-MM.md)
3. ตัวเลขเฉพาะเจาะจง: query `derived/incidents_clean.parquet` (DuckDB/pandas — ดู `wiki/datasets/incidents-2026/queries.md`) แทนการบวกมือ
4. ระบุข้อจำกัดเสมอ: จำนวนรายงาน vs เหตุการณ์จริง, `stop` ค่าเริ่มต้น 60 นาที, ช่วงข้อมูล ม.ค.–พ.ย. 2026, อคติผู้รายงาน (RVP/DOH Admin ฯลฯ)

## Workflow: เพิ่ม/แก้ความรู้
- **หน้าชุดข้อมูล (generated):** แก้ข้อความ/สูตรใน `scripts/build_wiki.py` (ฟังก์ชัน `write_*`) → รันสคริปต์ → ตรวจ `wiki/index.md` และ `wiki/datasets/incidents-2026/index.md`
- **หน้าเขียนมือ:** แก้ Markdown ใน `wiki/about/`, `wiki/knowledge/`, `wiki/topics/`, `wiki/datasets/index.md`, `wiki/datasets/accidents-api/`, `wiki/notes/` ได้โดยตรง (คง frontmatter `generated: false`, `pillar`) แล้วบันทึกใน `wiki/log.md`; หลังแก้ให้รัน build เพื่ออัปเดต `ui/data.js`
- UI อยู่ที่ `ui/` (`index.html`, `app.js`, `styles.css` เป็น static แก้มือได้; `ui/data.js` เป็น generated จาก `write_ui_data()` — ห้ามแก้มือ)
- ข้อสังเกตที่มนุษย์/AI เขียนเองใส่ใน `wiki/notes/` (ไม่ถูกเขียนทับ) และลิงก์จาก `wiki/log.md`
- ห้ามลบหรือเขียนทับ `data/`

## ข้อเท็จจริงสำคัญของชุดข้อมูลปัจจุบัน
- raw 72,501 แถว → 68,012 eid; แถวซ้ำเป๊ะ 4,477; eid ขัดแย้ง 12
- ช่วงข้อมูล 2026-01-01 ถึง 2026-11-30; 334 วัน; 18 ประเภท; 77 จังหวัด (+ unknown 123); 172 ผู้รายงาน
- stop เป็นค่าเริ่มต้น 60 นาที 59,233 รายการ (87.1%); รายงานอัปเดต 5,618 รายการ (8.3%)
- พิกัดนอกประเทศ/0,0: 123 รายการ; จังหวัดไม่ทราบ: 123 รายการ

## ไฟล์ที่เกี่ยวข้อง
- [llms.txt](llms.txt), [README.md](README.md), [wiki/index.md](wiki/index.md), [wiki/datasets/incidents-2026/schema.md](wiki/datasets/incidents-2026/schema.md), [wiki/datasets/incidents-2026/queries.md](wiki/datasets/incidents-2026/queries.md)
