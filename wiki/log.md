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
- อัปเดตหน้าหมวดและหน้าลิงก์ที่เกี่ยวข้อง (ลิงก์ถึงกัน)

## 2026-12-29 — knowledge: ThaiRAP / กรมทางหลวง (HSMS)
- เพิ่ม `wiki/knowledge/thairap.md` สรุปสไลด์ "Road Risk Score สู่การปรับปรุงโครงสร้างพื้นฐานทางหลวงให้ปลอดภัย" (6th iTIC Forum 2026, 1 ธ.ค. 2569, กรมทางหลวง) — สถิติ HAIMS, Star Rating Phase 1–2, Road Risk Score, กรณีศึกษา กม. 151+500, มาตรการ/งบประมาณ, แผนปี 2570
- ลิงก์จาก `wiki/knowledge/index.md` และหน้า DRRS

## 2026-12-29 — knowledge: DRRS (ทฤษฎีและวิธีใช้)
- เพิ่มหน้า DRRS สรุปทฤษฎีและวิธีใช้ (ต่อมารวมเป็น `wiki/knowledge/drrs.md` หน้าเดียว)
- ยืนยันสูตร FSS จากเอกสาร DRRS v3.2 หน้า 6
- อัปเดตหน้าหมวดเครื่องมือและวิธี build UI/`llms.txt` ให้เห็นหน้าใหม่

## 2026-12-29 — build wiki
- build signature: 2026-12-29 | sha256:9ed1417ce7a0 | records:68012
- input: `data/incidents/event2026.csv` (sha256 `9ed1417ce7a06531…`, 54,901,868 bytes)
- raw rows: 72,501 → records after dedupe: 68,012 (exact dup 4,477, conflicting eids 12)
- coverage: 2026-01-01T00:05:00 → 2026-11-30T23:53:00; 18 types, 77 provinces (+123 unknown), 172 contributors
- generated: 124 wiki pages + derived/incidents_clean.parquet, derived/stats.json, derived/incidents_clean.csv.gz

## 2026-12-29 — restructure: iTIC Wiki 4 เสาหลัก
- ปรับโครงสร้างเป็น 4 เสาหลัก: `about/` (index, organization, guide, glossary) · `knowledge/` (drrs ทฤษฎีและวิธีใช้, thairap, digital-twin-sumo, data-sources, accidents-api, rais) · `topics/` (index, bma-blackspots) · `datasets/` (index, incidents-2026 จาก generator, accidents-api/blackspots)
- ย้ายหน้าชุดข้อมูลที่ generate ไป `wiki/datasets/incidents-2026/` (index, overview, schema, hotspots, queries, types/, provinces/, months/) และให้ `wiki/index.md` เป็นหน้าแรก iTIC Wiki; เพิ่ม `pillar` ใน frontmatter
- รวมหน้า DRRS เป็น `knowledge/drrs.md` หน้าเดียว; ย้าย `knowledge/organization.md` → `about/organization.md`; `knowledge/blackspots.md` → `datasets/accidents-api/blackspots.md`; `topics/digital-twin-sumo.md` → `knowledge/digital-twin-sumo.md`
- แก้ `scripts/build_wiki.py` (path, hub, dataset index, llms/README/AGENTS, category UI data) + `ui/app.js`, `ui/index.html`, `ui/styles.css` (หมวด about/dataset, sidebar 4 เสา, breadcrumb, ลิงก์แดชบอร์ด)
- รัน `python scripts/build_wiki.py` — 134 md files, 68,012 records; ตรวจลิงก์ .md ภายใน wiki ไม่พบลิงก์เสีย

