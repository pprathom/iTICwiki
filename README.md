# iTIC Wiki (LLM Wiki)

วิกิสำหรับมนุษย์และ LLM ของมูลนิธิศูนย์ข้อมูลจราจรอัจฉริยะไทย (iTIC) — รวมความรู้เรื่องข้อมูลการเดินทาง ความปลอดภัยทางถนน เครื่องมือ/มาตรฐาน และโครงการ **ไม่จำกัดอยู่เพียงชุดข้อมูลเหตุการณ์**
(raw → derived → wiki) หน้าชุดข้อมูลรายงานเหตุการณ์สร้างอัตโนมัติจาก `scripts/build_wiki.py` ส่วนหน้า about/knowledge/topics เขียนมือ

## โครงสร้าง 4 เสาหลัก
- **เกี่ยวกับ iTIC** — [wiki/about/index.md](wiki/about/index.md): มูลนิธิ วิธีใช้วิกิ คำศัพท์
- **เครื่องมือและมาตรฐาน** — [wiki/knowledge/index.md](wiki/knowledge/index.md): DRRS (ทฤษฎีและวิธีใช้), ThaiRAP/iRAP, Digital Twin & SUMO, Accidents API, RAIS, iTIC Lively
- **กรณีศึกษา** — [wiki/topics/index.md](wiki/topics/index.md): โครงการและกรณีศึกษา (กทม., ทล.4 กม. 151+500, น้ำท่วม ก.ย.–ต.ค. 2569, Flood scan จาก GPS, TEDSS วิเคราะห์สภาพจราจร 4 จังหวัด)
- **ชุดข้อมูล** — [wiki/datasets/index.md](wiki/datasets/index.md): ชุดข้อมูลรายงานเหตุการณ์ 2569 และ Accidents API

## ตัวเลข ณ build ล่าสุดของชุดรายงานเหตุการณ์ (2026-12-30)
- ข้อมูลดิบ **72,501** แถว → **68,012** รายงานไม่ซ้ำ (`eid`) หลังลบแถวซ้ำ (4,477 แถว) และรวม `eid` ขัดแย้ง (12)
- ครอบคลุม **2026-01-01 ถึง 2026-11-30** (334 วัน), **18** ประเภทเหตุการณ์, **77** จังหวัด, **172** ผู้รายงาน
- `stop` เป็นค่าเริ่มต้น 60 นาที 59,233 รายการ (87.1%) — ไม่ใช่เวลาสิ้นสุดจริง
- รายงานอัปเดต ('คืบหน้า') 5,618 รายการ (8.3%); พิกัดไม่ถูกต้อง/นอกประเทศ 123 รายการ

## เริ่มต้นอ่าน
- **UI + กราฟความรู้:** เปิด [`ui/index.html`](ui/index.html) ได้ทันทีในเบราว์เซอร์ (ไม่ต้องติดตั้งหรือรันเซิร์ฟเวอร์)
- มนุษย์: [wiki/index.md](wiki/index.md) → เลือกเสา หรือ [wiki/datasets/incidents-2026/overview.md](wiki/datasets/incidents-2026/overview.md)
- LLM: [llms.txt](llms.txt) → [wiki/index.md](wiki/index.md)
- AI agent ที่ดูแลต่อ: [AGENTS.md](AGENTS.md)

