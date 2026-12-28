# iTIC Traffic Wiki (LLM Wiki)

วิกิข้อมูลเหตุการณ์จราจรจาก `data/incidents/event2026.csv` — ออกแบบให้ทั้งมนุษย์และ LLM ค้นหาและอ้างอิงได้ง่าย
(raw → derived → wiki) หน้าวิกิทุกหน้าสร้างอัตโนมัติจากสคริปต์เดียว

## ตัวเลข ณ build ล่าสุด (2026-12-29)
- ข้อมูลดิบ **72,501** แถว → **68,012** รายงานไม่ซ้ำ (`eid`) หลังลบแถวซ้ำ (4,477 แถว) และรวม `eid` ขัดแย้ง (12)
- ครอบคลุม **2026-01-01 ถึง 2026-11-30** (334 วัน), **18** ประเภทเหตุการณ์, **77** จังหวัด, **172** ผู้รายงาน
- `stop` เป็นค่าเริ่มต้น 60 นาที 59,233 รายการ (87.1%) — ไม่ใช่เวลาสิ้นสุดจริง
- รายงานอัปเดต ('คืบหน้า') 5,618 รายการ (8.3%); พิกัดไม่ถูกต้อง/นอกประเทศ 123 รายการ

## เริ่มต้นอ่าน
- **UI + กราฟความรู้:** เปิด [`ui/index.html`](ui/index.html) ได้ทันทีในเบราว์เซอร์ (ไม่ต้องติดตั้งหรือรันเซิร์ฟเวอร์)
- มนุษย์: [wiki/overview.md](wiki/overview.md) หรือ [wiki/index.md](wiki/index.md)
- LLM: [llms.txt](llms.txt) → [wiki/index.md](wiki/index.md)
- AI agent ที่ดูแลต่อ: [AGENTS.md](AGENTS.md)

## UI + กราฟแบบ Obsidian
`ui/index.html` เป็น static web app (ไม่ต้อง build/ไม่ต้องต่อเน็ต) ประกอบด้วย
- **โหมดเอกสาร:** อ่านวิกิทั้งหมดแบบ Markdown, sidebar สำรวจหน้า, ค้นหาทั่วทั้งวิกิ (Ctrl+K), สารบัญหน้า, ลิงก์เข้า/ออก, และ **กราฟเฉพาะหน้า** ด้านขวา
- **โหมดกราฟความรู้ (Obsidian-style):** force-directed graph ของทุกหน้า (โหนด = หน้า, เส้น = ลิงก์), ซูม/แพน/ลากโหนดได้, hover เพื่อไฮไลต์เพื่อนบ้าน, คลิกโหนดเพื่อดูข้อมูล, ดับเบิลคลิกเพื่อเปิดหน้า, กรองตามหมวด (ประเภท/จังหวัด/เดือน/หน้าหลัก/ดัชนี), กรองลิงก์น้ำหนัก ≥ 2, ดูแบบ local graph 1–2 hop รอบหน้าปัจจุบัน, ปรับแรงผลัก/ความยาวลิงก์, ค้นหาโหนดในกราฟ, ปุ่มจัดวางใหม่/พอดีจอ
- **โหมดแดชบอร์ด (ECharts + แผนที่):** KPI การ์ด, แนวโน้มรายเดือนแบบ stacked bar, สัดส่วนประเภท (donut), **แผนที่จังหวัดไทยแบบ choropleth** (ซูม/แพนได้, ชี้ดูจำนวน, คลิกเปิดหน้าจังหวัด), จังหวัดสูงสุด Top 12, รายงานรายวัน + เฉลี่ย 7 วัน, heatmap วัน×ชั่วโมง, hotspot Top 12, การ์ดคุณภาพข้อมูล/ข้อจำกัด — คลิกกราฟเพื่อเปิดหน้าวิกิที่เกี่ยวข้องได้, รองรับธีมมืด/สว่างและหน้าจอแคบ
- ข้อมูลที่ UI ใช้ (หน้า + ลิงก์ + สถิติ + ข้อมูลแดชบอร์ด/แผนที่) สร้างอัตโนมัติที่ `ui/data.js` โดย `scripts/build_wiki.py` (`build_dashboard_payload`) — ทุกตัวเลขในแดชบอร์ดเป็นจำนวนรายงานหลัง dedupe ด้วย `eid` ไม่ใช่จำนวนเหตุการณ์จริง และ `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที
- เปิดผ่าน local server ก็ได้: `python -m http.server 8080` แล้วไปที่ `http://localhost:8080/ui/`
- **Deploy (static):** push ขึ้น GitHub repo สาธารณะ (`.gitignore` ตัดข้อมูลดิบ `data/incidents/*.csv` และ `derived/` ที่มี PII/ไฟล์ใหญ่แล้ว — อีเมลผู้รายงานใน `wiki/overview.md` ถูก mask ก่อน publish) แล้วต่อ **Cloudflare Pages** (หรือ Netlify): Build command เว้นว่าง, Build output directory = `ui` — `ui/_headers` ตั้ง cache ให้แล้ว; ใช้ hash routing จึงไม่ต้องมี rewrite rule

