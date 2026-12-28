"""Core wiki pages: types, provinces, months, hotspots, overview, schema, queries, sources, index, log."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import (
    DERIVED, PROVINCE_META, REGION_ORDER, ROOT, TYPE_META, UNKNOWN_EN,
    UNKNOWN_REGION, UNKNOWN_SLUG, UNKNOWN_TH, WEEKDAY_TH, WIKI, TODAY,
)
from .text import (
    esc, fmt, frontmatter, hour_label, mask_contributor, md_table,
    month_label, month_short, pct, province_link, province_slug, sha256_of,
    snippet, type_label, type_link, write_text,
)

EXTERNAL_LINKS = [
    ("iTIC Foundation (เว็บไซต์หลัก)", "https://iticfoundation.org"),
    ("iTIC Accidents API (Swagger UI)", "https://api.iticfoundation.org/#/Accidents"),
    ("Traffic Data Hub — iTIC Foundation Open Data Sharing", "https://iticfoundation.org/open-data-sharing/"),
]


def _type_stats_map(stats: dict) -> dict[int, dict]:
    return {int(t["code"]): t for t in stats["by_type"]}


def _type_index_link(code: int) -> str:
    return type_link(int(code), prefix="../")


def _prov_link(en: str, prefix: str = "") -> str:
    return province_link(en, prefix=prefix)


def _month_link(ym: str, prefix: str = "") -> str:
    return f"[{month_short(ym)}]({prefix}months/{ym}.md)"


def _external_md(dash: bool = False) -> str:
    return "\n".join(f"- [{label}]({url})" for label, url in EXTERNAL_LINKS)


def _stop_caveat(stats: dict) -> str:
    q = stats["quality"]
    total = stats["meta"]["records"]
    return (
        f"`stop` ส่วนใหญ่ ({fmt(q['default_stop_records'])} รายการ, {pct(q['default_stop_records'], total)}) "
        "เป็น `start` + 60 นาที ซึ่งเป็นค่าเริ่มต้นของระบบ ไม่ใช่วันเวลาสิ้นสุดจริง "
        "จึงควรใช้ `start` ในการวิเคราะห์เวลาและไม่ตีความ `duration_min` เป็นระยะเวลาจริง"
    )


# --------------------------------------------------------------------------
# Types
# --------------------------------------------------------------------------
def write_type_pages(df: pd.DataFrame, stats: dict) -> None:
    total = len(df)
    tstats = _type_stats_map(stats)
    for code, meta in sorted(TYPE_META.items()):
        g = df[df["type"] == code]
        n = len(g)
        ts = tstats[code]
        ranked = sorted(stats["by_type"], key=lambda t: -t["records"])
        rank = [int(t["code"]) for t in ranked].index(code) + 1
        first, last = g["start"].min(), g["start"].max()
        top_prov = g.loc[g["province_en"] != UNKNOWN_EN, "province_en"].value_counts()
        top_hot = g.loc[g["hotspot"] != "", ["hotspot", "province_en"]].value_counts()
        top_hour = int(g["hour"].value_counts().idxmax()) if n else 0
        top_wd = g["weekday_th"].value_counts().idxmax() if n else "—"
        top_month = g["month"].value_counts().idxmax() if n else "—"
        unknown_n = int((g["province_en"] == UNKNOWN_EN).sum())
        sample_eids = [int(x) for x in g.sort_values(["start", "eid"])["eid"].head(3)]

        parts = [
            frontmatter(page_type="incident_type", generated=True, code=code, slug=meta["slug"],
                        title_th=meta["th"], title_en=meta["en"], records=n,
                        updated=TODAY, source=stats["meta"]["input_path"]),
            f"# {meta['th']} — {meta['en']} (รหัสประเภท {code})\n",
            f"> **สรุปสั้น:** {meta['desc']} พบ **{fmt(n)}** รายงาน ({pct(n, total)} ของทั้งหมด) "
            f"เป็นอันดับ **{rank}** ของข้อมูล ระหว่าง {first:%Y-%m-%d} ถึง {last:%Y-%m-%d}\n",
            "## ตัวเลขสำคัญ\n",
            md_table(["ตัวชี้วัด", "ค่า"], [
                ["รหัสประเภท (`type`)", code],
                ["จำนวนรายงาน (หลัง dedupe ด้วย `eid`)", fmt(n)],
                ["สัดส่วนของทั้งหมด", pct(n, total)],
                ["อันดับความถี่", rank],
                ["กลุ่มเหตุการณ์โดยประมาณ (`event_cluster_id`)", fmt(ts["event_clusters"])],
                ["จังหวัดที่พบบ่อยสุด", f"{_prov_link(top_prov.index[0], '../')} ({fmt(top_prov.iloc[0])})" if len(top_prov) else "—"],
                ["สถานที่/เส้นทางที่พบบ่อยสุด", f"{esc(top_hot.index[0][0])} · {esc(top_hot.index[0][1])} ({fmt(top_hot.iloc[0])})" if len(top_hot) else "—"],
                ["เดือนที่พบบ่อยสุด", f"[{month_label(top_month)}](../months/{top_month}.md)" if top_month != "—" else "—"],
                ["ชั่วโมงที่พบบ่อยสุด", hour_label(top_hour)],
                ["วันในสัปดาห์ที่พบบ่อยสุด", top_wd],
                ["มัธยฐานระยะเวลา (`stop − start`, ระวังค่าเริ่มต้น)", f"{fmt(ts['median_duration_min'])} นาที" if ts["median_duration_min"] is not None else "—"],
                ["รายการที่ `stop` เป็นค่าเริ่มต้น 60 นาที", f"{fmt(ts['default_stop_records'])} ({pct(ts['default_stop_records'], n)})"],
                ["รายการที่เป็นการอัปเดต ('คืบหน้า'/'อัปเดต')", f"{fmt(ts['update_records'])} ({pct(ts['update_records'], n)})"],
                ["รายการที่ไม่ทราบจังหวัด", fmt(unknown_n)],
                ["รายงานล่าสุด", f"{last:%Y-%m-%d %H:%M:%S}"],
            ]),
            "\n## แนวโน้มรายเดือน\n",
            md_table(["เดือน", "จำนวนรายงาน", "สัดส่วนของประเภทนี้", "สัดส่วนในเดือนนั้น"],
                     [[_month_link(ym, "../"), fmt(cnt), pct(cnt, n), pct(cnt, int((df["month"] == ym).sum()))]
                      for ym, cnt in g["month"].value_counts().reindex(sorted(df["month"].unique()), fill_value=0).items()]),
            "\n## พื้นที่ที่พบบ่อย (จังหวัด)\n",
            md_table(["จังหวัด", "จำนวนรายงาน", "สัดส่วนของประเภทนี้"],
                     [[_prov_link(en, "../"), fmt(cnt), pct(cnt, n)] for en, cnt in top_prov.head(10).items()])
            if len(top_prov) else "_ไม่มีข้อมูลจังหวัด_",
            "\n## สถานที่/เส้นทางที่พบบ่อย (ชื่อ + จังหวัด)\n",
            md_table(["อันดับ", "สถานที่/เส้นทาง", "จังหวัด", "จำนวนรายงาน", "สัดส่วนของประเภทนี้"],
                     [[i + 1, esc(name), esc(prov), fmt(cnt), pct(cnt, n)]
                      for i, ((name, prov), cnt) in enumerate(top_hot.head(12).items())])
            if len(top_hot) else "_ไม่มีข้อมูลสถานที่/เส้นทาง_",
            "\n## ช่วงเวลาที่เกิดเหตุ\n",
            "### ตามชั่วโมงของวัน (0–23)\n",
            md_table(["ชั่วโมง", "จำนวนรายงาน", "สัดส่วนของประเภทนี้"],
                     [[hour_label(h), fmt(int(g["hour"].value_counts().get(h, 0))),
                       pct(int(g["hour"].value_counts().get(h, 0)), n)] for h in range(24)]),
            "\n### ตามวันในสัปดาห์\n",
            md_table(["วัน", "จำนวนรายงาน", "สัดส่วนของประเภทนี้"],
                     [[d, fmt(int(g["weekday_th"].value_counts().get(d, 0))),
                       pct(int(g["weekday_th"].value_counts().get(d, 0)), n)] for d in WEEKDAY_TH]),
            "\n## ตัวอย่างรายงานล่าสุด (5 รายการ)\n",
            md_table(["eid", "เริ่ม (start)", "จังหวัด", "หัวเรื่อง", "รายละเอียด (ตัดทอน)"],
                     [[r.eid, r.start.strftime("%Y-%m-%d %H:%M:%S"), r.province_th, r.title,
                       snippet(r.description if isinstance(r.description, str) else r.description_en, 160)]
                      for r in g.sort_values(["start", "eid"], ascending=[False, False]).head(5).itertuples()]),
            "\n## ข้อควรระวัง\n",
            f"- {meta['caution']}\n",
            f"- {_stop_caveat(stats)}\n",
            f"- ตัวเลขทั้งหมดเป็น **จำนวนรายงาน (records)** ไม่ใช่จำนวนเหตุการณ์จริงทางกายภาพ\n",
        ]
        if code == 6:
            fp = stats["quality"]["flood_passability"]
            parts.insert(-1,
                "- สถานะการผ่านได้ในหัวเรื่อง/คำอธิบาย: ผ่านได้ " + fmt(fp.get("ผ่านได้", 0)) +
                " รายการ, ผ่านไม่ได้ " + fmt(fp.get("ผ่านไม่ได้", 0)) +
                " รายการ, ไม่ระบุ " + fmt(fp.get("ไม่ระบุ", 0)) +
                " รายการ (คอลัมน์ `passability`); ดูการรวมรายงานซ้ำที่ [events/flood-sep-oct-2026.md](../events/flood-sep-oct-2026.md)\n")
        parts += [
            "\n## วิธีดึงข้อมูล\n",
            "รันจากโฟลเดอร์รากของโปรเจกต์ (ดู [คู่มือ query](../queries.md)):\n",
            "```sql\nSELECT eid, start, province_th, title, hotspot, latitude, longitude\n"
            "FROM read_parquet('derived/incidents_clean.parquet')\n"
            f"WHERE type = {code}\nORDER BY start DESC\nLIMIT 20;\n```\n",
            "\n## หน้าอื่นที่เกี่ยวข้อง\n",
            "- [ประเภทเหตุการณ์ทั้งหมด](index.md)\n- [ภาพรวมข้อมูล](../overview.md)\n"
            "- [นิยามข้อมูลและรหัสประเภท](../schema.md)\n- [จังหวัดทั้งหมด](../provinces/index.md)\n"
            "- [แนวโน้มรายเดือน](../months/index.md)\n",
        ]
        if sample_eids:
            parts.append(f"- ตัวอย่าง eid ในประเภทนี้: {', '.join(str(e) for e in sample_eids)}\n")
        write_text(WIKI / "types" / f"{meta['slug']}.md", "\n".join(parts))

    rows = []
    for t in sorted(stats["by_type"], key=lambda x: -x["records"]):
        m = TYPE_META[int(t["code"])]
        rows.append([t["code"], f"[{m['th']}]({m['slug']}.md)", m["en"], fmt(t["records"]),
                     pct(t["records"], total), fmt(t["event_clusters"]),
                     fmt(t["median_duration_min"]) if t["median_duration_min"] is not None else "—",
                     t["top_province"] or "—", snippet(m["desc"], 80)])
    text = [
        frontmatter(page_type="index", generated=True, section="types", updated=TODAY),
        "# ประเภทเหตุการณ์ทั้งหมด (Incident types)\n",
        f"ข้อมูลมีรหัสประเภท (`type`) ทั้งหมด {len(stats['by_type'])} รหัส รวม {fmt(total)} รายงานหลัง dedupe\n",
        "ชื่อประเภทและคำอธิบายสรุปจากรูปแบบหัวเรื่องในข้อมูล (ไม่มี data dictionary ทางการแนบมา)\n",
        "> หมายเหตุ: รหัสประเภทที่ไม่มีในข้อมูล (เช่น 4, 17) ไม่ปรากฏในชุดข้อมูลนี้\n",
        md_table(["รหัส", "ประเภท", "English", "จำนวนรายงาน", "สัดส่วน", "กลุ่มเหตุการณ์โดยประมาณ",
                  "มัธยฐานระยะเวลา (นาที)", "จังหวัดที่พบบ่อยสุด", "ลักษณะโดยสรุป"], rows),
        "\n- [กลับไปหน้า index รวม](../index.md)\n",
    ]
    write_text(WIKI / "types" / "index.md", "\n".join(text))


# --------------------------------------------------------------------------
# Provinces
# --------------------------------------------------------------------------
def write_province_pages(df: pd.DataFrame, stats: dict) -> None:
    total = len(df)
    rankings = {p["en"]: i + 1 for i, p in enumerate(stats["by_province"])}
    all_months = sorted(df["month"].unique())
    for en, g in df.groupby("province_en"):
        th, region = (UNKNOWN_TH, UNKNOWN_REGION) if en == UNKNOWN_EN else PROVINCE_META[en]
        slug = UNKNOWN_SLUG if en == UNKNOWN_EN else province_slug(en)
        n = len(g)
        rank = rankings[en]
        top_type = g["type"].value_counts()
        top_hot = g.loc[g["hotspot"] != "", ["hotspot", "province_en"]].value_counts()
        top_month = g["month"].value_counts().idxmax()
        top_hour = int(g["hour"].value_counts().idxmax())
        first, last = g["start"].min(), g["start"].max()
        parts = [
            frontmatter(page_type="province", generated=True, province_th=th, province_en=en,
                        region_th=region, slug=slug, records=n, updated=TODAY, source=stats["meta"]["input_path"]),
            f"# {th} — {en}" + (f" ({region})" if region != UNKNOWN_REGION else "") + "\n",
            f"> **สรุปสั้น:** พบ **{fmt(n)}** รายงาน ({pct(n, total)} ของทั้งหมด) "
            + (f"อันดับ **{rank}** ของประเทศ " if en != UNKNOWN_EN else "เป็นกลุ่มที่ระบุจังหวัดไม่ได้ ")
            + f"ข้อมูลตั้งแต่ {first:%Y-%m-%d} ถึง {last:%Y-%m-%d}\n",
            "## ตัวเลขสำคัญ\n",
            md_table(["ตัวชี้วัด", "ค่า"], [
                ["จำนวนรายงาน", fmt(n)],
                ["สัดส่วนทั่วประเทศ", pct(n, total)],
                ["อันดับ", rank if en != UNKNOWN_EN else "—"],
                ["กลุ่มเหตุการณ์โดยประมาณ", fmt(int(g["event_cluster_id"].nunique()))],
                ["ภูมิภาค", region],
                ["ประเภทที่พบบ่อยสุด", f"{_type_index_link(int(top_type.index[0]))} ({fmt(int(top_type.iloc[0]))}, {pct(int(top_type.iloc[0]), n)})" if len(top_type) else "—"],
                ["สถานที่/เส้นทางที่พบบ่อยสุด", f"{esc(top_hot.index[0][0])} ({fmt(int(top_hot.iloc[0]))})" if len(top_hot) else "—"],
                ["เดือนที่พบบ่อยสุด", f"[{month_label(top_month)}](../months/{top_month}.md)"],
                ["ชั่วโมงที่พบบ่อยสุด", hour_label(top_hour)],
                ["รายงานแรก–ล่าสุด", f"{first:%Y-%m-%d %H:%M} ถึง {last:%Y-%m-%d %H:%M}"],
            ]),
            "\n## สัดส่วนตามประเภทเหตุการณ์\n",
            md_table(["รหัส", "ประเภท", "จำนวนรายงาน", "สัดส่วนในพื้นที่นี้"],
                     [[int(code), _type_index_link(int(code)), fmt(int(cnt)), pct(int(cnt), n)]
                      for code, cnt in top_type.items()]),
            "\n## แนวโน้มรายเดือน\n",
            md_table(["เดือน", "จำนวนรายงาน", "สัดส่วนในพื้นที่นี้"],
                     [[_month_link(ym, "../"), fmt(int(g["month"].value_counts().get(ym, 0))),
                       pct(int(g["month"].value_counts().get(ym, 0)), n)] for ym in all_months]),
            "\n## สถานที่/เส้นทางที่พบบ่อย (ชื่อ + จังหวัด)\n",
            md_table(["อันดับ", "สถานที่/เส้นทาง", "จำนวนรายงาน", "สัดส่วนในพื้นที่นี้"],
                     [[i + 1, esc(name), fmt(int(cnt)), pct(int(cnt), n)]
                      for i, ((name, _p), cnt) in enumerate(top_hot.head(10).items())])
            if len(top_hot) else "_ไม่มีข้อมูลสถานที่_",
            "\n## ตัวอย่างรายงานล่าสุด (5 รายการ)\n",
            md_table(["eid", "เริ่ม (start)", "ประเภท", "หัวเรื่อง", "รายละเอียด (ตัดทอน)"],
                     [[r.eid, r.start.strftime("%Y-%m-%d %H:%M:%S"), _type_index_link(int(r.type)), r.title,
                       snippet(r.description if isinstance(r.description, str) else r.description_en, 150)]
                      for r in g.sort_values(["start", "eid"], ascending=[False, False]).head(5).itertuples()]),
            "\n## ข้อควรระวัง\n",
            f"- {_stop_caveat(stats)}\n",
            "- การจับคู่จังหวัดใช้พิกัด (spatial join) กับขอบเขตจังหวัดแบบ simplified; จุดชายฝั่ง/ชายแดนอาจคลาดเคลื่อนเล็กน้อย\n",
            "- ตัวเลขเป็นจำนวนรายงาน (records) ไม่ใช่จำนวนเหตุการณ์จริงทางกายภาพ\n",
        ]
        if en == UNKNOWN_EN:
            parts.append("- กลุ่มนี้เป็นรายการที่จับคู่พิกัดกับขอบเขตจังหวัดไม่ได้และไม่พบชื่อจังหวัดในข้อความ จึงกระจายอยู่หลายพื้นที่\n")
        parts += [
            "\n## วิธีดึงข้อมูล\n",
            "```sql\nSELECT eid, start, type_th, title, hotspot, latitude, longitude\n"
            "FROM read_parquet('derived/incidents_clean.parquet')\n"
            f"WHERE province_en = '{en}'\nORDER BY start DESC\nLIMIT 20;\n```\n",
            "\n## หน้าอื่นที่เกี่ยวข้อง\n",
            "- [จังหวัดทั้งหมด](index.md)\n- [ประเภทเหตุการณ์ทั้งหมด](../types/index.md)\n"
            "- [แนวโน้มรายเดือน](../months/index.md)\n- [ภาพรวมข้อมูล](../overview.md)\n",
        ]
        write_text(WIKI / "provinces" / f"{slug}.md", "\n".join(parts))

    by_region: dict[str, list[dict]] = {}
    for p in stats["by_province"]:
        by_region.setdefault(p["region"], []).append(p)
    text = [
        frontmatter(page_type="index", generated=True, section="provinces", updated=TODAY),
        "# จังหวัดทั้งหมด (Provinces)\n",
        f"พบข้อมูลครอบคลุม {stats['meta']['n_provinces']} จังหวัดจาก 77 จังหวัด และมีอีก "
        f"{fmt(stats['quality']['unknown_province_records'])} รายงานที่ระบุจังหวัดไม่ได้ "
        f"(รวม {fmt(total)} รายงานหลัง dedupe) การกำหนดจังหวัดใช้พิกัดของเหตุการณ์จับคู่กับขอบเขตจังหวัด "
        "(GeoJSON แบบ simplified) โดยถ้าจุดอยู่นอกขอบเขตจะใช้จังหวัดที่ใกล้ที่สุดภายใน 3 กม. แล้วจึงค้นหาชื่อจังหวัดในข้อความ\n",
    ]
    for region in REGION_ORDER:
        items = by_region.get(region)
        if not items:
            continue
        text.append(f"\n## {region} ({fmt(sum(i['records'] for i in items))} รายงาน)\n")
        text.append(md_table(["จังหวัด", "English", "จำนวนรายงาน", "สัดส่วน", "ประเภทที่พบบ่อยสุด"],
                             [[f"[{p['th']}]({p['slug']}.md)", p["en"], fmt(p["records"]), pct(p["records"], total),
                               _type_index_link(p["top_type_code"]) if p["top_type_code"] else "—"] for p in items]))
    text.append("\n- [กลับไปหน้า index รวม](../index.md)\n")
    write_text(WIKI / "provinces" / "index.md", "\n".join(text))


# --------------------------------------------------------------------------
# Months
# --------------------------------------------------------------------------
def write_month_pages(df: pd.DataFrame, stats: dict) -> None:
    total = len(df)
    months = sorted(df["month"].unique())
    month_totals = df["month"].value_counts().to_dict()
    rankings = {m: i + 1 for i, m in enumerate(sorted(month_totals, key=lambda k: (-month_totals[k], k)))}
    for i, ym in enumerate(months):
        g = df[df["month"] == ym]
        n = len(g)
        prev_ym = months[i - 1] if i > 0 else None
        prev_n = int(month_totals.get(prev_ym, 0)) if prev_ym else None
        if prev_n:
            delta = f"{(n - prev_n) / prev_n * 100:+.1f}% ({n - prev_n:+,} รายงาน)"
        elif prev_n is not None:
            delta = "— (เดือนก่อนไม่มีข้อมูล)"
        else:
            delta = "— (เดือนแรกของข้อมูล)"
        top_type = g["type"].value_counts()
        top_prov = g.loc[g["province_en"] != UNKNOWN_EN, "province_en"].value_counts()
        top_hot = g.loc[g["hotspot"] != "", ["hotspot", "province_en"]].value_counts()
        day_counts = g.groupby("start_date").size()
        peak_day, peak_n = day_counts.idxmax(), int(day_counts.max())
        top_hour = int(g["hour"].value_counts().idxmax())
        unk_prov = int((g["province_en"] == UNKNOWN_EN).sum())
        parts = [
            frontmatter(page_type="month", generated=True, month=ym, month_th=month_short(ym),
                        records=n, updated=TODAY, source=stats["meta"]["input_path"]),
            f"# {month_label(ym)}\n",
            f"> **สรุปสั้น:** มี **{fmt(n)}** รายงาน ({pct(n, total)} ของทั้งหมด) เป็นอันดับ **{rankings[ym]}** ของเดือนทั้งหมด "
            f"เทียบเดือนก่อนหน้า: {delta} ประเภทที่พบบ่อยสุดคือ {_type_index_link(int(top_type.index[0]))} "
            f"({pct(int(top_type.iloc[0]), n)}) และวันที่พบมากที่สุดคือ {peak_day} ({fmt(peak_n)} รายงาน)\n",
            "## ตัวเลขสำคัญ\n",
            md_table(["ตัวชี้วัด", "ค่า"], [
                ["จำนวนรายงาน", fmt(n)],
                ["สัดส่วนของทั้งหมด", pct(n, total)],
                ["อันดับของเดือน", rankings[ym]],
                ["กลุ่มเหตุการณ์โดยประมาณ", fmt(int(g["event_cluster_id"].nunique()))],
                ["เทียบเดือนก่อนหน้า", delta],
                ["ประเภทที่พบบ่อยสุด", f"{_type_index_link(int(top_type.index[0]))} ({fmt(int(top_type.iloc[0]))}, {pct(int(top_type.iloc[0]), n)})"],
                ["จังหวัดที่พบบ่อยสุด", f"{_prov_link(top_prov.index[0], '../')} ({fmt(int(top_prov.iloc[0]))})" if len(top_prov) else "—"],
                ["วันที่พบบ่อยสุด", f"{peak_day} ({fmt(peak_n)} รายงาน)"],
                ["จำนวนวันที่มีรายงาน", f"{len(day_counts)} วัน"],
                ["ชั่วโมงที่พบบ่อยสุด", hour_label(top_hour)],
                ["รายการที่ไม่ทราบจังหวัด", fmt(unk_prov)],
            ]),
            "\n## ประเภทเหตุการณ์ในเดือนนี้\n",
            md_table(["รหัส", "ประเภท", "จำนวนรายงาน", "สัดส่วนในเดือนนี้"],
                     [[int(code), _type_index_link(int(code)), fmt(int(cnt)), pct(int(cnt), n)]
                      for code, cnt in top_type.items()]),
            "\n## จังหวัดที่พบบ่อย (10 อันดับ)\n",
            md_table(["อันดับ", "จังหวัด", "จำนวนรายงาน", "สัดส่วนในเดือนนี้"],
                     [[i + 1, _prov_link(en, "../"), fmt(int(cnt)), pct(int(cnt), n)]
                      for i, (en, cnt) in enumerate(top_prov.head(10).items())])
            if len(top_prov) else "_ไม่มีข้อมูลจังหวัด_",
            "\n## สถานที่/เส้นทางที่พบบ่อย (10 อันดับ, ชื่อ + จังหวัด)\n",
            md_table(["อันดับ", "สถานที่/เส้นทาง", "จังหวัด", "จำนวนรายงาน"],
                     [[i + 1, esc(name), esc(prov), fmt(int(cnt))]
                      for i, ((name, prov), cnt) in enumerate(top_hot.head(10).items())])
            if len(top_hot) else "_ไม่มีข้อมูลสถานที่_",
            "\n## วันที่พบรายงานมากที่สุด (5 อันดับ)\n",
            md_table(["วันที่", "จำนวนรายงาน", "ประเภทเด่น"],
                     [[d, fmt(int(c)), _type_index_link(int(g.loc[g["start_date"] == d, "type"].value_counts().index[0]))]
                      for d, c in day_counts.sort_values(ascending=False).head(5).items()]),
            "\n## ตัวอย่างรายงานล่าสุดในเดือนนี้ (5 รายการ)\n",
            md_table(["eid", "เริ่ม (start)", "จังหวัด", "ประเภท", "หัวเรื่อง"],
                     [[r.eid, r.start.strftime("%Y-%m-%d %H:%M:%S"), r.province_th,
                       _type_index_link(int(r.type)), r.title]
                      for r in g.sort_values(["start", "eid"], ascending=[False, False]).head(5).itertuples()]),
            "\n## ข้อควรระวัง\n",
            f"- {_stop_caveat(stats)}\n",
            "- จำนวนรายการในแต่ละวันสะท้อนทั้งเหตุการณ์ใหม่และรายงานอัปเดต/รายงานซ้ำ จึงไม่ใช่จำนวนเหตุการณ์จริงเชิงกายภาพ\n",
            "- ดูการวิเคราะห์เหตุการณ์น้ำท่วม ก.ย.–ต.ค. ที่ [events/flood-sep-oct-2026.md](../events/flood-sep-oct-2026.md)\n" if ym in ("2026-09", "2026-10") else "",
            "\n## วิธีดึงข้อมูล\n",
            "```sql\nSELECT eid, start, type_th, province_th, title, hotspot\n"
            "FROM read_parquet('derived/incidents_clean.parquet')\n"
            f"WHERE month = '{ym}'\nORDER BY start\nLIMIT 50;\n```\n",
            "\n## หน้าอื่นที่เกี่ยวข้อง\n",
            "- [แนวโน้มรายเดือนทั้งหมด](index.md)\n- [ประเภทเหตุการณ์ทั้งหมด](../types/index.md)\n"
            "- [จังหวัดทั้งหมด](../provinces/index.md)\n- [ภาพรวมข้อมูล](../overview.md)\n",
        ]
        write_text(WIKI / "months" / f"{ym}.md", "\n".join(parts))

    rows = []
    for ym in months:
        n = int(month_totals[ym])
        idx = months.index(ym)
        prev = int(month_totals[months[idx - 1]]) if idx > 0 else None
        delta = f"{(n - prev) / prev * 100:+.1f}%" if prev else "—"
        mstats = next(m for m in stats["by_month"] if m["month"] == ym)
        rows.append([f"[{month_label(ym)}]({ym}.md)", fmt(n), pct(n, total), delta,
                     _type_index_link(mstats["top_type_code"]),
                     _prov_link(mstats["top_province"], "../") if mstats["top_province"] != UNKNOWN_EN else "—"])
    text = [
        frontmatter(page_type="index", generated=True, section="months", updated=TODAY),
        "# แนวโน้มรายเดือน (Months)\n",
        f"ข้อมูลครอบคลุม {len(months)} เดือน ({months[0]} ถึง {months[-1]}) รวม {fmt(total)} รายงานหลัง dedupe\n",
        md_table(["เดือน", "จำนวนรายงาน", "สัดส่วน", "เปลี่ยนแปลงจากเดือนก่อน", "ประเภทสูงสุด", "จังหวัดสูงสุด"], rows),
        "\n- [กลับไปหน้า index รวม](../index.md)\n",
    ]
    write_text(WIKI / "months" / "index.md", "\n".join(text))


# --------------------------------------------------------------------------
# Hotspots (keyed by name + province, with spatial clusters)
# --------------------------------------------------------------------------
def write_hotspots_page(stats: dict) -> None:
    total = stats["meta"]["records"]
    hs = stats["top_hotspots"]
    floods = stats.get("floods", {})
    roads = [h for h in hs if h.get("kind") == "road"]
    places = [h for h in hs if h.get("kind") != "road"]

    def row(i, h):
        clusters = h.get("point_clusters") or []
        top_cluster = f"{clusters[0]['lat']:.2f}, {clusters[0]['lon']:.2f} ({fmt(clusters[0]['records'])})" if clusters else "—"
        return [i, esc(h["hotspot"]), esc(h["province_th"]), "ถนน/เส้นทาง" if h.get("kind") == "road" else "พื้นที่/สถานที่",
                fmt(h["records"]), pct(h["records"], total), _type_index_link(h["top_type_code"]),
                fmt(h["n_grid_cells"]), top_cluster,
                ", ".join(str(e) for e in h.get("sample_eids", [])[:2])]

    header = ["อันดับ", "สถานที่/เส้นทาง", "จังหวัด", "ชนิด", "จำนวนรายงาน", "สัดส่วน", "ประเภทเด่น",
              "จำนวนกริด ~1.1 กม.", "จุดหนาแน่นสุด (lat, lon)", "eid ตัวอย่าง"]
    text = [
        frontmatter(page_type="hotspots", generated=True, records=total, updated=TODAY, source="derived/stats.json"),
        "# สถานที่/เส้นทางที่พบบ่อยที่สุด (Hotspots)\n",
        "> **สรุปสั้น:** ตารางนี้จัดกลุ่ม hotspot ด้วยคีย์ **ชื่อสถานที่ + จังหวัด** (ไม่รวมชื่อเดียวกันข้ามจังหวัด) "
        "และแยกชนิดเป็น **ถนน/เส้นทาง** กับ **พื้นที่/สถานที่** เพื่อไม่ให้ 'หาดใหญ่' หรือ 'ในเมือง' ปนกับชื่อถนน "
        "พร้อมแสดงจุดหนาแน่นเชิงพื้นที่ด้วยกริดละติจูด/ลองจิจูด 2 ตำแหน่ง (~1.1 กม.)\n",
        f"- คำนวณจาก {fmt(total)} รายงานหลัง dedupe; รายการที่ไม่มีชื่อสถานที่ในหัวเรื่อง ({fmt(stats['quality']['hotspot_empty_records'])} รายงาน) ไม่ถูกนับ\n",
        "- ตัวเลขคือ **จำนวนรายงาน (records)** ไม่ใช่จำนวนเหตุการณ์จริง และสะท้อนความครอบคลุมของผู้รายงาน\n",
        "- ชื่อ hotspot อนุมานจากหัวเรื่องอัตโนมัติและอาจมีหลายรูปแบบปนกัน (เช่น 'ทางหลวง 1' กับชื่อช่วงถนน); ดูตาราง variant ในหน้า roads\n",
    ]
    if floods:
        text.append(
            f"- **น้ำท่วมมีรายงานซ้ำจำนวนมาก:** รายงานน้ำท่วม {fmt(floods.get('records', 0))} รายการ "
            f"มี `start` ซ้ำกับรายงานอื่น {fmt(floods.get('repeat_start_records', 0))} รายการ "
            f"({pct(floods.get('repeat_start_records', 0), floods.get('records', 0))}) และจัดกลุ่มเหตุการณ์โดยประมาณได้ "
            f"{fmt(floods.get('event_clusters', 0))} กลุ่ม (รายละเอียดที่ [events/flood-sep-oct-2026.md](events/flood-sep-oct-2026.md))\n")
    text += ["\n## ถนน/ทางหลวง (Roads & highways)\n"]
    text.append(md_table(header, [row(i + 1, h) for i, h in enumerate(roads[:30])]) if roads else "_ไม่มีข้อมูล_")
    text += ["\n## พื้นที่/สถานที่ (Places & landmarks)\n"]
    text.append(md_table(header, [row(i + 1, h) for i, h in enumerate(places[:30])]) if places else "_ไม่มีข้อมูล_")
    text += [
        "\n> วิธีจัดกลุ่ม: `hotspot`, `hotspot_kind` (road/place), `hotspot_key` (hotspot|province_en) "
        "และกริด `round(latitude,2)`/`round(longitude,2)` เป็น heuristic ไม่ใช่ขอบเขตทางการ\n",
        "\n- [ภาพรวมข้อมูล](overview.md)\n- [ถนน/ทางหลวงทั้งหมด](roads/index.md)\n"
        "- [จุดเสี่ยงทั้งหมด](risk-points/index.md)\n- [เหตุการณ์ใหญ่ทั้งหมด](events/index.md)\n"
        "- [ประเภทเหตุการณ์ทั้งหมด](types/index.md)\n- [จังหวัดทั้งหมด](provinces/index.md)\n",
    ]
    write_text(WIKI / "hotspots.md", "\n".join(text))


# --------------------------------------------------------------------------
# Overview
# --------------------------------------------------------------------------
def write_overview(df: pd.DataFrame, stats: dict) -> None:
    meta, q = stats["meta"], stats["quality"]
    total = meta["records"]
    hours = pd.Series({h["hour"]: h["records"] for h in stats["by_hour"]})
    top_hours = hours.sort_values(ascending=False).head(5)
    wd = {w["weekday"]: w["records"] for w in stats["by_weekday"]}
    region_counts = {r["region"]: r["records"] for r in stats["by_region"]}
    top_prov = stats["by_province"][:15]
    peak_day = stats["top_days"][0]
    peak_month = max(stats["by_month"], key=lambda m: m["records"])
    low_month = min(stats["by_month"], key=lambda m: m["records"])
    top_type_sorted = sorted(stats["by_type"], key=lambda t: -t["records"])
    top_type = top_type_sorted[0]
    bangkok = int((df["province_en"] == "Bangkok Metropolis").sum())
    floods = stats.get("floods", {})
    sep = floods.get("sep", {})
    oct_ = floods.get("oct", {})
    contrib = stats.get("by_contributor_masked", stats["by_contributor"])[:10]
    top_road = stats.get("roads", [])[:5]

    parts = [
        frontmatter(page_type="overview", generated=True, updated=TODAY, source=meta["input_path"],
                    records=total, start=meta["first_start"], end=meta["last_start"]),
        "# ภาพรวมข้อมูลเหตุการณ์จราจร iTIC ปี 2569 (ม.ค.–พ.ย. 2026)\n",
        f"> **สรุปสั้น:** ชุดข้อมูลมี **{fmt(total)}** รายงาน (records) หลัง dedupe ด้วย `eid` จากรายงานดิบ {fmt(meta['raw_rows'])} แถว "
        f"ครอบคลุม {meta['first_start'][:10]} ถึง {meta['last_start'][:10]} รวม {meta['n_days']} วัน, "
        f"{meta['n_types']} ประเภทเหตุการณ์, {meta['n_provinces']} จังหวัด และ {meta['n_contributors']} ผู้รายงาน "
        f"จัดกลุ่มเป็นเหตุการณ์โดยประมาณได้ {fmt(meta.get('n_event_clusters', 0))} กลุ่ม\n",
        f"รายงานประเภทที่พบบ่อยที่สุดคือ **{type_link(top_type['code'], label=type_label(top_type['code']))}** "
        f"({fmt(top_type['records'])} รายงาน, {pct(top_type['records'], total)}) "
        f"รองลงมาคือ {type_link(top_type_sorted[1]['code'])} ({pct(top_type_sorted[1]['records'], total)}) และ "
        f"{type_link(top_type_sorted[2]['code'])} ({pct(top_type_sorted[2]['records'], total)}) "
        f"กรุงเทพมหานครมีสัดส่วน {pct(bangkok, total)} และเดือนที่พบมากที่สุดคือ "
        f"{_month_link(peak_month['month'])} ({fmt(peak_month['records'])} รายงาน)\n",
        "## ข้อมูลชุดนี้คืออะไร\n",
        "เป็นบันทึกรายงานเหตุการณ์ด้านการจราจรและเหตุการณ์ที่เกี่ยวข้อง (อุบัติเหตุ รถเสีย น้ำท่วม ฝนตก เพลิงไหม้ งานก่อสร้าง ประกาศ ฯลฯ) "
        "จากระบบ iTIC โดยรายงานมาจากหลายช่องทาง (เจ้าหน้าที่ หน่วยงาน อาสาสมัคร และประชาชน) แต่ละแถวคือรายงานหนึ่งครั้ง/หนึ่งการอัปเดต "
        "ไม่ใช่หนึ่งเหตุการณ์เชิงกายภาพเสมอไป รายละเอียดฟิลด์และข้อจำกัดดูที่ [schema.md](schema.md)\n",
        "## ตัวเลขสำคัญ\n",
        md_table(["ตัวชี้วัด", "ค่า"], [
            ["รายงานดิบในไฟล์ CSV", fmt(meta["raw_rows"]) + " แถว"],
            ["แถวซ้ำทุกคอลัมน์ (exact duplicates)", fmt(meta["exact_duplicate_rows"])],
            ["eid ที่มีข้อมูลขัดแย้งกัน (เลือกแถวที่ข้อมูลครบที่สุด)", fmt(meta["conflicting_eids"])],
            ["รายงาน (records) หลัง dedupe ด้วย `eid`", fmt(total)],
            ["กลุ่มเหตุการณ์โดยประมาณ (`event_cluster_id`)", fmt(meta.get("n_event_clusters", 0))],
            ["ช่วงวันที่เริ่มเหตุการณ์ (`start`)", f"{meta['first_start']} ถึง {meta['last_start']}"],
            ["จำนวนวันที่มีข้อมูล", fmt(meta["n_days"]) + " วัน"],
            ["จำนวนประเภทเหตุการณ์ (`type`)", meta["n_types"]],
            ["จำนวนจังหวัดที่พบ", f"{meta['n_provinces']} / 77 (+ ไม่ทราบพื้นที่ {fmt(q['unknown_province_records'])} รายงาน)"],
            ["จำนวนผู้รายงาน (`contributor`)", meta["n_contributors"]],
            ["วันที่พบมากที่สุด", f"{peak_day['date']} ({fmt(peak_day['records'])} รายงาน)"],
            ["ชั่วโมงที่พบบ่อยสุด", hour_label(int(top_hours.index[0])) + f" ({fmt(int(top_hours.iloc[0]))} รายงาน)"],
            ["วันในสัปดาห์ที่พบบ่อยสุด", max(wd, key=wd.get)],
            ["รายการที่ `stop` เป็นค่าเริ่มต้น 60 นาที", f"{fmt(q['default_stop_records'])} ({pct(q['default_stop_records'], total)})"],
            ["รายการที่เป็นการอัปเดต ('คืบหน้า'/'อัปเดต')", f"{fmt(q['update_records'])} ({pct(q['update_records'], total)})"],
            ["รายการที่ `start` ซ้ำกับรายงานอื่น (ชื่อ/พิกัดเดียวกัน)", f"{fmt(q.get('repeat_start_records', 0))} ({pct(q.get('repeat_start_records', 0), total)})"],
            ["รายการที่มีพิกัดไม่ถูกต้อง", fmt(q["invalid_geo_records"])],
            ["รายการที่มีชื่อถนน/ทางหลวง (`road`)", fmt(q.get("road_records", 0))],
        ]),
        "\n## องค์ประกอบตามประเภทเหตุการณ์\n",
        md_table(["รหัส", "ประเภท", "จำนวนรายงาน", "สัดส่วน", "กลุ่มเหตุการณ์โดยประมาณ", "มัธยฐานระยะเวลา (นาที)", "จังหวัดที่พบบ่อยสุด"],
                 [[t["code"], type_link(t["code"]), fmt(t["records"]), pct(t["records"], total),
                   fmt(t["event_clusters"]),
                   fmt(t["median_duration_min"]) if t["median_duration_min"] is not None else "—",
                   province_link(t["top_province"]) if t["top_province"] else "—"] for t in top_type_sorted]),
        "\n## การกระจายตามภูมิภาคและจังหวัด\n",
        md_table(["ภูมิภาค", "จำนวนรายงาน", "สัดส่วน"],
                 [[r, fmt(region_counts.get(r, 0)), pct(region_counts.get(r, 0), total)] for r in REGION_ORDER if r in region_counts]),
        "\n**15 จังหวัดที่พบบ่อยที่สุด** (ดูทั้งหมดที่ [provinces/index.md](provinces/index.md))\n",
        md_table(["อันดับ", "จังหวัด", "ภูมิภาค", "จำนวนรายงาน", "สัดส่วน", "ประเภทเด่น"],
                 [[i + 1, province_link(p["en"]), p["region"], fmt(p["records"]), pct(p["records"], total),
                   type_link(p["top_type_code"]) if p["top_type_code"] else "—"] for i, p in enumerate(top_prov)]),
        "\n## แนวโน้มรายเดือน\n",
        md_table(["เดือน", "จำนวนรายงาน", "สัดส่วน", "กลุ่มเหตุการณ์โดยประมาณ", "ประเภทสูงสุด", "จังหวัดสูงสุด"],
                 [[month_link(m["month"], label=month_label(m["month"])), fmt(m["records"]), pct(m["records"], total),
                   fmt(m["event_clusters"]), type_link(m["top_type_code"]),
                   province_link(m["top_province"]) if m["top_province"] != UNKNOWN_EN else "—"] for m in stats["by_month"]]),
        f"\nเดือนที่มีรายงานมากที่สุดคือ {_month_link(peak_month['month'])} และน้อยที่สุดคือ {_month_link(low_month['month'])} "
        "(รายละเอียดรายเดือนดูที่ [months/index.md](months/index.md))\n",
        "\n## เหตุการณ์ใหญ่ที่ควรอ่าน\n",
        "- [น้ำท่วม ก.ย.–ต.ค. 2026](events/flood-sep-oct-2026.md) — รายงานน้ำท่วม "
        f"{fmt(floods.get('records', 0))} รายการ; ก.ย. {fmt(sep.get('records', 0))} รายการ (กลุ่มเหตุการณ์โดยประมาณ {fmt(sep.get('event_clusters', 0))}), "
        f"ต.ค. {fmt(oct_.get('records', 0))} รายการ (กลุ่มเหตุการณ์โดยประมาณ {fmt(oct_.get('event_clusters', 0))}); "
        f"น้ำท่วมมีรายงาน `start` ซ้ำ {fmt(floods.get('repeat_start_records', 0))} รายการ ({pct(floods.get('repeat_start_records', 0), floods.get('records', 0))})\n",
        "- [เหตุการณ์ใหญ่ทั้งหมด](events/index.md) — การรวมรายงานซ้ำเป็นกลุ่มเหตุการณ์โดยประมาณ (heuristic; ไม่ใช่ความจริงเชิงกายภาพ)\n",
        "- [ถนน/ทางหลวงที่ถูกรายงานบ่อย](roads/index.md) — จัดกลุ่มตามชื่อถนน/ทางหลวงจริง\n",
        "- [จุดเสี่ยงเชิงพื้นที่](risk-points/index.md) — กริด densest ~1.1 กม. จากพิกัดที่ถูกต้อง\n",
        "\n## สถานที่/เส้นทางที่พบบ่อยที่สุด (hotspots, ชื่อ + จังหวัด)\n",
        md_table(["อันดับ", "สถานที่/เส้นทาง", "จังหวัด", "ชนิด", "จำนวนรายงาน", "สัดส่วน", "ประเภทเด่น"],
                 [[i + 1, esc(h["hotspot"]), esc(h["province_th"]), "ถนน" if h.get("kind") == "road" else "พื้นที่",
                   fmt(h["records"]), pct(h["records"], total), type_link(h["top_type_code"])]
                  for i, h in enumerate(stats["top_hotspots"][:15])]),
        "\nดู 60 อันดับแรกได้ที่ [hotspots.md](hotspots.md) (หมายเหตุ: นับจากคำในหัวเรื่อง ไม่ใช่จำนวนเหตุการณ์จริง)\n",
        "\n## ถนน/ทางหลวงที่ถูกรายงานบ่อย (5 อันดับแรก)\n",
        md_table(["ถนน/ทางหลวง", "จำนวนรายงาน", "จังหวัดที่พบบ่อยสุด", "ประเภทเด่น"],
                 [[f"[{esc(r['road'])}](roads/{r['slug']}.md)", fmt(r["records"]), province_link(r["top_province"]) if r["top_province"] else "—",
                   type_link(r["top_type_code"])] for r in top_road]) if top_road else "_ไม่มีข้อมูล_",
        "\n→ [ถนน/ทางหลวงทั้งหมด](roads/index.md)\n",
        "\n## รูปแบบเวลา\n",
        "**ชั่วโมงเริ่มเหตุการณ์ที่พบบ่อย 5 อันดับแรก**\n",
        md_table(["อันดับ", "ชั่วโมง", "จำนวนรายงาน", "สัดส่วน"],
                 [[i + 1, hour_label(int(h)), fmt(int(c)), pct(int(c), total)] for i, (h, c) in enumerate(top_hours.items())]),
        "\n**วันในสัปดาห์**\n",
        md_table(["วัน", "จำนวนรายงาน", "สัดส่วน"], [[d, fmt(wd[d]), pct(wd[d], total)] for d in WEEKDAY_TH]),
        "\n## วันที่พบรายงานมากที่สุด (10 อันดับ)\n",
        md_table(["อันดับ", "วันที่", "จำนวนรายงาน", "ประเภทเด่น"],
                 [[i + 1, d["date"], fmt(d["records"]),
                   type_link(int(df.loc[df["start_date"] == d["date"], "type"].value_counts().index[0]))]
                  for i, d in enumerate(stats["top_days"][:10])]),
        "\n## ผู้รายงาน (contributor)\n",
        "ผู้รายงานคือบัญชีที่ส่งข้อมูลเข้า iTIC ความครอบคลุมของข้อมูลจึงขึ้นกับพื้นที่และเวลาที่แต่ละบัญชีทำงาน "
        "ไม่ใช่การสุ่มตัวอย่างทั่วประเทศ\n",
        md_table(["อันดับ", "ผู้รายงาน (mask แล้ว)", "จำนวนรายงาน", "สัดส่วน"],
                 [[i + 1, mask_contributor(c["value"]), fmt(c["records"]), pct(c["records"], total)] for i, c in enumerate(contrib)]),
        "\n> หมายเหตุ: ชื่อบัญชีและอีเมลของผู้รายงานถูกปิดบางส่วน (mask) ก่อนเผยแพร่ — ค่าเต็มอยู่ในข้อมูลต้นทาง/`derived/stats.json` ซึ่งไม่เผยแพร่สาธารณะ\n",
        "\n## คุณภาพข้อมูลและข้อควรระวัง\n",
        f"- **แถวซ้ำ:** มีแถวซ้ำทุกคอลัมน์ {fmt(meta['exact_duplicate_rows'])} แถว (ลบออกแล้ว) และมี `eid` ที่ข้อมูลต่างกัน {fmt(meta['conflicting_eids'])} รหัส (เก็บแถวที่ข้อมูลครบที่สุด) เหลือ {fmt(total)} รายงาน\n"
        f"- **`stop` ไม่ใช่เวลาสิ้นสุดจริง:** {fmt(q['default_stop_records'])} รายการ ({pct(q['default_stop_records'], total)}) มีระยะเวลา 60 นาทีพอดี ซึ่งเป็นค่าเริ่มต้นของระบบ ไม่ควรใช้ `duration_min` เป็นระยะเวลาจริง\n"
        f"- **รายงานอัปเดตและรายงานซ้ำ:** {fmt(q['update_records'])} รายการ ({pct(q['update_records'], total)}) เป็นรายงานติดตาม ('คืบหน้า'/'อัปเดต') และมี {fmt(q.get('repeat_start_records', 0))} รายการที่มี `start` ซ้ำกับรายงานอื่น (ชื่อ/พิกัดเดียวกัน) เช่น น้ำท่วมจาก DOH Admin; การจัดกลุ่ม `event_cluster_id` เป็น heuristic\n"
        f"- **พิกัด:** {fmt(q['invalid_geo_records'])} รายการ มีพิกัดอยู่นอกประเทศไทย/เป็น 0,0 → ระบุจังหวัดไม่ได้ {fmt(q['unknown_province_records'])} รายการ (ใช้ spatial join แบบ simplified จึงอาจคลาดเคลื่อนใกล้ชายฝั่ง/ชายแดน)\n"
        f"- **ข้อความภาษาอังกฤษ:** `title_en` หายไป {fmt(q['missing_title_en'])} รายการ และ `description_en` หายไป {fmt(q['missing_description_en'])} รายการ (ข้อมูลไทยครบกว่า)\n"
        f"- **ระยะเวลาผิดปกติ:** duration ติดลบ {fmt(q['negative_duration_records'])} รายการ, ยาวกว่า 7 วัน {fmt(q['duration_gt_7d_records'])} รายการ (ส่วนใหญ่เป็นน้ำท่วม/แผนงานล่วงหน้า/ข้อมูลค้าง)\n"
        "- **อคติของผู้รายงาน:** เช่น RVP และ DOH Admin ส่งข้อมูลเฉพาะบางพื้นที่/บางประเภท; ตัวเลขจึงบอก 'จำนวนรายงาน' ไม่ใช่ความถี่ที่แท้จริงของเหตุการณ์\n"
        "- **ช่วงเวลา:** ข้อมูลเริ่ม 2026-01-01 ถึง 2026-11-30 (ยังไม่ครบปี 2026)\n"
        "- **รหัสประเภทและ hotspot:** อนุมานจากข้อความในหัวเรื่อง ไม่มี data dictionary ทางการในไฟล์\n",
        "\n## วิธีเริ่มใช้งาน\n",
        "- อยากรู้ความหมายของแต่ละคอลัมน์/รหัสประเภท → [schema.md](schema.md)\n"
        "- อยากดึงข้อมูลเอง (SQL/Python) → [queries.md](queries.md) และ `derived/incidents_clean.parquet`\n"
        "- อยากได้ข้อมูลตัวอย่างที่ลบ PII แล้ว → [samples/README.md](../samples/README.md) (`samples/incidents_sample.csv`)\n"
        "- อยากรู้ที่มาของข้อมูล เว็บ/API ของ iTIC Foundation และเงื่อนไขการใช้ → [sources.md](sources.md), [terms.md](terms.md), [log.md](log.md)\n",
        "\n## หน้าอื่นที่เกี่ยวข้อง\n",
        "- [index.md](index.md) — สารบัญทั้งหมด\n- [hotspots.md](hotspots.md) — สถานที่/เส้นทางที่พบบ่อย\n"
        "- [roads/index.md](roads/index.md) — ถนน/ทางหลวง\n- [risk-points/index.md](risk-points/index.md) — จุดเสี่ยงเชิงพื้นที่\n"
        "- [events/index.md](events/index.md) — เหตุการณ์ใหญ่\n- [notes/README.md](notes/README.md) — บันทึกและบทวิเคราะห์\n",
    ]
    write_text(WIKI / "overview.md", "\n".join(parts))


# --------------------------------------------------------------------------
# Schema
# --------------------------------------------------------------------------
def write_schema_page(stats: dict) -> None:
    total = stats["meta"]["records"]
    q = stats["quality"]
    trows = []
    for code, m in sorted(TYPE_META.items()):
        t = next(x for x in stats["by_type"] if x["code"] == code)
        trows.append([code, f"[{m['th']}](types/{m['slug']}.md)", m["en"], fmt(t["records"]), pct(t["records"], total)])
    text = [
        frontmatter(page_type="schema", generated=True, updated=TODAY),
        "# Schema — โครงสร้างข้อมูลและนิยาม\n",
        "> **สรุปสั้น:** ไฟล์ต้นทาง `data/incidents/event2026.csv` เป็น CSV (UTF-8 with BOM) 11 คอลัมน์; "
        "ไฟล์ที่ทำความสะอาดแล้ว `derived/incidents_clean.parquet` เพิ่มคอลัมน์คำนวณ (จังหวัด ภูมิภาค เวลา hotspot ถนน กลุ่มเหตุการณ์ ฯลฯ)\n",
        "## 1) ฟิลด์ในไฟล์ต้นทาง (`event2026.csv`)\n",
        md_table(["คอลัมน์", "ชนิด", "ความหมาย", "หมายเหตุ"], [
            ["`eid`", "integer", "รหัสเหตุการณ์/รายงาน", "ไม่ซ้ำทุกแถวโดยสมบูรณ์ — มีแถวซ้ำและ eid ซ้ำ (ดู overview)"],
            ["`title`", "string (ไทย)", "หัวเรื่องสั้นของเหตุการณ์", "มักขึ้นต้นด้วยประเภท เช่น 'อุบัติเหตุ ...', 'น้ำท่วม ...'"],
            ["`title_en`", "string (อังกฤษ)", "หัวเรื่องภาษาอังกฤษ", f"หายไป {fmt(q['missing_title_en'])} รายการ"],
            ["`description`", "string (ไทย)", "รายละเอียดเหตุการณ์ (หลายบรรทัดได้)", f"หายไป {fmt(q['missing_description'])} รายการ"],
            ["`description_en`", "string (อังกฤษ)", "รายละเอียดภาษาอังกฤษ", f"หายไป {fmt(q['missing_description_en'])} รายการ"],
            ["`latitude`", "float", "ละติจูด (WGS84)", "มี 0,0 และค่านอกประเทศไทยบางรายการ"],
            ["`longitude`", "float", "ลองจิจูด (WGS84)", ""],
            ["`type`", "integer", "รหัสประเภทเหตุการณ์ (1–20 เฉพาะที่มีในข้อมูล)", "ดูตารางรหัสด้านล่าง"],
            ["`start`", "datetime `YYYY-MM-DD HH:MM:SS`", "วันเวลาที่เริ่ม/รายงานเหตุการณ์", "ใช้เป็นแกนเวลาหลัก"],
            ["`stop`", "datetime", "วันเวลาที่ระบบปิดรายการ (ไม่ใช่เวลาสิ้นสุดจริงเสมอไป)", "ส่วนใหญ่ = start + 60 นาที (ค่าเริ่มต้นระบบ)"],
            ["`contributor`", "string", "บัญชีผู้ส่งรายงาน", "มีทั้งบัญชีเจ้าหน้าที่ หน่วยงาน และประชาชน; หน้าเผยแพร่ masks ชื่อ/อีเมล"],
        ]),
        "\n## 2) คอลัมน์ที่เพิ่มใน `derived/incidents_clean.parquet`\n",
        "หนึ่งแถวต่อหนึ่ง `eid` (dedupe: เก็บแถวที่มีข้อมูลครบที่สุดถ้าซ้ำ) เรียงตาม `start`\n",
        md_table(["คอลัมน์", "ชนิด", "ที่มา/นิยาม"], [
            ["คอลัมน์ต้นทางทั้งหมด 11 ตัว", "—", "คงค่าเดิม (ยกเว้น `start`/`stop` เป็น timestamp)"],
            ["`type_th`, `type_en`, `type_slug`", "string", "ชื่อประเภทไทย/อังกฤษ/สลักจากรหัส `type` (ดูตารางรหัส)"],
            ["`duration_min`", "float", "`(stop - start)` เป็นนาที; ระวังค่าเริ่มต้น 60 นาที"],
            ["`stop_is_default`", "boolean", "true เมื่อ `duration_min == 60` (น่าสงสัยว่าเป็นค่าเริ่มต้นระบบ)"],
            ["`is_update`", "boolean", "true เมื่อหัวเรื่องมีคำว่า 'คืบหน้า' / 'อัพเดท' / 'อัปเดต'"],
            ["`passability`", "string", "เฉพาะ `type = 6` (น้ำท่วม): 'ผ่านได้' | 'ผ่านไม่ได้' | 'ไม่ระบุ'; ประเภทอื่นเป็นค่าว่าง"],
            ["`province_en`, `province_th`, `province_slug`, `region_th`", "string", "จังหวัด/ภูมิภาคจาก spatial join กับ GeoJSON (within → nearest ≤ 3 กม. → ค้นชื่อจังหวัดในข้อความ); ถ้าไม่ได้ = 'Unknown'/'ไม่ทราบพื้นที่'"],
            ["`start_date`, `month`, `hour`, `weekday_num`, `weekday_th`", "string/integer", "ส่วนประกอบเวลาจาก `start`"],
            ["`title_place`", "string", "ข้อความสถานที่ที่ตัดคำนำหน้าประเภทออกจาก `title`"],
            ["`hotspot`", "string", "`title_place` ที่ปรับมาตรฐาน: ตัดขาเข้า/ขาออก, ตัดวงเล็บชื่ออื่น, ยุบเลขทางหลวงเป็น 'ทางหลวง N'; ค่าว่าง = ไม่ระบุสถานที่"],
            ["`hotspot_kind`", "string", "`road` (ขึ้นต้นด้วย ถนน/ทางหลวง/แยก/สะพาน/... ) | `place` (พื้นที่/สถานที่) | `unknown`; heuristic จากชื่อ"],
            ["`hotspot_key`", "string", "`hotspot|province_en` — คีย์จัดกลุ่ม hotspot ไม่ให้ชื่อเดียวกันข้ามจังหวัดปนกัน"],
            ["`road`", "string", "ชื่อถนน/ทางหลวงหลักที่สกัดจาก hotspot (เช่น 'ทางหลวง 1', 'ถนนพหลโยธิน'); ว่างถ้าไม่ใช่ถนน"],
            ["`event_cluster_id`", "integer", "**กลุ่มเหตุการณ์โดยประมาณ (heuristic)**: รวมรายงานประเภทเดียวกัน จังหวัดเดียวกัน hotspot เดียวกัน (± กริดพิกัด ~1.1 กม.) ที่ `start` ห่างกันไม่เกิน 24 ชม. (น้ำท่วม) หรือ 6 ชม. (ประเภทอื่น); ใช้ `start` เท่านั้น, พิกัดไม่ถูกต้องแยกกลุ่ม"],
            ["`is_cluster_first`", "boolean", "true สำหรับรายงานแรกสุด (earliest `start`) ในกลุ่มเหตุการณ์โดยประมาณ"],
            ["`cluster_report_count`", "integer", "จำนวนรายงานในกลุ่มเหตุการณ์โดยประมาณของแถวนี้"],
            ["`repeat_start_group_size`", "integer", "จำนวนรายงานที่มี type+title+start+พิกัด (ทศนิยม 5 ตำแหน่ง) เหมือนกัน"],
            ["`is_repeat_start`", "boolean", "true เมื่อมีรายงานอื่นที่ type+title+start+พิกัดเดียวกัน (สัญญาณรายงานซ้ำ/นำเข้าเป็นชุด)"],
            ["`is_latest_repeat`", "boolean", "true สำหรับรายงานที่มี `stop` ล่าสุดในกลุ่ม start/title/พิกัดเดียวกัน (ใช้ประกอบการตรวจรายงานซ้ำ ไม่ใช่การ dedupe)"] ,
        ]),
        "\n> **ข้อจำกัดของ event_cluster_id:** เป็นการเดาเชิงกฎจากข้อมูล ไม่ใช่ความจริงเชิงกายภาพ; รายงานเดียวกันอาจถูกแยกกลุ่มถ้าพิกัดหรือชื่อ hotspot ต่างกัน และเหตุการณ์คนละครั้งในจุดเดิมภายใน 24 ชม. อาจถูกรวมกลุ่มเดียวกัน ดู методที่ [events/index.md](events/index.md) และ [notes/README.md](notes/README.md)\n",
        "\n## 3) รหัสประเภทเหตุการณ์ (`type`)\n",
        "รหัสและชื่อประเภทอนุมานจากคำนำหน้าหัวเรื่องที่พบในข้อมูล (ไม่ได้มาจาก data dictionary ทางการ) — ตรวจสอบตัวอย่างได้ในหน้าแต่ละประเภท\n",
        md_table(["รหัส", "ประเภท", "English", "จำนวนรายงาน", "สัดส่วน"], trows),
        "\n## 4) กฎการทำความสะอาด (ลำดับที่สคริปต์ทำ)\n",
        f"1. อ่าน CSV แบบ `utf-8-sig`: ได้ {fmt(stats['meta']['raw_rows'])} แถว (รวม batch ที่ ingest เพิ่ม ถ้ามี)\n"
        f"2. ลบแถวซ้ำทุกคอลัมน์: เหลือ {fmt(stats['meta']['raw_rows'] - stats['meta']['exact_duplicate_rows'])} แถว (ลบ {fmt(stats['meta']['exact_duplicate_rows'])})\n"
        f"3. จัดกลุ่มด้วย `eid` และเก็บแถวที่จำนวนฟิลด์ไม่ว่างมากที่สุด (ถ้าเท่ากันเลือก `description_en` ยาวกว่า): ได้ {fmt(total)} แถว (มี {fmt(stats['meta']['conflicting_eids'])} eid ที่ข้อมูลต่างกัน)\n"
        "4. แปลง `start`/`stop` เป็น datetime, คำนวณ `duration_min`, `stop_is_default`, `is_update`, `passability`\n"
        "5. จับคู่จังหวัดจากพิกัดด้วย GeoJSON (`scripts/data/thailand_provinces.geojson`, ที่มา apisit/thailand.json)\n"
        "6. สร้าง `month`, `hour`, `weekday_th`, `title_place`, `hotspot`, `hotspot_kind`, `hotspot_key`, `road`\n"
        "7. จัดกลุ่มเหตุการณ์โดยประมาณ (`event_cluster_id`, `is_cluster_first`, `cluster_report_count`) และตั้งค่าธงรายงานซ้ำ (`is_repeat_start` ฯลฯ)\n",
        "\n## 5) ข้อจำกัดสำคัญ\n",
        "- `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที — **ห้ามตีความเป็นระยะเวลาที่เกิดขึ้นจริง**\n",
        "- `eid` ซ้ำได้หลายแถวในข้อมูลดิบ (ส่วนใหญ่แถวซ้ำกันเป๊ะ) — หลัง dedupe แล้ว 1 แถว = 1 eid\n",
        "- รายงาน 'คืบหน้า' เป็นคนละ eid กับเหตุการณ์แรก และมีรายงานซ้ำ/นำเข้าเป็นชุด — ตัวเลขทุกหน้าคือ **จำนวนรายงาน (records)** ไม่ใช่จำนวนเหตุการณ์จริง; ใช้ `event_cluster_id` เป็นเพียงการประมาณ\n",
        "- ข้อมูลครอบคลุม 2026-01-01 ถึง 2026-11-30 เท่านั้น\n",
        "- ประเภทและ hotspot เป็นการจัดหมวดจากข้อความอัตโนมัติ อาจมีคลาดเคลื่อน (ดูข้อจำกัดวิธีใน [notes/README.md](notes/README.md))\n",
        "\n- [กลับไปภาพรวม](overview.md) | [คู่มือ query](queries.md)\n",
    ]
    write_text(WIKI / "schema.md", "\n".join(text))


# --------------------------------------------------------------------------
# Queries
# --------------------------------------------------------------------------
def write_queries_page(stats: dict) -> None:
    total = stats["meta"]["records"]
    text = f"""---