## UI (static web app)
`ui/index.html` เป็น static web app (ไม่ต้อง build/ไม่ต้องต่อเน็ต) ประกอบด้วย
- **โหมดเอกสาร (ค่าเริ่มต้น):** อ่านวิกิทั้งหมดแบบ Markdown, sidebar สำรวจหน้า, ค้นหาทั่วทั้งวิกิ (Ctrl+K), ท้ายหน้าบอกผู้ตรวจทานและลิงก์แจ้งแก้ไข — กราฟและแผง context ด้านขวาซ่อนไว้เป็นค่าเริ่มต้น
- **โหมดแดชบอร์ด (ECharts + แผนที่):** เปิดได้ที่ `#/dashboard` — KPI การ์ด, แนวโน้มรายเดือนแบบ stacked bar, สัดส่วนประเภท (donut), **แผนที่จังหวัดไทยแบบ choropleth**, จังหวัดสูงสุด Top 12, รายงานรายวัน + เฉลี่ย 7 วัน, heatmap วัน×ชั่วโมง, hotspot Top 12, การ์ดคุณภาพข้อมูล/ข้อจำกัด — รองรับธีมมืด/สว่างและหน้าจอแคบ
- **โหมดกราฟความรู้ (Obsidian-style):** เปิดได้ที่ `#/graph` — force-directed graph ของทุกหน้า, ซูม/แพน/ลากโหนด, กรองตามหมวด (ดัชนี/เกี่ยวกับ iTIC/เครื่องมือและมาตรฐาน/กรณีศึกษา/ชุดข้อมูล/ประเภท/จังหวัด/เดือน)
- ข้อมูลที่ UI ใช้ (หน้า + ลิงก์ + สถิติ + ข้อมูลแดชบอร์ด/แผนที่) สร้างอัตโนมัติที่ `ui/data.js` โดย `scripts/build_wiki.py` (`build_dashboard_payload`) — ทุกตัวเลขในแดชบอร์ดเป็นจำนวนรายงานหลัง dedupe ด้วย `eid` ไม่ใช่จำนวนเหตุการณ์จริง และ `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที (ข้อจำกัดฉบับเต็ม: [wiki/datasets/incidents-2026/overview.md](wiki/datasets/incidents-2026/overview.md))
- เปิดผ่าน local server ก็ได้: `python -m http.server 8080` แล้วไปที่ `http://localhost:8080/ui/`
- **Deploy (static):** push ขึ้น GitHub repo สาธารณะ (`.gitignore` ตัดข้อมูลดิบ `data/incidents/*.csv` และ `derived/` ที่มี PII/ไฟล์ใหญ่แล้ว — อีเมลผู้รายงานในหน้ารายงานถูก mask ก่อน publish) แล้วต่อ **Cloudflare Pages** (หรือ Netlify): Build command เว้นว่าง, Build output directory = `ui` — `ui/_headers` ตั้ง cache ให้แล้ว; ใช้ hash routing จึงไม่ต้องมี rewrite rule

## โครงสร้างโปรเจกต์
```text
data/incidents/event2026.csv          # raw (symlink) — ห้ามแก้
scripts/build_wiki.py                 # ETL + dataset pages + ui/data.js
scripts/data/thailand_provinces.geojson
scripts/data/geocodes/                    # provinces.csv (77 จังหวัด) + areas.csv (อำเภอ/ตำบล) — ตารางอ้างอิง ไม่มี PII
ui/
  index.html styles.css app.js        # static UI (reader + Obsidian-like graph + dashboard)
  vendor/                             # d3.min.js, marked.min.js, echarts.min.js (bundled)
  data.js                             # generated: pages + link graph + summary + charts (dashboard/map)
derived/
  incidents_clean.parquet             # ตารางหลัก 68,012 แถว
  incidents_clean.csv.gz
  stats.json                          # ค่าสรุปทั้งหมด
  geocodes.parquet  geocodes.csv.gz   # ตารางรหัส geocode จังหวัด/อำเภอ/ตำบล
  README.md
wiki/
  index.md                            # หน้าแรก iTIC Wiki (generated)
  about/                              # เขียนมือ: index, guide, glossary, organization
  knowledge/                          # เครื่องมือและมาตรฐาน (เขียนมือ): index, drrs, thairap, digital-twin-sumo, data-sources, accidents-api, rais, lively
  topics/                             # กรณีศึกษา (เขียนมือ): index, bma-blackspots, highway-4-km151, flood-sep-oct-2026, flood-scan-gps, traffic-scan-tedss
  datasets/
    index.md                          # เขียนมือ
    incidents-2026/                   # generated: index, overview, schema, hotspots, queries, types/, provinces/, months/
    accidents-api/blackspots.md       # เขียนมือ
  sources.md  log.md  notes/
llms.txt  AGENTS.md  README.md
```