## โครงสร้างโปรเจกต์
```text
data/incidents/event2026.csv          # raw (symlink) — ห้ามแก้
scripts/build_wiki.py                 # ETL + wiki generator + ui/data.js
scripts/data/thailand_provinces.geojson
ui/
  index.html styles.css app.js        # static UI (reader + Obsidian-like graph + dashboard)
  vendor/                             # d3.min.js, marked.min.js, echarts.min.js (bundled)
  data.js                             # generated: pages + link graph + summary + charts (dashboard/map)
derived/
  incidents_clean.parquet             # ตารางหลัก 68,012 แถว
  incidents_clean.csv.gz
  stats.json                          # ค่าสรุปทั้งหมด
  README.md
wiki/
  index.md overview.md schema.md hotspots.md queries.md sources.md log.md
  types/       index.md + 18 ประเภท
  provinces/   index.md + 77 จังหวัด + unknown
  months/      index.md + 11 เดือน
llms.txt  AGENTS.md  README.md
```

## สร้างใหม่
```bash
pip install pandas numpy geopandas pyarrow
python scripts/build_wiki.py
# หรือระบุไฟล์อื่น
python scripts/build_wiki.py --input data/incidents/event2026.csv
```
สคริปต์จะเขียนทับ `derived/` และ `wiki/` (ยกเว้น `wiki/notes/`), อัปเดต `ui/data.js`, `README.md`, `llms.txt`, `AGENTS.md` และเพิ่มบันทึกใน `wiki/log.md` — ไฟล์ `ui/index.html`, `ui/app.js`, `ui/styles.css` เป็น static ที่แก้มือได้และไม่ถูกเขียนทับ

## ข้อจำกัดสำคัญ (อ่านก่อนใช้ตัวเลข)
1. **จำนวนรายงาน ≠ จำนวนเหตุการณ์จริง** — หนึ่งเหตุการณ์มีหลายรายการได้ (รายงานใหม่ + 'คืบหน้า') และข้อมูลไม่ได้สุ่มตัวอย่าง
2. **`stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที** — ใช้ `start` วิเคราะห์เวลาและอย่าตีความ `duration_min` เป็นระยะเวลาจริง
3. ข้อมูลครอบคลุม ม.ค.–พ.ย. 2026 เท่ากับ 11 เดือน (ไม่ครบปี)
4. จังหวัดมาจาก spatial join กับขอบเขตจังหวัดแบบ simplified; 123 รายการระบุจังหวัดไม่ได้
5. รหัสประเภท/ชื่อประเภทและ hotspot อนุมานจากข้อความในหัวเรื่องอัตโนมัติ รหัส 1–15 เทียบกับ `scripts/data/event_code.csv` ได้

รายละเอียดเพิ่มเติม: [wiki/schema.md](wiki/schema.md), [wiki/sources.md](wiki/sources.md), [wiki/queries.md](wiki/queries.md)
