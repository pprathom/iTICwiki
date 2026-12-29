---
page_type: "index"
pillar: "hub"
generated: true
updated: "2026-12-29"
records: 68012
---

# iTIC Wiki — วิกิข้อมูลการเดินทาง ความปลอดภัยทางถนน และโครงการ iTIC

> **สรุปสั้น:** iTIC Wiki เป็นคลังความรู้สำหรับมนุษย์และ LLM ครอบคลุมเรื่องข้อมูลการเดินทาง ความปลอดภัยทางถนน เครื่องมือ/มาตรฐาน และโครงการของมูลนิธิศูนย์ข้อมูลจราจรอัจฉริยะไทย (iTIC) — ไม่ได้จำกัดอยู่เพียงชุดข้อมูลเหตุการณ์

## โครงสร้างวิกิ (4 เสาหลัก)

| เสา | เริ่มที่ | มีอะไร |
| --- | --- | --- |
| เกี่ยวกับ iTIC | [about/index.md](about/index.md) | มูลนิธิ iTIC · วิธีใช้วิกิ · คำศัพท์ |
| องค์ความรู้ | [knowledge/index.md](knowledge/index.md) | DRRS · ThaiRAP/iRAP · Digital Twin & SUMO · API · RAIS · แหล่งข้อมูล |
| หน้าเรื่อง | [topics/index.md](topics/index.md) | การนำไปใช้ โครงการ และกรณีศึกษา |
| ชุดข้อมูล | [datasets/index.md](datasets/index.md) | ชุดข้อมูลและผลวิเคราะห์ (รายงานเหตุการณ์ 2569, Accidents API) |

## ชุดข้อมูลรายงานเหตุการณ์จราจร 2569 (Incident reports dataset)

ชุดข้อมูลที่สร้างหน้าอัตโนมัติจาก `data/incidents/event2026.csv`: **68,012** รายงานไม่ซ้ำ (`eid`) จาก 72,501 แถวดิบ ครอบคลุม 2026-01-01 ถึง 2026-11-30 (334 วัน), 18 ประเภท, 77 จังหวัด, 172 ผู้รายงาน

| หน้า | เนื้อหา |
| --- | --- |
| [index.md](datasets/incidents-2026/index.md) | หน้าหลักของชุดข้อมูล — สรุปตัวเลขและสารบัญประเภท/จังหวัด/เดือน |
| [overview.md](datasets/incidents-2026/overview.md) | ภาพรวม ตัวเลขสำคัญ แนวโน้ม ภูมิภาค ผู้รายงาน คุณภาพข้อมูล และข้อควรระวัง |
| [schema.md](datasets/incidents-2026/schema.md) | นิยามทุกคอลัมน์ รหัสประเภท กฎทำความสะอาด ข้อจำกัด |
| [hotspots.md](datasets/incidents-2026/hotspots.md) | 60 สถานที่/เส้นทางที่ถูกรายงานบ่อยที่สุด |
| [queries.md](datasets/incidents-2026/queries.md) | ตัวอย่าง DuckDB SQL และ pandas สำหรับดึงข้อมูลเอง |

### ประเภทเหตุการณ์ที่พบบ่อย (5 อันดับแรก)

| รหัส | ประเภท | จำนวน | สัดส่วน |
| --- | --- | --- | --- |
| 3 | [อุบัติเหตุ (Traffic accident)](datasets/incidents-2026/types/accident.md) | 39,874 | 58.6% |
| 6 | [น้ำท่วม (Flooding)](datasets/incidents-2026/types/flooding.md) | 10,482 | 15.4% |
| 15 | [เพลิงไหม้ (Fire / short circuit)](datasets/incidents-2026/types/fire.md) | 7,290 | 10.7% |
| 1 | [รถเสีย (Vehicle breakdown)](datasets/incidents-2026/types/vehicle-breakdown.md) | 4,086 | 6.0% |
| 10 | [รถติด (Traffic congestion)](datasets/incidents-2026/types/congestion.md) | 1,888 | 2.8% |

→ ดูทั้งหมดที่ [ประเภทเหตุการณ์](datasets/incidents-2026/types/index.md) · [จังหวัด](datasets/incidents-2026/provinces/index.md) · [เดือน](datasets/incidents-2026/months/index.md)

## ชุดข้อมูลอื่น

- [จุดเสี่ยงจาก Accidents API](datasets/accidents-api/blackspots.md) — ผลวิเคราะห์แยกจากชุดรายงานเหตุการณ์ (ห้ามนำตัวเลขมาบวกกัน)

## แหล่งข้อมูลและประวัติการสร้าง

- [sources.md](sources.md) — ไฟล์ต้นทาง SHA-256 และไฟล์ derived
- [log.md](log.md) — บันทึกการ build/แก้ไขวิกิ

## ข้อจำกัดสำคัญของชุดข้อมูลรายงานเหตุการณ์

- ตัวเลขทุกรายการ = **จำนวนรายงาน (records)** หลัง dedupe ด้วย `eid` ไม่ใช่จำนวนเหตุการณ์ไม่ซ้ำเชิงกายภาพ
- `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที (59,233 รายการ, 87.1%) — ห้ามใช้ `duration_min` เป็นระยะเวลาจริง
- ครอบคลุม 2026-01-01 ถึง 2026-11-30 (ยังไม่ครบปี) และมีอคติจากผู้รายงาน (RVP, DOH Admin ฯลฯ)

## แผนผังโฟลเดอร์

```text
data/incidents/event2026.csv        # raw (symlink, ห้ามแก้)
scripts/build_wiki.py               # ETL + generator หน้าชุดข้อมูล + ui/data.js
derived/                            # parquet, csv.gz, stats.json, README.md
wiki/index.md                       # หน้าแรก (iTIC Hub)
wiki/about/                         # เกี่ยวกับ iTIC, วิธีใช้, คำศัพท์ (เขียนมือ)
wiki/knowledge/                     # องค์ความรู้/เครื่องมือ (เขียนมือ)
wiki/topics/                        # หน้าเรื่อง/โครงการ (เขียนมือ)
wiki/datasets/                      # ชุดข้อมูล
  incidents-2026/                   # generated: overview, schema, hotspots, queries, types/, provinces/, months/
  accidents-api/                    # ผลวิเคราะห์ Accidents API (เขียนมือ)
wiki/sources.md, wiki/log.md
wiki/notes/                         # บันทึกที่มนุษย์/AI เขียนเอง
```