## สร้างใหม่
```bash
pip install pandas numpy geopandas pyarrow
python scripts/build_wiki.py
# หรือระบุไฟล์อื่น
python scripts/build_wiki.py --input data/incidents/event2026.csv
```
สคริปต์จะเขียนทับหน้า generated (`wiki/index.md`, `wiki/datasets/incidents-2026/**`, `wiki/sources.md`), `derived/`, `ui/data.js`, `README.md`, `llms.txt`, `AGENTS.md` และเพิ่มบันทึกใน `wiki/log.md` — **ไม่แตะ** หน้าเขียนมือ (`wiki/about/`, `wiki/knowledge/`, `wiki/topics/`, `wiki/datasets/index.md`, `wiki/datasets/accidents-api/`, `wiki/notes/`) และไฟล์ static `ui/index.html`, `ui/app.js`, `ui/styles.css`

## ข้อจำกัดสำคัญ (อ่านก่อนใช้ตัวเลข)
ข้อจำกัดฉบับเต็มอยู่ที่ [wiki/datasets/incidents-2026/overview.md](wiki/datasets/incidents-2026/overview.md) เท่านั้น — หน้าอื่นลิงก์มาที่นี่
1. **จำนวนรายงาน ≠ จำนวนเหตุการณ์จริง** — หนึ่งเหตุการณ์มีหลายรายการได้ (รายงานใหม่ + 'คืบหน้า') และข้อมูลไม่ได้สุ่มตัวอย่าง
2. **`stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที** — ใช้ `start` วิเคราะห์เวลาและอย่าตีความ `duration_min` เป็นระยะเวลาจริง
3. ข้อมูลครอบคลุม ม.ค.–พ.ย. 2026 เท่ากับ 11 เดือน (ไม่ครบปี)
4. จังหวัดมาจาก spatial join กับขอบเขตจังหวัดแบบ simplified; 123 รายการระบุจังหวัดไม่ได้
5. รหัสประเภท/ชื่อประเภทและ hotspot อนุมานจากข้อความในหัวเรื่องอัตโนมัติ รหัส 1–15 เทียบกับ `scripts/data/event_code.csv` ได้
6. ตัวเลขจากชุดข้อมูลคนละชุด (เช่น event2026 กับ Accidents API หรือ HAIMS) ห้ามนำมาบวกกัน

## ข้อมูลเชิงเครื่อง การ build และการ commit
- ไฟล์วิเคราะห์: `derived/incidents_clean.parquet` (1 แถว/1 `eid`), `derived/incidents_clean.csv.gz`, `derived/stats.json`, `derived/geocodes.parquet` + `.csv.gz` (ตารางรหัส จังหวัด/อำเภอ/ตำบล จาก `scripts/data/geocodes/`) — ทั้งหมดไม่ commit
- ตัวเลขเฉพาะเจาะจง: query parquet ด้วย DuckDB/pandas ตาม [wiki/datasets/incidents-2026/queries.md](wiki/datasets/incidents-2026/queries.md) แทนการบวกมือ
- สร้างใหม่: `python scripts/build_wiki.py` หรือ `python scripts/build_wiki.py --input path/to.csv` (เขียนทับหน้า generated, `derived/`, `ui/data.js`, `README.md`, `llms.txt`, `AGENTS.md` และเพิ่ม `wiki/log.md`)
- **ห้าม commit** `data/incidents/*.csv` หรือ `derived/` — มีอีเมลผู้รายงาน (PII) และไฟล์ใหญ่ `.gitignore` ตัดไว้แล้ว; ข้อมูลภายในที่ยังไม่เผยแพร่เก็บใน `private/` (ignored)
- หน้าเขียนมือ (`about/`, `knowledge/`, `topics/`, `datasets/index.md`, `datasets/accidents-api/`) แก้ได้โดยตรง ต้องมี `generated: false`, `pillar`, `reviewer` และส่วนผู้ตรวจทาน/แจ้งแก้ไขท้ายหน้า; ห้าม hardcode ตัวเลขในหน้าวิกิ
- หน้าเครื่องมือ/มาตรฐานต้องมีสรุปภาษาเรียบง่าย 3 บรรทัดก่อนรายละเอียด/สูตร
- กติกา AI agent: [AGENTS.md](AGENTS.md)