page_type: query_cookbook
generated: true
updated: {TODAY}
---

# คู่มือการ query ข้อมูล (Query cookbook)

> **สรุปสั้น:** ไฟล์วิเคราะห์หลักคือ `derived/incidents_clean.parquet` ({fmt(total)} รายงานหลัง dedupe) รัน SQL ด้วย DuckDB หรืออ่านด้วย pandas/pyarrow ตัวอย่างด้านล่างรันจากโฟลเดอร์รากของโปรเจกต์

## DuckDB (แนะนำ)

```sql
-- 1) ภาพรวมตามประเภท เรียงมากไปน้อย
SELECT type, type_th, type_en, count(*) AS records
FROM read_parquet('derived/incidents_clean.parquet')
GROUP BY ALL
ORDER BY records DESC;

-- 2) 10 จังหวัดที่มีรายงานมากที่สุด
SELECT province_th, region_th, count(*) AS records
FROM read_parquet('derived/incidents_clean.parquet')
WHERE province_en <> 'Unknown'
GROUP BY ALL
ORDER BY records DESC
LIMIT 10;

-- 3) hotspot แบบชื่อ + จังหวัด (ไม่ปนชื่อเดียวกันข้ามจังหวัด)
SELECT hotspot, province_en, hotspot_kind, count(*) AS records
FROM read_parquet('derived/incidents_clean.parquet')
WHERE hotspot <> ''
GROUP BY ALL
ORDER BY records DESC
LIMIT 20;

-- 4) ถนน/ทางหลวงที่ถูกรายงานบ่อย
SELECT road, count(*) AS records, count(DISTINCT province_en) AS provinces
FROM read_parquet('derived/incidents_clean.parquet')
WHERE road <> ''
GROUP BY road
ORDER BY records DESC
LIMIT 20;

-- 5) กลุ่มเหตุการณ์โดยประมาณของน้ำท่วม (heuristic)
SELECT event_cluster_id, count(*) AS reports, min(start) AS first_start,
       max(start) AS last_start, any_value(province_th) AS province_th,
       any_value(hotspot) AS hotspot
FROM read_parquet('derived/incidents_clean.parquet')
WHERE type = 6
GROUP BY event_cluster_id
ORDER BY reports DESC
LIMIT 20;

-- 6) รายงานที่ start ซ้ำกัน (สัญญาณรายงานซ้ำ/นำเข้าเป็นชุด)
SELECT type_th, title, start, latitude, longitude, count(*) AS reports,
       list(eid) AS eids
FROM read_parquet('derived/incidents_clean.parquet')
WHERE is_repeat_start
GROUP BY ALL
ORDER BY reports DESC
LIMIT 20;

-- 7) น้ำท่วม: จำนวนตามสถานะการผ่านได้ และจังหวัด
SELECT province_th, passability, count(*) AS records
FROM read_parquet('derived/incidents_clean.parquet')
WHERE type = 6
GROUP BY ALL
ORDER BY province_th, passability;

-- 8) รายงานที่เป็นการอัปเดต ('คืบหน้า') มากที่สุด
SELECT type_th, count(*) FILTER (WHERE is_update) AS updates,
       count(*) AS records,
       round(100.0 * count(*) FILTER (WHERE is_update) / count(*), 1) AS update_pct
FROM read_parquet('derived/incidents_clean.parquet')
GROUP BY ALL
ORDER BY update_pct DESC;

-- 9) จุดเสี่ยงเชิงพื้นที่: กริด ~1.1 กม. ที่มีรายงานหนาแน่น
SELECT round(latitude, 2) AS lat, round(longitude, 2) AS lon,
       any_value(province_th) AS province_th, count(*) AS records
FROM read_parquet('derived/incidents_clean.parquet')
WHERE geo_valid AND province_en <> 'Unknown'
GROUP BY lat, lon
HAVING count(*) >= 5
ORDER BY records DESC
LIMIT 20;

-- 10) ตรวจสอบคุณภาพ: สัดส่วน stop ที่เป็นค่าเริ่มต้น 60 นาที
SELECT type_th, count(*) AS records, round(100.0 * avg(stop_is_default::INT), 1) AS default_stop_pct
FROM read_parquet('derived/incidents_clean.parquet')
GROUP BY ALL
ORDER BY records DESC;
```

