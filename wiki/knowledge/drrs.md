---
page_type: "knowledge"
pillar: "knowledge"
generated: false
status: "draft"
updated: "2026-12-29"
---

# Dynamic Road Risk Score (DRRS) v3.2 — ทฤษฎีและการนำไปใช้จริง

> **สถานะ:** ร่างโดย AI จาก paper ฉบับ v3.2 (กันยายน 2569) และโค้ดจริงของ 3 โปรเจกต์ รอผู้เขียนตรวจ

**สรุป:** DRRS วินิจฉัยความเสี่ยงถนนช่วงละ 100 เมตรด้วยเลนส์ที่แยกจากกัน แต่ละเลนส์คงหน่วยเดิมไว้ ไม่รวมเป็นคะแนนเดียว v3.2 เพิ่มการคัดกรองช่วงถนนที่ยังไม่มีคะแนนดาว (หน้า 1–3) ส่วนการนำไปใช้จริงประกอบด้วย 3 โปรเจกต์ต่อกัน — **ThaiRAP** สร้าง iRAP Star Rating (เลนส์ 1), **iTIC_FCD** คำนวณ Speed Risk (เลนส์ 2) จาก raw GPS probe, **drrs-platform-v3-2** ดึงอุบัติเหตุ iTIC มาคำนวณ NKDE (เลนส์ 3) แล้ว diagnose เป็น pattern + ESG report หน้านี้เป็นที่เดียวที่รวมทั้งทฤษฎีและรายละเอียด implementation (ไฟล์ ฟังก์ชัน ค่าคงที่ จุดเชื่อมต่อ)

## ทำไมไม่รวมเป็นคะแนนเดียว

การรวมคะแนนทำให้ความหมายของหน่วยเดิมบิดเบือน สูตรแบบคูณยุบเป็นศูนย์เมื่อตัวแปรใดเป็นศูนย์ มองไม่ออกว่าสาเหตุคืออะไร และปนผลจำลองกับสภาพจริง (หน้า 3)

## สี่เลนส์

| เลนส์ | คำถาม | ข้อมูลและตัววัด |
| --- | --- | --- |
| 1 โครงสร้างถนน | ถนนเป็นอย่างไร | ThaiRAP/iRAP คะแนนดาว 1.0–5.0 (ตั้งแต่ 3.0 ถือว่าปลอดภัยเชิงโครงสร้าง) |
| 2 พฤติกรรม | คนใช้ถนนอย่างไร | ข้อมูล probe ของ iTIC รายชั่วโมง |
| 3 ประวัติอุบัติเหตุ | เคยเกิดอะไร | ข้อมูล RVP ด้วย Network KDE |
| 4 ผลการแก้ไข | ถ้าแก้แล้วดีขึ้นแค่ไหน | จำลองด้วย SUMO เมื่อต้องการ |

## สูตรหลัก

### เลนส์ 1: โครงสร้างถนน

คะแนน Star Rating 1.0–5.0 จาก ThaiRAP/iRAP ราย 100 ม. — แหล่งผลประเมินของกรมทางหลวงดูที่ [ThaiRAP — Star Rating และผลประเมินของกรมทางหลวง (HSMS)](thairap.md)

### เลนส์ 2: Speed Risk (หน้า 4)

- ความไม่เสถียรของการไหล CI = σv / Vmean
- ความเร็วเกินกำหนด OR = max(0, (V85 − Vlimit) / Vlimit)
- SR = min(1.0, 0.4·CI + 0.6·OR) โดย SR > 0.5 ถือว่าพฤติกรรมเสี่ยงสูง

### เลนส์ 3: Crash Legacy (หน้า 4–6)

- CL = Σ [น้ำหนักความรุนแรง × K(d, h) × e^(−0.30 × อายุเป็นปี)]
- K(d, h) = 15/16 × (1 − (d/h)²)² เมื่อ d ≤ h มิฉะนั้นเป็น 0 โดย d วัดตามแนวถนน
- น้ำหนัก: เสียชีวิต 5.0, บาดเจ็บสาหัส 3.0, บาดเจ็บเล็กน้อย 1.0, ทรัพย์สินเสียหาย 0.5

