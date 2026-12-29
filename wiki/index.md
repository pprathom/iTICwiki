---
page_type: "index"
pillar: "hub"
generated: true
updated: "2026-12-30"
records: 68012
reviewer: "ทีม iTIC Wiki"
---

# iTIC Wiki — วิกิข้อมูลการเดินทาง ความปลอดภัยทางถนน และโครงการ iTIC

> **สรุปสั้น:** คลังความรู้สำหรับมนุษย์และ LLM ของมูลนิธิศูนย์ข้อมูลจราจรอัจฉริยะไทย (iTIC) ครอบคลุมข้อมูลการเดินทาง ความปลอดภัยทางถนน เครื่องมือ/มาตรฐาน และกรณีศึกษา

## เริ่มจากคำถาม

| คำถาม | ดูที่ |
| --- | --- |
| ถนนไหนเสี่ยง? ดูอะไรบ้าง | [สถานที่/เส้นทางที่พบบ่อย](datasets/incidents-2026/hotspots.md) · [DRRS — ทฤษฎีและวิธีใช้](knowledge/drrs.md) · [ThaiRAP — Star Rating และผลประเมินของกรมทางหลวง](knowledge/thairap.md) |
| กทม. แก้จุดเสี่ยงอย่างไร | [การแก้จุดเสี่ยงของกรุงเทพมหานคร](topics/bma-blackspots.md) |
| ทางหลวงหมายเลข 4 กม. 151+500 เสี่ยงตรงไหน | [กรณีศึกษา ทล.4 กม. 151+500](topics/highway-4-km151.md) |
| น้ำท่วม ก.ย.–ต.ค. 2569 เกิดอะไรขึ้น | [กรณีศึกษาน้ำท่วม ก.ย.–ต.ค. 2569](topics/flood-sep-oct-2026.md) · [น้ำท่วม (Flooding)](datasets/incidents-2026/types/flooding.md) |
| ตรวจจับน้ำท่วมบนถนนจากข้อมูล GPS ได้อย่างไร | [Flood scan — ตรวจจับน้ำท่วมบนถนนจากข้อมูล GPS](topics/flood-scan-gps.md) |
| วิเคราะห์สภาพจราจรและคอขวด 4 จังหวัดได้อย่างไร | [Traffic Intelligence Portal (TEDSS) — วิเคราะห์สภาพจราจรและคอขวด 4 จังหวัด](topics/traffic-scan-tedss.md) |
| DRRS คืออะไร ใช้อย่างไร | [DRRS — ทฤษฎีและวิธีใช้](knowledge/drrs.md) |
| ThaiRAP, SUMO, Accidents API, RAIS, Lively คืออะไร | [เครื่องมือและมาตรฐาน](knowledge/index.md) |
| ตัวเลขรายงานเหตุการณ์จราจร 2569 | [ชุดข้อมูลรายงานเหตุการณ์ 2569](datasets/incidents-2026/index.md) · [ภาพรวมชุดข้อมูล](datasets/incidents-2026/overview.md) |
| iTIC คืออะไร วิกินี้ใช้อย่างไร | [เกี่ยวกับ iTIC Wiki](about/index.md) · [วิธีใช้วิกิและการถามคำถาม](about/guide.md) |

## หมวดในวิกิ

- [เกี่ยวกับ iTIC Wiki](about/index.md) — มูลนิธิ iTIC · วิธีใช้วิกิ · คำศัพท์
- [เครื่องมือและมาตรฐาน](knowledge/index.md) — DRRS · ThaiRAP/iRAP · Digital Twin & SUMO · API · RAIS · Lively · แหล่งข้อมูล
- [กรณีศึกษา](topics/index.md) — การนำไปใช้ โครงการ และกรณีศึกษา
- [ชุดข้อมูลและผลวิเคราะห์](datasets/index.md) — ชุดข้อมูลรายงานเหตุการณ์ 2569 และ Accidents API

## ชุดข้อมูลรายงานเหตุการณ์จราจร 2569

มี **68,012** รายงาน (หลัง dedupe ด้วย `eid`) ครอบคลุม 2026-01-01 ถึง 2026-11-30 (334 วัน) · 18 ประเภท · 77 จังหวัด · 172 ผู้รายงาน

| หน้า | เนื้อหา |
| --- | --- |
| [ชุดข้อมูลรายงานเหตุการณ์ 2569](datasets/incidents-2026/index.md) | หน้าหลักของชุดข้อมูล — สรุปตัวเลขและสารบัญประเภท/จังหวัด/เดือน |
| [ภาพรวมชุดข้อมูล](datasets/incidents-2026/overview.md) | ภาพรวม ตัวเลขสำคัญ แนวโน้ม ภูมิภาค ผู้รายงาน และข้อจำกัด |
| [Schema / นิยามข้อมูล](datasets/incidents-2026/schema.md) | นิยามทุกคอลัมน์ รหัสประเภท กฎทำความสะอาด |
| [สถานที่/เส้นทางที่พบบ่อย](datasets/incidents-2026/hotspots.md) | 60 สถานที่/เส้นทางที่ถูกรายงานบ่อยที่สุด |
| [คู่มือ Query](datasets/incidents-2026/queries.md) | ตัวอย่าง DuckDB SQL และ pandas สำหรับดึงข้อมูลเอง |


ข้อจำกัดและคุณภาพข้อมูลฉบับเต็มดูที่ [ภาพรวมชุดข้อมูล](datasets/incidents-2026/overview.md) — ตัวเลขคือจำนวนรายงานหลัง dedupe ไม่ใช่จำนวนเหตุการณ์จริง และ `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที

## ชุดข้อมูลอื่น

- [จุดเสี่ยงจาก Accidents API](datasets/accidents-api/blackspots.md) — ผลวิเคราะห์แยกจากชุดรายงานเหตุการณ์ (ห้ามนำตัวเลขมาบวกกัน)

> ผู้ตรวจทาน: ทีม iTIC Wiki · พบข้อมูลผิดหรือลิงก์เสีย? [แจ้งแก้ไขที่ GitHub Issues](https://github.com/pprathom/iTICwiki/issues/new)