## Python (pandas / pyarrow)

```python
import pandas as pd

df = pd.read_parquet("derived/incidents_clean.parquet")
print(df.shape)                                   # ({fmt(total)}, {stats.get('n_columns', '—')} คอลัมน์)
print(df["type_th"].value_counts().head(10))       # ตามประเภท
print(df.groupby("month").size())                  # รายเดือน
print(df[(df["type"] == 6) & (df["passability"] == "ผ่านไม่ได้")][["eid", "start", "province_th", "title"]])
print(df.groupby(["hotspot", "province_en"]).size().sort_values(ascending=False).head(10))
print(df[df["is_cluster_first"]].groupby("type_th").size())   # จำนวนกลุ่มเหตุการณ์โดยประมาณ

# กรองช่วงเวลาและพื้นที่
sub = df[(df["start"] >= "2026-09-01") & (df["start"] < "2026-10-01") & (df["province_en"] == "Bangkok Metropolis")]
print(len(sub), sub["hotspot"].value_counts().head(10))
```

## ไฟล์ที่ใช้ได้

- `derived/incidents_clean.parquet` — ตารางหลักหนึ่งแถวต่อ `eid` (ดูฟิลด์ใน [schema.md](schema.md))
- `derived/stats.json` — ค่าสรุปทั้งหมดที่ใช้สร้างวิกิ (`by_type`, `by_province`, `by_month`, `top_hotspots`, `roads`, `risk_points`, `floods`, `quality` ฯลฯ)
- `derived/incidents_clean.csv.gz` — สำเนา CSV แบบ gzip สำหรับเครื่องมือที่ไม่รองรับ Parquet
- `samples/incidents_sample.csv` — ตัวอย่างข้อมูลที่ลบ PII แล้ว (สำหรับ repo สาธารณะ)

