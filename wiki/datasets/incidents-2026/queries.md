---
page_type: query_cookbook
pillar: "datasets"
generated: true
updated: 2026-12-29
reviewer: "ทีม iTIC Wiki"
---

# คู่มือการ query ข้อมูล (Query cookbook)

> **สรุปสั้น:** ไฟล์วิเคราะห์หลักคือ `derived/incidents_clean.parquet` (68,012 แถว) รัน SQL ด้วย DuckDB หรืออ่านด้วย pandas/pyarrow ตัวอย่างด้านล่างรันจากโฟลเดอร์รากของโปรเจกต์

## DuckDB (แนะนำ)

```sql
-- 1) ภาพรวมตามประเภท เรียงมากไปน้อย
SELECT type, type_th, type_en, count(*) AS n
FROM read_parquet('derived/incidents_clean.parquet')
GROUP BY ALL
ORDER BY n DESC;

-- 2) 10 จังหวัดที่มีรายงานมากที่สุด
SELECT province_th, region_th, count(*) AS n
FROM read_parquet('derived/incidents_clean.parquet')
WHERE province_en <> 'Unknown'
GROUP BY ALL
ORDER BY n DESC
LIMIT 10;

-- 3) แนวโน้มรายเดือน (แยกตามประเภท)
SELECT month, type_th, count(*) AS n
FROM read_parquet('derived/incidents_clean.parquet')
GROUP BY ALL
ORDER BY month, n DESC;

-- 4) รูปแบบรายชั่วโมงของอุบัติเหตุ (type = 3)
SELECT hour, count(*) AS n
FROM read_parquet('derived/incidents_clean.parquet')
WHERE type = 3
GROUP BY hour
ORDER BY hour;

-- 5) 20 hotspot อันดับแรก (ยกเว้นค่าว่าง)
SELECT hotspot, count(*) AS n
FROM read_parquet('derived/incidents_clean.parquet')
WHERE hotspot <> ''
GROUP BY hotspot
ORDER BY n DESC
LIMIT 20;

-- 6) ค้นหาเหตุการณ์ด้วย eid (ดูรายละเอียดเต็ม)
SELECT *
FROM read_parquet('derived/incidents_clean.parquet')
WHERE eid = 946131;

-- 7) น้ำท่วม: จำนวนตามสถานะการผ่านได้ และจังหวัด
SELECT province_th, passability, count(*) AS n
FROM read_parquet('derived/incidents_clean.parquet')
WHERE type = 6
GROUP BY ALL
ORDER BY province_th, passability;

-- 8) รายงานที่เป็นการอัปเดต ('คืบหน้า') มากที่สุด
SELECT type_th, count(*) FILTER (WHERE is_update) AS updates,
       count(*) AS total,
       round(100.0 * count(*) FILTER (WHERE is_update) / count(*), 1) AS update_pct
FROM read_parquet('derived/incidents_clean.parquet')
GROUP BY ALL
ORDER BY update_pct DESC;

-- 9) สถานที่ที่รายงานซ้ำมากในวันเดียว (สัญญาณเหตุการณ์เดียวกันหลายรายงาน)
SELECT start_date, hotspot, count(*) AS n, count(DISTINCT eid) AS eids
FROM read_parquet('derived/incidents_clean.parquet')
WHERE hotspot <> ''
GROUP BY ALL
HAVING count(*) >= 3
ORDER BY n DESC
LIMIT 20;

-- 10) ตรวจสอบคุณภาพ: สัดส่วน stop ที่เป็นค่าเริ่มต้น 60 นาที
SELECT type_th, count(*) AS n, round(100.0 * avg(stop_is_default::INT), 1) AS default_stop_pct
FROM read_parquet('derived/incidents_clean.parquet')
GROUP BY ALL
ORDER BY n DESC;
```

## Python (pandas / pyarrow)

```python
import pandas as pd

df = pd.read_parquet("derived/incidents_clean.parquet")
print(df.shape)                                   # (68,012, 30 คอลัมน์)
print(df["type_th"].value_counts().head(10))       # ตามประเภท
print(df.groupby("month").size())                  # รายเดือน
print(df[(df["type"] == 6) & (df["passability"] == "ผ่านไม่ได้")][["eid", "start", "province_th", "title"]])

# กรองช่วงเวลาและพื้นที่
sub = df[(df["start"] >= "2026-09-01") & (df["start"] < "2026-10-01") & (df["province_en"] == "Bangkok Metropolis")]
print(len(sub), sub["hotspot"].value_counts().head(10))
```

## ไฟล์ที่ใช้ได้

- `derived/incidents_clean.parquet` — ตารางหลักหนึ่งแถวต่อ `eid` (ดูฟิลด์ใน [Schema / นิยามข้อมูล](schema.md))
- `derived/stats.json` — ค่าสรุปทั้งหมดที่ใช้สร้างวิกิ (`by_type`, `by_province`, `by_month`, `by_hour`, `top_hotspots`, `top_days`, `quality` ฯลฯ)
- `derived/incidents_clean.csv.gz` — สำเนา CSV แบบ gzip สำหรับเครื่องมือที่ไม่รองรับ Parquet

## ข้อควรระวังเวลาตีความผลลัพธ์

ข้อจำกัดและคุณภาพข้อมูลฉบับเต็มดูที่ [ภาพรวมชุดข้อมูล](overview.md) — ตัวเลขคือจำนวนรายงานหลัง dedupe ไม่ใช่จำนวนเหตุการณ์จริง และ `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที

- [กลับไปภาพรวมชุดข้อมูล](overview.md) | [Schema / นิยามข้อมูล](schema.md) | [ชุดข้อมูลรายงานเหตุการณ์ 2569](index.md) | [หน้าแรกของวิกิ](../../index.md)

> ผู้ตรวจทาน: ทีม iTIC Wiki · พบข้อมูลผิดหรือลิงก์เสีย? [แจ้งแก้ไขที่ GitHub Issues](https://github.com/pprathom/iTICwiki/issues/new)
