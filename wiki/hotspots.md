---
page_type: "hotspots"
generated: true
records: 68012
updated: "2026-12-28"
source: "derived/stats.json"
---

# สถานที่/เส้นทางที่พบบ่อยที่สุด (Hotspots)

> **สรุปสั้น:** ตารางนี้จัดอันดับสถานที่/เส้นทางจากส่วนที่เหลือของหัวเรื่องหลังตัดคำนำหน้าประเภทเหตุการณ์ (เช่น 'อุบัติเหตุ', 'รถเสีย', 'น้ำท่วม') และปรับให้เป็นมาตรฐาน (ตัดทิศทาง ขาเข้า/ขาออก, ตัดวงเล็บชื่อถนนอื่น, ยุบเลขทางหลวง)

- คำนวณจาก 68,012 เหตุการณ์หลัง dedupe; รายการที่ไม่มีชื่อสถานที่ในหัวเรื่อง (2,968 รายการ) ไม่ถูกนับ
- เป็นการนับ *จำนวนรายการที่รายงาน* ไม่ใช่จำนวนเหตุการณ์ไม่ซ้ำกันทางกายภาพ และสะท้อนความครอบคลุมของผู้รายงาน
- ดูค่าดิบทั้งหมดได้ใน `derived/stats.json` (คีย์ `top_hotspots`, 100 อันดับ) หรือคอลัมน์ `hotspot` ใน `derived/incidents_clean.parquet`