## ข้อควรระวังเวลาตีความผลลัพธ์

- `count(*)` = **จำนวนรายงาน (records)** ไม่ใช่จำนวนเหตุการณ์จริง (มีรายงาน 'คืบหน้า' และรายงานซ้ำ)
- อย่าใช้ `duration_min` เป็นระยะเวลาจริง เพราะ {pct(stats['quality']['default_stop_records'], total)} ของแถวเป็นค่าเริ่มต้น 60 นาที
- `event_cluster_id` เป็น heuristic (ดู [schema.md](schema.md))
- ข้อมูลครอบคลุมเฉพาะปี 2026 ถึงเดือนพฤศจิกายน และพื้นที่/ประเภทขึ้นกับผู้รายงานแต่ละกลุ่ม

- [กลับไปภาพรวม](overview.md) | [schema](schema.md) | [เงื่อนไขข้อมูล](terms.md)
"""
    write_text(WIKI / "queries.md", text)


# --------------------------------------------------------------------------
# Sources
# --------------------------------------------------------------------------
def write_sources_page(stats: dict, input_path: Path) -> None:
    meta = stats["meta"]
    def info(p: Path):
        if not p.exists():
            return ["—", "—", "—"]
        return [f"`{p.relative_to(ROOT).as_posix()}`", fmt(p.stat().st_size) + " bytes", f"`{sha256_of(p)[:16]}…`"]
    text = [
        frontmatter(page_type="sources", generated=True, updated=TODAY),
        "# แหล่งข้อมูลและไฟล์ที่สร้าง (Sources & artifacts)\n",
        "> **สรุปสั้น:** ข้อมูลดิบคือ `data/incidents/event2026.csv` (ไม่ได้แก้ไข) "
        "ไฟล์ที่วิเคราะห์ได้คือ `derived/incidents_clean.parquet` และเอกสารวิกิทั้งหมดสร้างจากสคริปต์ `scripts/build_wiki.py` "
        "(แพ็กเกจ `scripts/iticwiki/`)\n",
        "## ไฟล์ต้นทาง (raw — ห้ามแก้)\n",
        md_table(["รายการ", "ค่า"], [
            ["path", f"`{meta['input_path']}`"],
            ["ขนาดไฟล์", f"{fmt(meta['source_bytes'])} bytes"],
            ["SHA-256", f"`{meta['source_sha256']}`"],
            ["encoding", "UTF-8 with BOM (`utf-8-sig`)"],
            ["จำนวนแถว", f"{fmt(meta['raw_rows'])} แถว (รวม incremental ingest {fmt(meta.get('incremental_rows', 0))} แถว; ฟิลด์มี multiline)"],
            ["คอลัมน์", "`eid, title, title_en, description, description_en, latitude, longitude, type, start, stop, contributor`"],
            ["ช่วงข้อมูล", f"{meta['first_start']} ถึง {meta['last_start']}"],
            ["วันที่ build", meta["generated_on"]],
        ]),
        "\n## ไฟล์ที่สร้าง (derived — ไม่ commit ขึ้น repo สาธารณะ)\n",
        md_table(["ไฟล์", "ขนาด", "SHA-256 (16 ตัวแรก)"], [info(DERIVED / "incidents_clean.parquet"),
                                                             info(DERIVED / "incidents_clean.csv.gz"),
                                                             info(DERIVED / "stats.json")]),
        "\n- `derived/incidents_clean.parquet` — ตารางหลัก {n} แถว (1 แถว/1 eid) ดู schema ที่ [schema.md](schema.md)\n"
        "- `derived/incidents_clean.csv.gz` — สำเนา CSV แบบ gzip\n"
        "- `derived/stats.json` — ค่าสรุปทั้งหมดที่ใช้สร้างหน้า wiki (มีชื่อผู้รายงานเต็ม — ห้ามเผยแพร่)\n"
        "- `derived/analysis_context.json` — token/ขอบเขต eid สำหรับ lint บทวิเคราะห์ (local)\n".format(n=fmt(meta["records"])),
        "\n## ตัวอย่างข้อมูลสำหรับ repo สาธารณะ\n",
        "- `samples/incidents_sample.csv` — ตัวอย่างแบบ stratified ขนาดเล็กจากข้อมูลจริง โดย **ลบ/ปิดบังอีเมล เบอร์โทร และชื่อบัญชี (`itic.*`)** แล้ว (ดู [samples/README.md](../samples/README.md))\n",
        "- `ui/data.js` — ข้อมูลที่ UI ใช้ (หน้า + ลิงก์ + สถิติ + charts/แผนที่); ไม่มีอีเมลผู้รายงาน\n",
        "\n## แหล่งอ้างอิงภายนอกและช่องทางของ iTIC Foundation\n",
        _external_md(),
        "\n- [iTIC Foundation](https://iticfoundation.org) — มูลนิธิ/หน่วยงานเจ้าของข้อมูลและระบบ iTIC\n"
        "- [iTIC Accidents API (Swagger UI)](https://api.iticfoundation.org/#/Accidents) — API ข้อมูลอุบัติเหตุแยกต่างหาก (ต้อง login เพื่อขอ JWT; ข้อมูล severity/deaths/injuries คนละชุดกับ `event2026.csv` นี้ — **ห้ามนำตัวเลขมารวมกับ 68,012 รายงานตรง ๆ**)\n"
        "- [Traffic Data Hub / Open Data Sharing](https://iticfoundation.org/open-data-sharing/) — ช่องทางแบ่งปันข้อมูลของมูลนิธิ\n"
        "- ขอบเขตจังหวัดไทย (GeoJSON แบบ simplified 77 จังหวัด): `apisit/thailand.json` → `thailandWithName.json` (คัดลอกไว้ที่ `scripts/data/thailand_provinces.geojson`) ใช้เฉพาะการจับคู่พิกัด→จังหวัด\n"
        "- ชื่อประเภทเหตุการณ์และ hotspot: อนุมานจากข้อความในชุดข้อมูลเอง ไม่มีแหล่งภายนอก\n",
        "\n## เงื่อนไขและใบอนุญาต\n",
        "- เงื่อนไขการใช้ข้อมูล (รวมข้อมูลจาก RVP และ DOH): [terms.md](terms.md) และ [`DATA_TERMS.md`](../DATA_TERMS.md)\n",
        "- โค้ดใน repo: [`LICENSE`](../LICENSE) (MIT) — แยกจากเงื่อนไขข้อมูล\n",
        "\n## วิธีสร้างใหม่\n",
        "```bash\npython scripts/build_wiki.py\n# หรือระบุไฟล์อื่น\npython scripts/build_wiki.py --input data/incidents/event2026.csv\n# เพิ่มข้อมูลจาก feed ทีละส่วน (idempotent)\npython scripts/ingest.py add path/to/feed.csv\npython scripts/lint_wiki.py\n```\n",
        "- [กลับไปภาพรวม](overview.md) | [log.md](log.md)\n",
    ]
    write_text(WIKI / "sources.md", "\n".join(text))


# --------------------------------------------------------------------------
# Index
# --------------------------------------------------------------------------
def write_index(stats: dict) -> None:
    total = stats["meta"]["records"]
    top_types = sorted(stats["by_type"], key=lambda t: -t["records"])
    floods = stats.get("floods", {})
    text = [
        frontmatter(page_type="index", generated=True, updated=TODAY, records=total),
        "# iTIC Traffic Incident Wiki — สารบัญ (Index)\n",
        "> **สรุปสั้น:** วิกิสำหรับ LLM/มนุษย์ สรุปข้อมูลเหตุการณ์จราจร iTIC ปี 2026 (ม.ค.–พ.ย.) "
        f"จาก `data/incidents/event2026.csv` — {fmt(stats['meta']['raw_rows'])} แถวดิบ → **{fmt(total)}** รายงาน (records) หลัง dedupe, "
        f"{stats['meta']['n_types']} ประเภท, {stats['meta']['n_provinces']} จังหวัด, {stats['meta']['n_contributors']} ผู้รายงาน, "
        f"กลุ่มเหตุการณ์โดยประมาณ {fmt(stats['meta'].get('n_event_clusters', 0))} กลุ่ม\n",
        "## เริ่มอ่านตรงนี้\n",
        "| หน้า | เนื้อหา |\n| --- | --- |\n"
        "| [overview.md](overview.md) | ภาพรวม ตัวเลขสำคัญ แนวโน้ม ภูมิภาค ผู้รายงาน คุณภาพข้อมูล และข้อควรระวัง |\n"
        "| [schema.md](schema.md) | นิยามทุกคอลัมน์ รหัสประเภททั้ง 18 รหัส กฎทำความสะอาด ข้อจำกัดของ event_cluster_id |\n"
        "| [hotspots.md](hotspots.md) | hotspot แบบชื่อ + จังหวัด แยกถนน/พื้นที่ พร้อมจุดหนาแน่น |\n"
        "| [roads/index.md](roads/index.md) | หน้ารายถนน/ทางหลวง (ถนน/ทางหลวงที่ถูกรายงานบ่อย) |\n"
        "| [risk-points/index.md](risk-points/index.md) | จุดเสี่ยงเชิงพื้นที่ (กริด ~1.1 กม. ที่หนาแน่น) |\n"
        "| [events/index.md](events/index.md) | เหตุการณ์ใหญ่ เช่น น้ำท่วม ก.ย.–ต.ค. 2026 พร้อมการรวมรายงานซ้ำ |\n"
        "| [queries.md](queries.md) | ตัวอย่าง DuckDB SQL และ pandas สำหรับดึงข้อมูลเอง |\n"
        "| [sources.md](sources.md) | ที่มา SHA-256 ไฟล์ derived และลิงก์เว็บ/API ของ iTIC Foundation |\n"
        "| [terms.md](terms.md) | เงื่อนไขการใช้ข้อมูล (RVP/DOH/iTIC) และลิงก์ DATA_TERMS.md |\n"
        "| [log.md](log.md) | บันทึกการ build/แก้ไขวิกิ |\n"
        "| [notes/README.md](notes/README.md) | บันทึกที่มนุษย์/LLM เขียน (ไม่ถูกเขียนทับ) และวิธีเขียนบทวิเคราะห์ |\n",
        "## ประเภทเหตุการณ์ (Incident types)\n",
        md_table(["รหัส", "ประเภท", "จำนวนรายงาน", "สัดส่วน"],
                 [[t["code"], type_link(t["code"], label=f"{t['th']} ({t['en']})"), fmt(t["records"]), pct(t["records"], total)] for t in top_types]),
        "\n→ [หน้าสรุปทุกประเภท](types/index.md)\n",
        "## จังหวัด (Provinces)\n",
        f"มีหน้าแยกครบทั้ง {stats['meta']['n_provinces']} จังหวัด + กลุ่มไม่ทราบพื้นที่ — ดูตารางทั้งหมดที่ [provinces/index.md](provinces/index.md)\n",
        "10 จังหวัดแรก: " + ", ".join(
            province_link(p["en"], label=f"{p['th']} ({fmt(p['records'])})") for p in stats["by_province"][:10]
        ) + "\n",
        "\n## เดือน (Months)\n",
        " | ".join(month_link(m["month"]) for m in stats["by_month"]) + "\n",
        "\n→ [หน้าสรุปทุกเดือน](months/index.md)\n",
        "\n## ข้อมูลเชิงเครื่อง (Machine-readable)\n",
        "- `samples/incidents_sample.csv` — ตัวอย่างข้อมูลที่ลบ PII แล้ว (อยู่ใน repo) — ดู [samples/README.md](../samples/README.md)\n"
        "- `derived/incidents_clean.parquet` — ตารางหลัก ({n} รายงาน, 1 แถว/1 eid) พร้อมคอลัมน์คำนวณ (local/gitignored)\n"
        "- `derived/incidents_clean.csv.gz` — สำเนา CSV แบบ gzip (local)\n"
        "- `derived/stats.json` — ค่าสรุปทั้งหมด (local; มีชื่อผู้รายงานเต็ม)\n"
        "- `scripts/build_wiki.py` + `scripts/iticwiki/` — สคริปต์สร้างวิกิและ derived ทั้งหมด\n"
        "- `scripts/lint_wiki.py` — ตรวจคุณภาพ/หลักฐาน/ความขัดแย้ง/ล้าสมัย\n"
        "- `scripts/ingest.py` — นำเข้า feed เพิ่มทีละส่วนแบบ idempotent\n"
        "- `ui/index.html` — UI อ่านวิกิ + กราฟความรู้แบบ Obsidian + แดชบอร์ด/แผนที่ (เปิดได้ทันที)\n"
        "- `llms.txt` — จุดเริ่มต้นสำหรับ LLM (llmstxt.org)\n"
        "- `AGENTS.md` — กติกาการดูแลวิกิสำหรับ AI agent\n"
        "- `templates/` — template ของ README.md, AGENTS.md, llms.txt\n"
        "- `LICENSE` (โค้ด MIT) / `DATA_TERMS.md` (เงื่อนไขข้อมูล RVP/DOH/iTIC)\n".format(n=fmt(total)),
        "\n## แหล่งข้อมูลภายนอก (iTIC Foundation)\n",
        _external_md(),
        "\n> ข้อมูลจาก API อุบัติเหตุของ iTIC Foundation เป็นคนละชุดกับ `event2026.csv` (ต้อง login, เป็นข้อมูล accident/severity) ห้ามนำมารวมกับจำนวนรายงานในวิกินี้โดยตรง\n",
        "\n## แผนผังโฟลเดอร์\n",
        "```text\ndata/incidents/event2026.csv        # raw (symlink, ห้ามแก้; gitignored)\ndata/ingest/                        # incremental feed store (gitignored)\nscripts/build_wiki.py               # CLI บาง ๆ\nscripts/iticwiki/                   # package: config, clean, stats, entities, pages, ui, lint, ingest\nscripts/lint_wiki.py, scripts/ingest.py, scripts/data/thailand_provinces.geojson\ntemplates/                          # README.md.tmpl, AGENTS.md.tmpl, llms.txt.tmpl\nsamples/                            # ตัวอย่างข้อมูลที่ลบ PII แล้ว\nderived/                            # parquet, csv.gz, stats.json, README.md (gitignored)\nwiki/                               # index, overview, schema, hotspots, queries, sources, terms, log\nwiki/types/       index.md + 18 ประเภท\nwiki/provinces/   index.md + 77 จังหวัด + unknown\nwiki/months/      index.md + 11 เดือน\nwiki/roads/       index.md + หน้าroads\nwiki/risk-points/ index.md + หน้าจุดเสี่ยง\nwiki/events/      index.md + เหตุการณ์ใหญ่\nwiki/notes/       บันทึกที่แก้มือได้ + analyses/<kind>/<slug>.md\nui/               static UI + data.js (generated)\n```\n",
    ]
    write_text(WIKI / "index.md", "\n".join(text))


# --------------------------------------------------------------------------
# Log and derived docs
# --------------------------------------------------------------------------
def write_log(stats: dict, lint_ok: bool | None = None) -> None:
    log = WIKI / "log.md"
    meta = stats["meta"]
    sig = f"{TODAY} | sha256:{meta['source_sha256'][:12]} | records:{meta['records']} | inc:{meta.get('incremental_rows', 0)}"
    existing = log.read_text(encoding="utf-8") if log.exists() else (
        "---\npage_type: log\ngenerated: false\n---\n\n# Build & maintenance log\n\n"
        "บันทึกการสร้าง/แก้ไขวิกิ (ใหม่สุดอยู่ท้ายสุด) — generated pages ห้ามแก้มือ "
        "ให้แก้ `scripts/iticwiki/` หรือ `templates/` แล้วรัน `python scripts/build_wiki.py` ใหม่\n\n")
    if sig in existing:
        return
    page_count = len(list(WIKI.rglob("*.md"))) + (1 if not log.exists() else 0)
    entry = (f"## {TODAY} — build wiki (v2)\n"
             f"- build signature: {sig}\n"
             f"- input: `{meta['input_path']}` (sha256 `{meta['source_sha256'][:16]}…`, {fmt(meta['source_bytes'])} bytes)\n"
             f"- raw rows: {fmt(meta['raw_rows'])} (incremental {fmt(meta.get('incremental_rows', 0))}) → records: {fmt(meta['records'])} "
             f"(exact dup {fmt(meta['exact_duplicate_rows'])}, conflicting eids {fmt(meta['conflicting_eids'])})\n"
             f"- coverage: {meta['first_start']} → {meta['last_start']}; {meta['n_types']} types, {meta['n_provinces']} provinces "
             f"(+{fmt(stats['quality']['unknown_province_records'])} unknown), {meta['n_contributors']} contributors; "
             f"event clusters (heuristic) {fmt(meta.get('n_event_clusters', 0))}\n"
             f"- generated: {page_count} wiki pages + derived artifacts + ui/data.js + templates -> README/AGENTS/llms + samples\n"
             f"- new pages: roads, risk-points, events (flood Sep–Oct 2026), terms; analyses in wiki/notes/analyses/\n"
             f"- notes/analyses: human/LLM blocks validated by lint (citations + tokens)\n"
             f"- lint: {'checked' if lint_ok else 'run scripts/lint_wiki.py'}\n\n")
    write_text(log, existing + entry)


def write_derived_readme(stats: dict, n_columns: int | None = None) -> None:
    meta = stats["meta"]
    cols = f" ({n_columns} คอลัมน์)" if n_columns else ""
    text = f"""# derived/ — ข้อมูลที่ทำความสะอาดแล้ว