| ชั้นถนน | bandwidth h | ระยะตั้งฉากที่ยอมรับ |
| --- | --- | --- |
| มอเตอร์เวย์ / ทางด่วน | 800 ม. | 80 ม. |
| สายหลัก | 500 ม. | 50 ม. |
| ท้องถิ่น / ในเมือง | 200 ม. | 30 ม. |

### เลนส์ 4 (หน้า 6)

นับความขัดแย้งเมื่อ TTC < 1.5 วินาที หรือ PET < 2.0 วินาที แล้วเทียบร้อยละการเปลี่ยนแปลงก่อนและหลังแก้ไข — ใช้ SUMO เป็นเครื่องมือจำลอง ดู [Digital Twin และ SUMO](digital-twin-sumo.md)

## การวินิจฉัย (หน้า 8)

| รูปแบบ | คะแนนดาว | SR | CL | แนวทาง |
| --- | --- | --- | --- | --- |
| Critical Hazard Zone | ต่ำกว่า 3 | สูง | สูง | แก้โครงสร้างและบังคับใช้กฎหมาย |
| Behavior Watch | 3 ขึ้นไป | สูง | ใดก็ได้ | ควบคุมความเร็ว |
| Confirmed Structural Risk | ต่ำกว่า 3 | ปกติ | สูง | ปรับปรุงไหล่ทางและราวกั้น |
| Structural Blind Spot | ต่ำกว่า 3 | ปกติ | ปกติ | ใส่ในแผนลงทุน |
| Safe Reference Point | 3 ขึ้นไป | ปกติ | ปกติ | ติดตามต่อเนื่อง |
| Needs Review | 3 ขึ้นไป | ปกติ | สูง | ทบทวนปัจจัยที่ยังไม่ได้วัด |

"สูง" หมายถึงมากกว่า 0.5

**ยังไม่มีคะแนนดาว (หน้า 7, 9):** Priority Review เมื่อ SR หรือ CL สูง ควรเร่งสำรวจและเริ่มบังคับใช้ได้ ส่วน Monitoring เมื่อทั้งสองค่าปกติ ให้เข้าคิวสำรวจตามปกติ

## ตัวชี้วัดรวมและ ESG (หน้า 6, 9–10)

Fleet Safety Score ให้คะแนน 0–100 จาก Speed Risk ถ่วงน้ำหนักด้วยระยะทาง (VKT): `FSS = 100 − Σ(SR·VKT) / Σ(VKT)` (ยืนยันจาก PDF หน้า 6 — ช่วง 0–100 เฉพาะ segment ที่มี FCD) ชั้น A คือ 85 ขึ้นไปและไม่มี VKT ในช่วงวิกฤต ชั้น B คือ 70 ขึ้นไป รายงาน ESG เชื่อมกับ ISO 39001, GRI 403-9, SASB และ SDG 3.6 ข้อมูลที่ไม่มีต้องแสดงเป็น "ไม่มี" ห้ามเดาค่า

## การนำไปใช้จริง (Implementation)

### Pipeline

```
[ThaiRAP]                         [iTIC_FCD]                        [iTIC RAIS API]
fetch ViDA broker                 tcp.log.*.bz2 (NMEA GPRMC)        /accidents (api.js)
      │                                   │                                │
vida_star_ratings_*.json          sr_aggregate_*.json              อุบัติเหตุตามพื้นที่/ช่วงเวลา
      │                                   │                                │
      └──────────────┬────────────────────┴────────────────────────────────┘
                     ▼
        [drrs-platform-v3-2]  OSM/Overpass → segments ~100 ม.
        Lens 1 star (import) · Lens 2 SR (import) · Lens 3 NKDE (คำนวณในแอป)
                     ▼
        diagnosePattern() → 6 pattern + Not Yet Assessed (triage)
                     ▼
        ESG layer (FSS, VKT exposure, รายงาน 56-1)
```

### ที่อยู่โปรเจกต์และสถานะ