## 2026-12-29 — ปรับเนื้อหา/รูปแบบตามข้อเสนอ + เพิ่มกรณีศึกษา 2 หน้า
- แก้คำศัพท์ RVP เป็น "บริษัท กลางคุ้มครองผู้ประสบภัยจากรถ จำกัด (Road Accident Victims Protection)"
- เปลี่ยนชื่อหมวด: องค์ความรู้ → เครื่องมือและมาตรฐาน, หน้าเรื่อง → กรณีศึกษา; ปรับหน้าแรกให้เริ่มจากคำถามและใช้ชื่อหน้าเป็นลิงก์
- ย้ายรายละเอียดทางเทคนิคภายในของ DRRS ออกจากหน้าสาธารณะ; หน้าสาธารณะเหลือทฤษฎีและวิธีใช้
- เพิ่มสรุป 3 บรรทัดในหน้าเครื่องมือ/มาตรฐาน; เพิ่มผู้ตรวจทานและลิงก์แจ้งแก้ไข GitHub Issues ทุกหน้า reader
- ย้ายข้อจำกัดชุดข้อมูลฉบับเต็มไปอยู่ที่ `wiki/datasets/incidents-2026/overview.md` ที่เดียว หน้าอื่นลิงก์มาแทน
- ปรับ `wiki/about/guide.md` ให้เหลือวิธีหาคำตอบ/วิธีถาม AI; ย้ายวิธี build/parquet/commit/PII ไป `AGENTS.md`/`README.md`
- เพิ่มกรณีศึกษา `wiki/topics/highway-4-km151.md` และ `wiki/topics/flood-sep-oct-2026.md` (ไม่ hardcode ตัวเลขชุดข้อมูล)
- ปรับ UI: ลบชื่อ/ป้ายเดิมออก, ซ่อนกราฟและแผง context ด้านขวาเป็นค่าเริ่มต้น, footer แสดงผู้ตรวจทาน/แจ้งแก้ไข, ตัด sources/log ออกจาก UI data
- รัน `python scripts/build_wiki.py` — 136 md files, 68,012 records; 133 reader pages มี reviewer/footer ครบ; ตรวจลิงก์ .md ไม่พบลิงก์เสีย

## 2026-12-29 — UI: เปิดทางเข้ากราฟความรู้อีกครั้ง
- คืนปุ่ม "กราฟความรู้" ในแถบนำทางหลัก และปุ่ม "ดูในกราฟ" ในหน้าเอกสาร (`ui/index.html`)
- ตรวจแล้ว: กราฟเต็มแสดง 133 หน้า · 2,328 ลิงก์ และโหมดเฉพาะหน้า (1 hop) ทำงานได้

## 2026-12-29 — knowledge: iTIC Lively
- เพิ่ม `wiki/knowledge/lively.md` อธิบายความหมายของ speed/liveliness, วิธีอ่าน `vol`/`idx`/`hours`, การใช้ใน LINE bot และข้อจำกัด
- เพิ่มลิงก์ใน `wiki/knowledge/index.md`, `wiki/knowledge/data-sources.md` และรายการในหน้าแรก/llms/README/AGENTS/UI metadata

## 2026-12-29 — knowledge: RAIS Dashboard
- เพิ่มลิงก์และคำอธิบาย `https://rais.iticfoundation.org/dashboard` ใน `wiki/knowledge/rais.md` — แดชบอร์ดสถิติตามพื้นที่ถึงระดับตำบล
- ระบุข้อควรระวังไม่ให้นำตัวเลขไปบวกหรือเทียบตรง ๆ กับชุดรายงานเหตุการณ์ 2569

## 2026-12-29 — knowledge: ThaiRAP online map & ViDA data
- เพิ่มลิงก์แผนที่ `https://thairap.netlify.app/` และสรุปข้อมูลจากไฟล์แนบ `vida_star_ratings_all.json` (ViDA API / ThaiRAP broker) ใน `wiki/knowledge/thairap.md`
- เพิ่มตารางการกระจายระดับดาวรถยนต์ 321,647 จุด จาก 14 ชุดข้อมูล (ปี 2016–2025) พร้อมข้อจำกัดเรื่องจำนวนจุดไม่ใช่ระยะทาง ข้อมูลซ้ำข้ามปี และมีเฉพาะดาวรถยนต์
## 2026-12-30 — build wiki
- build signature: 2026-12-30 | sha256:9ed1417ce7a0 | records:68012
- input: `data/incidents/event2026.csv` (sha256 `9ed1417ce7a06531…`, 54,901,868 bytes)
- raw rows: 72,501 → records after dedupe: 68,012 (exact dup 4,477, conflicting eids 12)
- coverage: 2026-01-01T00:05:00 → 2026-11-30T23:53:00; 18 types, 77 provinces (+123 unknown), 172 contributors
- generated: 137 wiki pages (dataset pages under wiki/datasets/incidents-2026/) + derived/incidents_clean.parquet, derived/stats.json, derived/incidents_clean.csv.gz, derived/geocodes.parquet