สร้างโดย `scripts/build_wiki.py` (ห้ามแก้มือ) — build วันที่ {TODAY}

| ไฟล์ | รายละเอียด |
| --- | --- |
| `incidents_clean.parquet` | ตารางหลัก {fmt(meta['records'])} รายงาน{cols} (1 แถว/1 `eid`) พร้อมคอลัมน์คำนวณ (`province_th`, `region_th`, `month`, `hour`, `hotspot`, `hotspot_kind`, `hotspot_key`, `road`, `event_cluster_id`, `is_cluster_first`, `cluster_report_count`, `is_repeat_start`, `duration_min`, `passability`, ...) |
| `incidents_clean.csv.gz` | สำเนา CSV แบบ gzip (UTF-8) ของตารางเดียวกัน |
| `stats.json` | ค่าสรุปทั้งหมด: `meta`, `quality`, `by_type`, `by_province`, `by_region`, `by_month`, `by_hour`, `by_weekday`, `top_hotspots` (ชื่อ+จังหวัด), `roads`, `risk_points`, `floods`, `top_days`, `by_contributor` (เต็ม — ห้ามเผยแพร่), `by_contributor_masked` |
| `analysis_context.json` | token/ขอบเขต eid ของบทวิเคราะห์ใน `wiki/notes/analyses/` สำหรับ lint (local) |

ต้นทาง: `{meta['input_path']}` (sha256 `{meta['source_sha256']}`)

**ไฟล์ใน `derived/` มีข้อมูลผู้รายงาน (PII) และไม่ถูก commit ขึ้น repo สาธารณะ** — ดูตัวอย่างที่ลบ PII แล้วที่ `samples/incidents_sample.csv`

นิยามคอลัมน์: ดู `wiki/schema.md` — ตัวอย่างการ query: `wiki/queries.md`
"""
    write_text(DERIVED / "README.md", text)