| โปรเจกต์ | path (local) | remote / commit | หมายเหตุ |
| --- | --- | --- | --- |
| drrs-platform-v3-2 | `…\ITS\ZBS\drrs-platform-v3-2` | `https://github.com/pprathom/drrs-platform-v3.git` — commit `68b4539` | Vite/JS; ไม่มีไฟล์ LICENSE |
| ThaiRAP | `…\ITS\ZBS\ThaiRAP` | ไม่ใช่ git repo | Python + `venv`; มี `.env` (credential — ห้ามคัดลอก) |
| iTIC_FCD | `…\ITS\ZBS\iTIC_FCD` | ไม่ใช่ git repo | Python; มี SSH key files (`iTIC_*key*`) — ห้ามคัดลอก |

### 1) drrs-platform-v3-2 — ตัวคำนวณและ diagnose

แอป web (Vanilla JS ES Modules + Vite) เปิด audit zone (center + รัศมี + reference timestamp) ดึง OSM ผ่าน Overpass → slice ~100 ม. → ให้คะแนน 3 เลนส์ → diagnose → export รายงาน ESG

| ไฟล์ | หน้าที่ |
| --- | --- |
| `calculations.js` | Math engine: NKDE, Speed Risk, VRU/temporary multipliers, `diagnosePattern`, sub-state triage, FSS, percentile |
| `app.js` | UI state, Leaflet map, OSM segmentation, crash→segment assignment, import handlers |
| `api.js` | iTIC RAIS API client (auth, pagination, severity mapping, bbox filter) |
| `esg.js` / `esg-config.js` / `esg-report.js` | ESG KPI layer v4.1.1 + รายงาน SEC 56-1 (pure consumers ของ DRRS output) |
| `geo-province.js` / `province-codes.js` | resolve audit center → DOPA province code |
| `tests/` | `node --test tests/*.test.js` — `calculations.test.js`, `esg.test.js` (`npm test`) |
| `AGENTS.md` | บันทึก design decisions ของโค้ด (อ่านก่อนแก้) |
| `docs/DRRS_v4_ESG_REPORT_UPGRADE.md` | เอกสาร ESG report upgrade |

#### ค่าคงที่ใน `calculations.js`

| ค่าคงที่ | ค่า | บรรทัด |
| --- | --- | --- |
| `BANDWIDTH_DEFAULTS` | A = 0.8 km, B = 0.5 km, C = 0.2 km | 12 |
| `PERP_OFFSET_DEFAULTS` | A = 0.08 km (80 ม.), B = 0.05 km (50 ม.), C = 0.03 km (30 ม.) | 24 |
| `CONSTANTS.F_MAX` | 500 (VRU flow สูงสุด) | 30 |
| `CONSTANTS.DECAY_RATE` | 0.30 /ปี | 30 |
| `DEFAULT_PATTERN_THRESHOLDS` | `star` 3.0, `speedRisk` 0.5, `crashLegacy` 0.5 (ปรับได้ด้วย slider ในแอป) | 281 |

#### ฟังก์ชันหลัก (`calculations.js`)

| ฟังก์ชัน | หน้าที่ | บรรทัด |
| --- | --- | --- |
| `calculateCongestionInstability(stdDevSpeed, meanSpeed)` | CI = σv / Vmean | 38 |
| `calculateOverspeedRisk(v85, speedLimit)` | OR = max(0, (V85 − limit)/limit) | 43 |
| `calculateSpeedRisk(ci, or)` | SR = min(1.0, 0.4·CI + 0.6·OR) | 52 |
| `calculateVRUMultiplier(fPeds, fMax)` | ตัวคูณตามปริมาณคนเดินเท้า (ไม่อยู่ใน paper) | 57 |
| `calculateTemporaryMultiplier(tw, tcon, tinc)` | ตัวคูณสภาพชั่วคราว (ไม่อยู่ใน paper) | 63 |
| `quarticKernel(d, h)` | (15/16)(1 − (d/h)²)² เมื่อ d ≤ h | 70 |
| `getCrashSeverityWeight(severity)` | น้ำหนักความรุนแรง | 76 |
| `projectPointToPolyline(point, polylinePts)` | project crash ลง centerline | 109 |
| `getCrashDistanceToSegment(crash, segment, maxPerpOffsetKm)` | ระยะตามแนวถนน + ตัดถ้านอก tolerance | 196 |
| `calculateCrashLegacy(...)` | NKDE **ไม่บวก `+1`** (เจตนา) | 239 |
| `calculatePercentile(values, p)` | percentile threshold mode | 304 |
| `diagnosePattern(star, speedRisk, crashCount, thresholds)` | 6 pattern + `NOT_ASSESSED` | 328 |
| `diagnoseSubState(pattern, speedRisk, crashCount, thresholds)` | `PRIORITY_REVIEW` / `MONITORING` | 480 |
| `calculateFleetSafetyScore(segments)` | FSS = 100 − Σ(SR·VKT)/ΣVKT | 528 |