| อันดับ | สถานที่/เส้นทาง | จำนวน | สัดส่วน | ประเภทเด่น | จังหวัดเด่น |
| --- | --- | --- | --- | --- | --- |
| 1 | ถนนพหลโยธิน | 977 | 1.4% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 2 | ถนนราชพฤกษ์ | 787 | 1.2% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 3 | หาดใหญ่ | 707 | 1.0% | [อุบัติเหตุ](types/accident.md) | [สงขลา](provinces/songkhla.md) |
| 4 | ถนนวิภาวดีรังสิต | 702 | 1.0% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 5 | ถนนสุขุมวิท | 684 | 1.0% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 6 | ถนนรัชดาภิเษก | 607 | 0.9% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 7 | ถนนเพชรเกษม | 603 | 0.9% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 8 | ถนนกาญจนาภิเษก | 597 | 0.9% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 9 | ทางหลวง 304 | 561 | 0.8% | [น้ำท่วม](types/flooding.md) | [ฉะเชิงเทรา](provinces/chachoengsao.md) |
| 10 | ถนนบรมราชชนนี | 495 | 0.7% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 11 | ถนนพระราม 2 | 475 | 0.7% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 12 | ทางหลวง 1 | 468 | 0.7% | [น้ำท่วม](types/flooding.md) | [สระบุรี](provinces/saraburi.md) |
| 13 | ในเมือง | 437 | 0.6% | [อุบัติเหตุ](types/accident.md) | [ขอนแก่น](provinces/khon-kaen.md) |
| 14 | ถนนเทพรัตน | 418 | 0.6% | [อุบัติเหตุ](types/accident.md) | [สมุทรปราการ](provinces/samut-prakan.md) |
| 15 | แสมดำ | 380 | 0.6% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 16 | ถนนงามวงศ์วาน | 349 | 0.5% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 17 | ถนนศรีนครินทร์ | 341 | 0.5% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 18 | ทางหลวง 33 | 339 | 0.5% | [น้ำท่วม](types/flooding.md) | [ปราจีนบุรี](provinces/prachin-buri.md) |
| 19 | ทางหลวง 12 | 336 | 0.5% | [น้ำท่วม](types/flooding.md) | [พิษณุโลก](provinces/phitsanulok.md) |
| 20 | ทางหลวง 4057 | 334 | 0.5% | [น้ำท่วม](types/flooding.md) | [นราธิวาส](provinces/narathiwat.md) |
| 21 | ถนนสุขสวัสดิ์ | 327 | 0.5% | [อุบัติเหตุ](types/accident.md) | [สมุทรปราการ](provinces/samut-prakan.md) |
| 22 | มะขามคู่ | 320 | 0.5% | [อุบัติเหตุ](types/accident.md) | [ระยอง](provinces/rayong.md) |
| 23 | ถนนมอเตอร์เวย์สายกรุงเทพ-ชลบุรี | 315 | 0.5% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 24 | ทางหลวง 3076 | 304 | 0.4% | [น้ำท่วม](types/flooding.md) | [ปราจีนบุรี](provinces/prachin-buri.md) |
| 25 | ถนนแจ้งวัฒนะ | 302 | 0.4% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 26 | ทางหลวง 3481 | 299 | 0.4% | [น้ำท่วม](types/flooding.md) | [ปราจีนบุรี](provinces/prachin-buri.md) |
| 27 | ทางหลวง 323 | 277 | 0.4% | [น้ำท่วม](types/flooding.md) | [กาญจนบุรี](provinces/kanchanaburi.md) |
| 28 | ถนนรามอินทรา | 276 | 0.4% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 29 | อ้อมน้อย | 255 | 0.4% | [อุบัติเหตุ](types/accident.md) | [สมุทรสาคร](provinces/samut-sakhon.md) |
| 30 | ถนนลาดพร้าว | 253 | 0.4% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 31 | เนินพระ | 252 | 0.4% | [อุบัติเหตุ](types/accident.md) | [ระยอง](provinces/rayong.md) |
| 32 | ถนนพระราม 3 | 247 | 0.4% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 33 | บางมด | 238 | 0.3% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 34 | ถนนรามคำแหง | 232 | 0.3% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 35 | ทางหลวง 3 | 231 | 0.3% | [น้ำท่วม](types/flooding.md) | [ระยอง](provinces/rayong.md) |
| 36 | ถนนจรัญสนิทวงศ์ | 217 | 0.3% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 37 | ถนนพระราม 4 | 217 | 0.3% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 38 | ทางพิเศษสายบางพลี - สุขสวัสดิ์ | 211 | 0.3% | [อุบัติเหตุ](types/accident.md) | [สมุทรปราการ](provinces/samut-prakan.md) |
| 39 | บ้านกลาง | 207 | 0.3% | [อุบัติเหตุ](types/accident.md) | [ลำพูน](provinces/lamphun.md) |
| 40 | เชิงเนิน | 202 | 0.3% | [อุบัติเหตุ](types/accident.md) | [ระยอง](provinces/rayong.md) |
| 41 | ถนนมิตรภาพ | 198 | 0.3% | [อุบัติเหตุ](types/accident.md) | [นครราชสีมา](provinces/nakhon-ratchasima.md) |
| 42 | ถนนเพชรบุรี | 193 | 0.3% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 43 | บางปะกอก | 193 | 0.3% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 44 | ทางพิเศษเฉลิมมหานคร | 189 | 0.3% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 45 | ถนนพระราม 9 | 178 | 0.3% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 46 | ถนนรัตนาธิเบศร์ | 178 | 0.3% | [อุบัติเหตุ](types/accident.md) | [นนทบุรี](provinces/nonthaburi.md) |
| 47 | ถนนเทพารักษ์ | 174 | 0.3% | [อุบัติเหตุ](types/accident.md) | [สมุทรปราการ](provinces/samut-prakan.md) |
| 48 | ถนนสุวินทวงศ์ | 169 | 0.2% | [เพลิงไหม้](types/fire.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 49 | หัวหิน | 165 | 0.2% | [อุบัติเหตุ](types/accident.md) | [ประจวบคีรีขันธ์](provinces/prachuap-khiri-khan.md) |
| 50 | ทางหลวง 3079 | 162 | 0.2% | [น้ำท่วม](types/flooding.md) | [ปราจีนบุรี](provinces/prachin-buri.md) |
| 51 | ถนนประเสริฐมนูกิจ | 158 | 0.2% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 52 | ทางหลวง 319 | 158 | 0.2% | [น้ำท่วม](types/flooding.md) | [ปราจีนบุรี](provinces/prachin-buri.md) |
| 53 | ถนนเอกชัย | 156 | 0.2% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 54 | หัวหมาก | 156 | 0.2% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 55 | ทางหลวง 1072 | 149 | 0.2% | [น้ำท่วม](types/flooding.md) | [นครสวรรค์](provinces/nakhon-sawan.md) |
| 56 | คลองจั่น | 147 | 0.2% | [อุบัติเหตุ](types/accident.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 57 | แขวงทุ่งสองห้อง | 147 | 0.2% | [เหตุสั่นสะเทือน](types/vibration.md) | [กรุงเทพมหานคร](provinces/bangkok.md) |
| 58 | ทุ่งครุ | 145 | 0.2% | [อุบัติเหตุ](types/accident.md) | [สมุทรปราการ](provinces/samut-prakan.md) |
| 59 | ถนนประชาอุทิศ | 139 | 0.2% | [อุบัติเหตุ](types/accident.md) | [สมุทรปราการ](provinces/samut-prakan.md) |
| 60 | ทางหลวงแผ่นดินหมายเลข 36 | 137 | 0.2% | [อุบัติเหตุ](types/accident.md) | [ระยอง](provinces/rayong.md) |

- [ภาพรวมข้อมูล](overview.md)
- [ประเภทเหตุการณ์ทั้งหมด](types/index.md)
- [จังหวัดทั้งหมด](provinces/index.md)