## 2026-12-30 — datasets: geocode reference (จังหวัด/อำเภอ/ตำบล)
- เพิ่มตาราง geocode อ้างอิง: คัดลอก `provinces.csv` (77 จังหวัด) และ `areas.csv` (928 อำเภอ / 7,436 ตำบล) ไว้ที่ `scripts/data/geocodes/` (ตารางรหัส/ชื่อทางการ ไม่มี PII — commit ได้)
- `scripts/build_wiki.py` โหลดและตรวจสอบ (ครบ 77 จังหวัด, ตรงกับ `PROVINCE_META`, prefix รหัส 2/4/6 หลัก) แล้วเขียน `derived/geocodes.parquet` + `derived/geocodes.csv.gz` (ตารางยาว 8,441 แถว: level, code, name_th, name_en, parent_code, province_code, province_name, district_code)
- เพิ่มหัวข้อ "5) รหัส geocode" ใน `wiki/datasets/incidents-2026/schema.md`, ตัวอย่าง query 11–12 ใน `queries.md` และรายการไฟล์ใน `sources.md`, `derived/README.md`, `README.md`, `llms.txt`, `AGENTS.md`
- ข้อจำกัด: ชุดรายงานเหตุการณ์ 2569 ไม่มีฟิลด์อำเภอ/ตำบล จึงผูกกับ records ได้เฉพาะระดับจังหวัด (ด้วยชื่อ `province_th`) — 123 รายการที่จับคู่ไม่ได้คือ records ที่ระบุจังหวัดไม่ได้

## 2026-12-30 — about: แนะนำ iTIC (organization.md)
- สกัดเนื้อหาเกี่ยวกับ iTIC จากเอกสารภายใน 2 ฉบับ: *บทกล่าวเปิดงาน iTIC FORUM 2026* (`ITS/iTIC/iTIC forum 2026/คำกล่าวคุณนินนาทv2.docx`) และ *การนำข้อมูล iTIC ไปใช้ประโยชน์* (`ITS/ZBS/Document/itic-data-utilization.docx`)
- ขยาย `wiki/about/organization.md` (หน้าเขียนมือ, `generated: false`): ที่มา 14 มิ.ย. 2553, บทบาท Traffic Data Exchange & Extension Hub (ต้นน้ำ–กลางน้ำ–ปลายน้ำ), โครงสร้างพื้นฐาน (probe >100,000 คัน, CCTV 348 กล้อง, ทีมนกฮูก 24 ชม.), หลักการ TRUST, สี่บทบาท traffic/safety/green/community, ชุดข้อมูลเปิด 5 ชุด + สัญญาอนุญาต, RAIS/ZBS/DRRS, คาร์บอนเครดิต, เครื่องมือสาธารณะ, วิวัฒนาการธีม iTIC Forum ครั้งที่ 1–6, คณะกรรมการ/ที่ปรึกษา/พันธมิตร, ช่องทางร่วมงาน และข้อควรระวังเรื่องตัวเลข
- ตัวเลขทั้งหมดอ้างว่ามาจากเอกสารภายใน iTIC (ค่า ณ เวลาบันทึก) พร้อมเตือนไม่นำตัวเลขคนละแหล่งมาเทียบ/บวก — รัน build แล้วเพื่ออัปเดต `ui/data.js`

## 2026-12-30 — datasets: ตารางรหัสจังหวัด 77 แถวใน schema.md
- `write_schema_page(stats, geocodes)` เพิ่มหัวข้อ "ตารางรหัสจังหวัด (77 จังหวัด)" ใน `wiki/datasets/incidents-2026/schema.md` — คอลัมน์รหัส `province_code`, จังหวัด (ลิงก์หน้าจังหวัด), English, ภาค, จำนวนรายงานหลัง dedupe (คำนวณจาก `stats['by_province']` ไม่ hardcode)
- รัน build ใหม่ — ตารางแสดงในเว็บ UI ที่หน้า Schema / นิยาม (`#/page/datasets/incidents-2026/schema.md`), ตรวจลิงก์ภายในแล้วไม่มีลิงก์เสีย