#### ชื่อ pattern ในโค้ด ↔ เอกสาร

| key ในโค้ด | ชื่อใน paper v3.2 |
| --- | --- |
| `COMPLEX` | Critical Hazard Zone |
| `BEHAVIOR_DRIVEN` | Behavior Watch |
| `INFRA_DRIVEN` | Confirmed Structural Risk |
| `LATENT_RISK` | Structural Blind Spot |
| `MONITOR` | Needs Review |
| `BEST_PRACTICE` | Safe Reference Point |
| `NOT_ASSESSED` | Not Yet Assessed (+ sub-states `PRIORITY_REVIEW`, `MONITORING`) |

#### จุดต่างจาก paper / สิ่งที่ paper ไม่ได้เขียน

- แอปทำ **3 เลนส์** (ThaiRAP, FCD SR, NKDE) — **ไม่มี SUMO (Lens 4)** ในตัวแอป
- `calculateCrashLegacy()` **ไม่บวก `1 +`** ตามสูตรเอกสาร (ถ้าบวก จะทำให้ `crashLegacy > 0.5` จริงทุกช่วง และ `BEST_PRACTICE`/`LATENT_RISK` ใช้ไม่ได้) — ยืนยันเจตนาไว้ใน `AGENTS.md` และ docstring
- มี **VRU multiplier** และ **temporary-conditions multiplier** ซึ่งไม่อยู่ใน paper v3.2
- มีโหมด **percentile-based crash threshold** ต่อ stratum (`calibrateCrashThresholds`, `getCrashThresholdFor`)
- distance เป็น **arc-length ตาม way เดียว ไม่ route ข้ามแยก** (scope limitation โดยเจตนา)
- crash นอก perp tolerance ถูก **ตัดทิ้ง** (ไม่ down-weight, ไม่ fallback straight-line); ค่า offset เฉลี่ยจริง ~596 ม. ในข้อมูล iTIC

#### ข้อควรรู้เรื่อง API (`api.js`, `AGENTS.md`)

- Base URL ต้องลงท้าย `/accidents` → `https://api.iticfoundation.org/accidents` (endpoint `/auth/login`, `/get_list`)
- login เป็น `application/x-www-form-urlencoded` (ไม่ใช่ JSON)
- ช่วงวันที่ที่ API รับ: `2023-01-01` ถึง `2025-12-31` (นอกช่วงคืน 0 records เงียบ ๆ); default lookback 2 ปี
- ต้อง paginate (`total` field); single page อาจถูก cap
- schema: `location: [lon, lat]` (array), `datetime`, severity derive จาก `death` + `injured` (ไม่ใช่ string field)
- `wayId` เทียบด้วย `String(a) === String(b)` — object key เป็น string แต่ `segment.wayId` เป็น number (เคยทำ C เป็น 0 ทั้งหมด)
- ผูก audit center กับ province ด้วย point-in-polygon (`public/data/thailand-provinces.geojson`) → query อุบัติเหตุตามจังหวัด

#### วิธีรัน / ตรวจ

```bash
npm install
npm run dev        # dev server (มี proxy /itic-api ใน vite.config.js)
npm test           # node --test tests/*.test.js
npx esbuild app.js --bundle=false   # ตรวจ syntax (node -c ไม่พอ)
```

### 2) ThaiRAP — สร้าง iRAP Star Rating (เลนส์ 1)

