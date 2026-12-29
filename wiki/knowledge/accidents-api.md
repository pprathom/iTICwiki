---
page_type: "knowledge"
pillar: "knowledge"
generated: false
updated: "2026-12-29"
reviewer: "ทีม iTIC Wiki"
---

# iTIC Accidents API

## อ่านสั้น ๆ (3 บรรทัด)

- Accidents API เป็นบริการข้อมูลอุบัติเหตุของ iTIC ผ่าน HTTP endpoint
- ใช้ดึงรายการอุบัติเหตุ จุดเสี่ยงรายพื้นที่ และสรุปรายอำเภอ/รัศมี
- บาง endpoint ต้องขอ token ก่อน และเป็นคนละชุดข้อมูลกับรายงานเหตุการณ์ 2569

Base URL: `https://api.iticfoundation.org/accidents` (เวอร์ชัน 1.0.0) เอกสาร Swagger: <https://api.iticfoundation.org>

## Endpoints

| Method และ path | ใช้ทำอะไร | ต้องมี token |
| --- | --- | --- |
| POST `/auth/login` | ขอ access token | ไม่ |
| GET `/cluster/get_list` | ชุดการวิเคราะห์จุดเสี่ยง | ไม่ |
| GET `/blackspot/get_list` | จัดอันดับจุดเสี่ยง | ไม่ |
| GET `/blackspot/get_by_area` | จุดเสี่ยงที่พิกัดที่กำหนด | ใช่ |
| GET `/get_by_district` | สรุปและอันดับรายอำเภอ | ใช่ |
| GET `/get_summary_by_area` | สรุปในรัศมีจากจุด | ใช่ |
| POST `/get_list` | รายการอุบัติเหตุรายครั้ง | ใช่ |

## การเรียงอันดับ (`order_type_id`)

1 = จำนวนอุบัติเหตุ, 2 = อุบัติเหตุรุนแรง, 3 = ผู้เสียชีวิต, 4 = ผู้บาดเจ็บ, 6 = คะแนนความรุนแรง

## ข้อควรระวัง

- ข้อมูลรายระเบียนมีรายละเอียดผู้ประสบเหตุ วิกินี้เผยแพร่เฉพาะยอดรวม
- เป็นคนละชุดข้อมูลกับรายงานเหตุการณ์ในหน้าอื่น ห้ามนำตัวเลขมาบวกกัน

## หน้าที่เกี่ยวข้อง

- [จุดเสี่ยงจาก Accidents API (ผลวิเคราะห์)](../datasets/accidents-api/blackspots.md)
- [เครื่องมือและมาตรฐานทั้งหมด](index.md)
- [หน้าแรกของวิกิ](../index.md)

> ผู้ตรวจทาน: ทีม iTIC Wiki · พบข้อมูลผิดหรือลิงก์เสีย? [แจ้งแก้ไขที่ GitHub Issues](https://github.com/pprathom/iTICwiki/issues/new)
