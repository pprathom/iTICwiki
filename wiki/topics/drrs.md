---
page_type: "topic"
generated: false
status: "draft"
updated: "2026-12-29"
---

# Dynamic Road Risk Score (DRRS) v3.2

> **สถานะ:** ร่างโดย AI จาก paper ฉบับ v3.2 (กันยายน 2569) รอผู้เขียนตรวจ

**สรุป:** DRRS วินิจฉัยความเสี่ยงถนนช่วงละ 100 เมตรด้วยเลนส์ที่แยกจากกัน แต่ละเลนส์คงหน่วยเดิมไว้ ไม่รวมเป็นคะแนนเดียว v3.2 เพิ่มการคัดกรองช่วงถนนที่ยังไม่มีคะแนนดาว (หน้า 1–3)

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

นับความขัดแย้งเมื่อ TTC < 1.5 วินาที หรือ PET < 2.0 วินาที แล้วเทียบร้อยละการเปลี่ยนแปลงก่อนและหลังแก้ไข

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

Fleet Safety Score ให้คะแนน 0–100 จาก Speed Risk ถ่วงน้ำหนักด้วยระยะทาง (VKT) ชั้น A คือ 85 ขึ้นไปและไม่มี VKT ในช่วงวิกฤต ชั้น B คือ 70 ขึ้นไป รายงาน ESG เชื่อมกับ ISO 39001, GRI 403-9, SASB และ SDG 3.6 ข้อมูลที่ไม่มีต้องแสดงเป็น "ไม่มี" ห้ามเดาค่า

## การนำไปใช้จริง (implementation)

รายละเอียดไฟล์ ฟังก์ชัน ค่าคงที่ และจุดเชื่อมต่อทั้งหมดอยู่ที่ **[DRRS Platform — การนำไปใช้จริง](../knowledge/drrs-platform.md)** (ปรับที่เดียว)

| เลนส์ | โปรเจกต์ที่สร้างข้อมูล | ไฟล์ที่ import เข้า DRRS |
| --- | --- | --- |
| 1 Star Rating | **ThaiRAP** — `fetch_vida_star_ratings.py` → `vida_star_ratings_*.json` | Import iRAP Star Rating (`matchStarRatingsToSegments`) |
| 2 Speed Risk | **iTIC_FCD** — `compute_sr.py` → `sr_aggregate_*.json` | Import SR Data |
| 3 Crash Legacy | **drrs-platform** — ดึง iTIC RAIS API + คำนวณ NKDE ในแอป | คำนวณใน `calculations.js` |
| 4 SUMO | ไม่ได้ implement ในแอป | — |

**จุดต่างระหว่างเอกสารกับโค้ดที่ใช้งานจริง:** แอปทำ 3 เลนส์ (ไม่มี SUMO) · `calculateCrashLegacy()` ไม่บวก `1 +` (เจตนา — ดู [DRRS Platform](../knowledge/drrs-platform.md)) · `DEFAULT_PATTERN_THRESHOLDS = {star 3.0, speedRisk 0.5, crashLegacy 0.5}` · pattern key ในโค้ดคือ `COMPLEX`, `BEHAVIOR_DRIVEN`, `INFRA_DRIVEN`, `LATENT_RISK`, `MONITOR`, `BEST_PRACTICE`, `NOT_ASSESSED` (+ `PRIORITY_REVIEW`, `MONITORING`) · iTIC_FCD ไม่ cap SR ที่ 1.0 (ต่างจาก `calculateSpeedRisk`)

## ประเด็นรอผู้เขียนยืนยัน

- ตารางวินิจฉัยยังไม่ครอบคลุมกรณีดาวต่ำกว่า 3, SR สูง และ CL ปกติ
- ~~สูตร Fleet Safety Score ในหน้า 6 ต้องตรวจตัวคูณ~~ — ยืนยันจาก PDF หน้า 6 แล้ว: `FSS = 100 − Σ(SR·VKT) / Σ(VKT)` (ช่วง 0–100, เฉพาะ segment ที่มี FCD)

## หน้าที่เกี่ยวข้อง

- [DRRS Platform — การนำไปใช้จริง (ThaiRAP / iTIC_FCD / drrs-platform)](../knowledge/drrs-platform.md)
- [ThaiRAP — Star Rating และผลประเมินของกรมทางหลวง (HSMS)](../knowledge/thairap.md)
- [Digital Twin และ SUMO](digital-twin-sumo.md)
- [การแก้จุดเสี่ยงของกรุงเทพมหานคร](bma-blackspots.md)
- [RAIS](../knowledge/rais.md)

## แหล่งอ้างอิง

Passakon Prathombutr, *Dynamic Road Risk Score (DRRS) v3.2*, ITIC, กันยายน 2569 — [ฉบับเต็ม (PDF)](https://github.com/pprathom/iTICwiki/blob/main/sources/drrs/DRRS_v3.2.pdf)