ดึง Star Rating จาก **iRAP ViDA API ผ่าน ThaiRAP broker** (SDK อยู่ที่ `irap_vida/`)

> ผลประเมิน Star Rating ของ **กรมทางหลวง (HSMS)** และตัวเลขสถิติจาก ThaiRAP อยู่ในหน้า [ThaiRAP — Star Rating และผลประเมินของกรมทางหลวง](thairap.md)

| ไฟล์ | หน้าที่ / ผลลัพธ์ |
| --- | --- |
| `fetch_vida_star_ratings.py` | ดึงทุก dataset → `vida_star_ratings_all.json` |
| `fetch_BKK_dataset.py` | เฉพาะกทม. (lat 13.5–14.0, lon 99.9–101.0) → `vida_star_ratings_bkk.json` |
| `fetch_dataset.py` | แสดง dataset ทั้งหมดที่เข้าถึงได้ |
| `fetch_vida_connection.py`, `test_vida_connection.py` | ทดสอบ/ debug การเชื่อมต่อ |
| `fetch_vida_with_geometry.py`, `generate_thai_map.py` | ดึงพร้อม geometry / สร้างแผนที่ HTML |
| `vida_star_ratings_geometry.json`, `Thai_star_rating_map.html`, `bangkok_star_rating_map.html` | ไฟล์ geometry/แผนที่ (ผลพลอยได้) |

- env ที่ต้องมี (ชื่อเท่านั้น): `VIDA_BROKER_ID`, `VIDA_API_KEY`, `VIDA_PRIVATE_KEY` — อยู่ใน `.env` ของโฟลเดอร์ (ห้ามคัดลอกเข้า wiki)
- output JSON: `{ meta: { source, dataset_ids, dataset_bboxes, point_count }, points: [ { lon, lat, car_star_rating, dataset_id, location_id } ] }`
- auto-detect key DSR: `car_before_dsr`, `car_dsr`, `car_after_dsr`, `car_star_rating`
- dedupe ข้าม dataset ด้วย `location_id`; dataset ใหม่ถูกดึงอัตโนมัติ
- **เข้า DRRS:** import ผ่านปุ่ม Import iRAP Star Rating → `matchStarRatingsToSegments(vidaPoints, state)` (`app.js` ~1422, handler ~2525) จับคู่ point กับ segment ของ audit area; reset ได้ด้วยปุ่ม Reset iRAP Data

### 3) iTIC_FCD — คำนวณ Speed Risk (เลนส์ 2) จาก FCD

สคริปต์ Python แปลง raw GPS probe (gigabytes) เป็นตาราง SR ราย `(segment, hour)`

| ไฟล์ | หน้าที่ |
| --- | --- |
| `compute_sr.py` | หลัก: parse log GPRMC → จับคู่กับชิ้นถนน 100 ม. (KD-Tree) → คำนวณ SR ต่อ (segment, hour) |
| `merge_segments.py` | รวม `drrs_segments_reference_*.geojson` หลายโซน (คีย์ `(way_id, chunk_index)`, เตือน centroid conflict > 15 ม.) |
| `drrs_segments_reference_*.geojson` | ไฟล์อ้างอิงถนนที่ export จาก DRRS app (Chula 8 km, Pattaya 8 km, Rangsit 8 km, North BKK, Phuket 8 km) |
| `sr_aggregate_*.json` | ผลลัพธ์ SR พร้อม import กลับ DRRS |