## 2026-12-30 — topics: Flood scan (ตรวจจับน้ำท่วมจาก GPS)
- เพิ่มหน้าเขียนมือ `wiki/topics/flood-scan-gps.md` — แหล่งที่มา <https://flood-scan-bkk-vicinity.netlify.app/> (อ่านหน้าและ DATA ที่ฝังในหน้าเว็บ 2026-12-30)
- สรุปวิธีคำนวณ (OSM ~200 ม., นับ imei ไม่ซ้ำที่วิ่ง ≥10 กม./ชม. ต่อชั่วโมง, baseline median วันเดียวกันในสัปดาห์ชั่วโมงเดียวกันย้อนหลัง 28 วัน ใช้ 1–24 ก.ย. 2569, ปรับด้วยอัตราส่วนรวมเมือง clip 0.4–1.5, z-score ≥3), เกณฑ์ตัดสิน, ตัวเลขจาก DATA (7,195 ท่อน-วัน / 4,186 ท่อน / 284 ถนน; IMPASSABLE 1,320 · DEGRADED 5,875; พีค 26 ก.ย.; กทม. 5,815 · ปทุมธานี 854 · สมุทรปราการ 526) และข้อควรระวัง
- เชื่อมลิงก์: `wiki/topics/index.md`, `wiki/topics/flood-sep-oct-2026.md`; แก้ generator (`PAGE_LABELS`, ตารางคำถามหน้าแรก, รายการ topics ใน AGENTS/README/llms) แล้วรัน build — 138 md files, 0 ลิงก์เสีย
- หมายเหตุความถูกต้อง: หน้าเว็บไม่ระบุผู้จัดทำ/แหล่งข้อมูล GPS จึงบันทึกไว้ชัดเจนว่ายังไม่ยืนยันว่าเป็นข้อมูล iTIC และห้ามนำตัวเลขไปบวก/เทียบกับชุดรายงานเหตุการณ์ 2569

## 2026-12-30 — topics: Traffic Intelligence Portal (TEDSS) วิเคราะห์สภาพจราจร 4 จังหวัด
- เพิ่มหน้าเขียนมือ `wiki/topics/traffic-scan-tedss.md` — แหล่งที่มา <https://itic-traffic-scan.netlify.app/> + แดชบอร์ด 4 จังหวัด (bma/nontaburi/pathumthani/phuket-congestion-oct2026.netlify.app) อ่านหน้าและ DATA ที่ฝังในเว็บ 2026-12-30
- สรุป: ข้อมูล ต.ค. 2569 (31 วัน), 4 พื้นที่ (กทม. 3,138/35,540 ท่อน = 8.8% · นนทบุรี 371/9,891 = 3.8% · ปทุมธานี 887/14,027 = 6.3% · ภูเก็ต 197/5,572 = 3.5%), คอขวดติดซ้ำ 1,526 · หัวคิว 1,226, TTI เฉลี่ย 3.56/2.04/2.01/3.44, ต้นทุนรวม ~822.6 ล้านบาท/เดือน (แบบจำลอง VOT 180 บ./ชม.)
- สรุปตัวชี้วัด (SMS/FFS/TTI/PTI/LOS/Queue Head/Spillback/Recurrent), พารามิเตอร์ (peak 06:00–09:59 & 16:00–19:59, min samples 20, unique 5, reliability 30 ชม., FFS veh_p85), จุดที่ช้าที่สุด (ศรีรัช 23.43x · พหลโยธิน 14.94x · พิบูลสงคราม 12.27x · เทพกระษัตรี 12.08x), สายทางอันดับ 1 และข้อควรระวัง (coverage ต่ำ, FFS ประมาณ, เดือนเดียว, ต้นทุนเป็นแบบจำลอง, คนละชุดกับวิกิ)
- หน้า portal ระบุแหล่ง probe ว่า iTIC + OSM (ต่างจาก Flood scan ที่ไม่ระบุ) — ยังคงย้ำว่าเป็นคนละชุด/คนละวิธีกับชุดรายงานเหตุการณ์ 2569 และ iTIC Lively ห้ามบวก/เทียบตรง ๆ
- เชื่อมลิงก์: `wiki/topics/index.md`, `wiki/topics/flood-scan-gps.md`; แก้ generator (`PAGE_LABELS`, ตารางคำถามหน้าแรก, รายการ topics ใน AGENTS/README/llms) แล้วรัน build — 139 md files, 0 ลิงก์เสีย
