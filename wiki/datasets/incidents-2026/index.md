---
page_type: "dataset_index"
pillar: "datasets"
generated: true
updated: "2026-12-29"
dataset: "incidents-2026"
records: 68012
reviewer: "ทีม iTIC Wiki"
---

# ชุดข้อมูลรายงานเหตุการณ์จราจร iTIC ปี 2569 (Incident reports 2026)

> **สรุปสั้น:** ชุดข้อมูลรายงานเหตุการณ์จราจร iTIC ปี 2569 (ม.ค.–พ.ย.) — 72,501 แถวดิบ → **68,012** รายงานไม่ซ้ำ, 18 ประเภท, 77 จังหวัด, 172 ผู้รายงาน

## เริ่มอ่านตรงนี้

| หน้า | เนื้อหา |
| --- | --- |
| [ภาพรวมชุดข้อมูล](overview.md) | ภาพรวม ตัวเลขสำคัญ แนวโน้ม ภูมิภาค ผู้รายงาน และข้อจำกัด |
| [Schema / นิยามข้อมูล](schema.md) | นิยามทุกคอลัมน์ รหัสประเภท กฎทำความสะอาด |
| [สถานที่/เส้นทางที่พบบ่อย](hotspots.md) | 60 สถานที่/เส้นทางที่ถูกรายงานบ่อยที่สุด |
| [คู่มือ Query](queries.md) | ตัวอย่าง DuckDB SQL และ pandas สำหรับดึงข้อมูลเอง |


ข้อจำกัดและคุณภาพข้อมูลฉบับเต็มดูที่ [ภาพรวมชุดข้อมูล](overview.md) — ตัวเลขคือจำนวนรายงานหลัง dedupe ไม่ใช่จำนวนเหตุการณ์จริง และ `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที

## ประเภทเหตุการณ์ (Incident types)

| รหัส | ประเภท | จำนวน | สัดส่วน |
| --- | --- | --- | --- |
| 3 | [อุบัติเหตุ (Traffic accident)](types/accident.md) | 39,874 | 58.6% |
| 6 | [น้ำท่วม (Flooding)](types/flooding.md) | 10,482 | 15.4% |
| 15 | [เพลิงไหม้ (Fire / short circuit)](types/fire.md) | 7,290 | 10.7% |
| 1 | [รถเสีย (Vehicle breakdown)](types/vehicle-breakdown.md) | 4,086 | 6.0% |
| 10 | [รถติด (Traffic congestion)](types/congestion.md) | 1,888 | 2.8% |
| 20 | [เหตุสั่นสะเทือน (Vibration / earthquake alert)](types/vibration.md) | 1,309 | 1.9% |
| 5 | [ฝนตก (Rain / heavy rain)](types/heavy-rain.md) | 1,297 | 1.9% |
| 12 | [ระวังเหตุ/สิ่งกีดขวาง (Hazard warning)](types/hazard-warning.md) | 954 | 1.4% |
| 8 | [ประกาศ/กิจกรรม (Announcement / advisory)](types/announcement.md) | 468 | 0.7% |
| 18 | [เบี่ยงจราจร (Traffic diversion)](types/traffic-diversion.md) | 82 | 0.1% |
| 13 | [งานพิธี/กิจกรรม (Ceremony / event)](types/ceremony-event.md) | 72 | 0.1% |
| 19 | [ถนนปิด (Road closure)](types/road-closure.md) | 72 | 0.1% |
| 7 | [การชุมนุม (Assembly / protest)](types/assembly.md) | 43 | 0.1% |
| 9 | [ด่านตรวจ (Checkpoint)](types/checkpoint.md) | 39 | 0.1% |
| 2 | [ก่อสร้าง (Road construction)](types/road-construction.md) | 25 | 0.0% |
| 16 | [ร้องเรียน (Complaint)](types/complaint.md) | 16 | 0.0% |
| 11 | [จิปาถะ (Miscellaneous)](types/misc.md) | 10 | 0.0% |
| 14 | [ลดราคา (Promotion / sale)](types/promotion.md) | 5 | 0.0% |

→ [หน้าสรุปทุกประเภท](types/index.md)

## จังหวัด (Provinces)

มีหน้าแยกครบทั้ง 77 จังหวัด + กลุ่มไม่ทราบพื้นที่ — ดูตารางทั้งหมดที่ [จังหวัดทั้งหมด](provinces/index.md)

10 จังหวัดแรก: [กรุงเทพมหานคร (29,870)](provinces/bangkok.md), [สมุทรปราการ (5,315)](provinces/samut-prakan.md), [ระยอง (3,048)](provinces/rayong.md), [ปทุมธานี (1,998)](provinces/pathum-thani.md), [ปราจีนบุรี (1,801)](provinces/prachin-buri.md), [นนทบุรี (1,732)](provinces/nonthaburi.md), [สมุทรสาคร (1,483)](provinces/samut-sakhon.md), [สงขลา (1,376)](provinces/songkhla.md), [เชียงใหม่ (1,345)](provinces/chiang-mai.md), [ฉะเชิงเทรา (1,329)](provinces/chachoengsao.md)


## เดือน (Months)

[มกราคม 2569](months/2026-01.md) | [กุมภาพันธ์ 2569](months/2026-02.md) | [มีนาคม 2569](months/2026-03.md) | [เมษายน 2569](months/2026-04.md) | [พฤษภาคม 2569](months/2026-05.md) | [มิถุนายน 2569](months/2026-06.md) | [กรกฎาคม 2569](months/2026-07.md) | [สิงหาคม 2569](months/2026-08.md) | [กันยายน 2569](months/2026-09.md) | [ตุลาคม 2569](months/2026-10.md) | [พฤศจิกายน 2569](months/2026-11.md)


→ [หน้าสรุปทุกเดือน](months/index.md)


## ชุดข้อมูลอื่น

- [จุดเสี่ยงจาก Accidents API](../accidents-api/blackspots.md) — คนละชุดข้อมูลกับรายงานเหตุการณ์ ห้ามนำตัวเลขมาบวกกัน


## หน้าอื่นที่เกี่ยวข้อง

- [ชุดข้อมูลและผลวิเคราะห์ทั้งหมด](../index.md)
- [หน้าแรกของวิกิ](../../index.md)

> ผู้ตรวจทาน: ทีม iTIC Wiki · พบข้อมูลผิดหรือลิงก์เสีย? [แจ้งแก้ไขที่ GitHub Issues](https://github.com/pprathom/iTICwiki/issues/new)