- command หลัก: `python compute_sr.py --input-glob "tcp.log.*.bz2" --segments-geojson <ref>.geojson [--start --end --output --workers]`
- raw log: 1 บรรทัด = 1 ping (`imei=...&rmc=$GPRMC,...`), NMEA DMS → decimal, เวลา UTC → เวลาไทย (UTC+7), ใช้เฉพาะ `Status=A`
- ค่าคงที่ในโค้ด (`compute_sr.py`): `MATCH_RADIUS_METERS = 50.0`, `MIN_PINGS_PER_BUCKET = 20`, `CHUNK_SIZE = 50_000`, `EXCLUDE_ZERO_SPEED = True`, `SPEED_CLIP_MAX_KMH = 180.0`, `CI_WEIGHT = 0.4`, `OR_WEIGHT = 0.6`, `ICT_OFFSET = UTC+7`, `MIN_VALID_YEAR = 2015`, `OUTLIER_DATE_MIN_SHARE_PCT = 0.5`
- สูตร: `CI = v_std/v_mean`, `OR = max(0, (v85 − limit)/limit)`, `SR = 0.4·CI + 0.6·OR` (บรรทัด ~421) — **ไม่ cap ที่ 1.0** ต่างจาก `calculateSpeedRisk()` ใน `calculations.js` ที่ `min(1.0, …)`; bucket ที่ ping < `MIN_PINGS_PER_BUCKET` ไม่ออกผล และ segment ที่ไม่มี speed limit ถูก skip (ไม่เดา)
- output: `meta` (date range, total lines/pings, `segment_coverage`) + `sr_by_segment_hour: [{ segment_key: "{way_id}_{chunk_index}", hour_of_day, n_pings, v_mean_kmh, v85_kmh, speed_limit_kmh, CI, OR, SR }]`
- ข้อควรระวังจาก README: README เขียน `MIN_PINGS_PER_BUCKET` เริ่มต้น 5 แต่โค้ดตั้ง 20 — ยึดค่าจากโค้ด; ต้องใช้ GeoJSON อ้างอิงชุดเดียวกับ DRRS (ห้าม chunk เองด้วยโค้ดอื่น); manual run ไม่ใช่ cron
- **เข้า DRRS:** Import SR Data → `sr_aggregate_*.json` (handler `btn-import-sr-data` / `import-sr-file-input` ใน `app.js` ~2345); merge เข้ากับข้อมูลเดิม, Reset SR Data ล้างได้

### กติกาการดูแลหน้านี้ (ปรับที่เดียว)

- ถ้ามีการเปลี่ยน path, commit, ชื่อฟังก์ชัน/บรรทัด, ค่าคงที่ หรือวิธี import → **แก้หน้านี้ที่เดียว** แล้วอัปเดต `updated:` ด้านบน
- ถ้าเปลี่ยน **สูตร** ให้แก้คู่กันทั้งหัวข้อ "สูตรหลัก" และหัวข้อ implementation ในหน้านี้
- ห้ามใส่ค่า secret (`.env`, private key, API key, SSH key) ลงในวิกิ
- บันทึกการแก้ใน [log.md](../log.md)

## ประเด็นรอผู้เขียนยืนยัน

- ตารางวินิจฉัยยังไม่ครอบคลุมกรณีดาวต่ำกว่า 3, SR สูง และ CL ปกติ
- ~~สูตร Fleet Safety Score ในหน้า 6 ต้องตรวจตัวคูณ~~ — ยืนยันจาก PDF หน้า 6 แล้ว: `FSS = 100 − Σ(SR·VKT) / ΣVKT` (ช่วง 0–100, เฉพาะ segment ที่มี FCD)

## หน้าที่เกี่ยวข้อง

- [ThaiRAP — Star Rating และผลประเมินของกรมทางหลวง (HSMS)](thairap.md)
- [Digital Twin และ SUMO](digital-twin-sumo.md)
- [การแก้จุดเสี่ยงของกรุงเทพมหานคร](../topics/bma-blackspots.md)
- [iTIC Accidents API](accidents-api.md)
- [RAIS](rais.md)
- [จุดเสี่ยงจาก Accidents API](../datasets/accidents-api/blackspots.md)
- [องค์ความรู้ทั้งหมด](index.md)
- [หน้าแรกของวิกิ](../index.md)

## แหล่งอ้างอิง

- Passakon Prathombutr, *Dynamic Road Risk Score (DRRS) v3.2*, ITIC, กันยายน 2569 — [ฉบับเต็ม (PDF)](https://github.com/pprathom/iTICwiki/blob/main/sources/drrs/DRRS_v3.2.pdf)
- โค้ด: `drrs-platform-v3-2` (`https://github.com/pprathom/drrs-platform-v3.git` commit `68b4539`), `ThaiRAP`, `iTIC_FCD`
