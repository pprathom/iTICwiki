"""Entity pages: roads, risk points (grid clusters), major events, data terms, and analysis tokens."""
from __future__ import annotations

from collections import defaultdict

import pandas as pd

from .analysis import cite, render_analysis
from .config import PROVINCE_META, TYPE_META, UNKNOWN_EN, WIKI, TODAY
from .text import (
    esc, fmt, frontmatter, hour_label, md_table, month_short, pct, snippet,
    type_link, write_text,
)


def _prov_th(en: str) -> str:
    if en == UNKNOWN_EN or not en:
        return "ไม่ทราบพื้นที่"
    return PROVINCE_META.get(en, (en, ""))[0]


def _prov_link(en: str, prefix: str = "../") -> str:
    if not en or en == UNKNOWN_EN:
        return "ไม่ทราบพื้นที่"
    slug = "bangkok" if en == "Bangkok Metropolis" else en.lower().replace(" ", "-")
    return f"[{_prov_th(en)}]({prefix}provinces/{slug}.md)"


def _road_link(road: str, prefix: str = "../") -> str:
    from .clean import road_slug
    return f"[{esc(road)}]({prefix}roads/{road_slug(road)}.md)"


def _fmt_share(n: int, total: int) -> str:
    return pct(n, total)


def _top_hotspot(sub: pd.DataFrame) -> tuple[str, int]:
    h = sub.loc[sub["hotspot"] != "", ["hotspot", "province_en"]].value_counts()
    if not len(h):
        return "", 0
    return f"{h.index[0][0]} · {_prov_th(h.index[0][1])}", int(h.iloc[0])


def _context_base(sub: pd.DataFrame, total: int) -> dict:
    n = int(len(sub))
    clusters = int(sub["event_cluster_id"].nunique()) if n else 0
    top_t = sub["type"].value_counts()
    top_p = sub.loc[sub["province_en"] != UNKNOWN_EN, "province_en"].value_counts()
    hot, hot_n = _top_hotspot(sub)
    top_road = sub.loc[sub["road"].fillna("") != "", "road"].value_counts()
    prov_n = int(top_p.size)
    return {
        "records": f"{n:,}",
        "records_raw": str(n),
        "records_nounit": str(n),
        "share_pct": _fmt_share(n, total),
        "event_clusters": f"{clusters:,}",
        "reports_per_cluster": f"{(n / clusters if clusters else 0):.1f}",
        "repeat_start_records": f"{int(sub['is_repeat_start'].sum()):,}",
        "repeat_start_share_pct": pct(int(sub["is_repeat_start"].sum()), n),
        "repeat_start_share_value": pct(int(sub["is_repeat_start"].sum()), n),
        "update_records": f"{int(sub['is_update'].sum()):,}",
        "default_stop_records": f"{int(sub['stop_is_default'].sum()):,}",
        "default_stop_share_pct": pct(int(sub["stop_is_default"].sum()), n),
        "province_count": str(prov_n),
        "top_province": _prov_th(top_p.index[0]) if len(top_p) else "—",
        "top_province_records": f"{int(top_p.iloc[0]):,}" if len(top_p) else "0",
        "top_province_share_pct": pct(int(top_p.iloc[0]), n) if len(top_p) else "0.0%",
        "top_type": TYPE_META[int(top_t.index[0])]["th"] if len(top_t) else "—",
        "top_type_records": f"{int(top_t.iloc[0]):,}" if len(top_t) else "0",
        "top_hotspot": hot or "—",
        "top_hotspot_records": f"{hot_n:,}",
        "top_road": str(top_road.index[0]) if len(top_road) else "—",
        "top_road_records": f"{int(top_road.iloc[0]):,}" if len(top_road) else "0",
        "first_start": sub["start"].min().strftime("%Y-%m-%d") if n else "—",
        "last_start": sub["start"].max().strftime("%Y-%m-%d") if n else "—",
        "first_datetime": sub["start"].min().strftime("%Y-%m-%d %H:%M") if n else "—",
        "last_datetime": sub["start"].max().strftime("%Y-%m-%d %H:%M") if n else "—",
        "hours": f"{n - int(sub['stop_is_default'].sum()):,}",
    }


def _auto_bullets(ctx: dict, sample_eids: list[int], extra: list[str] | None = None) -> list[str]:
    c = cite(sample_eids, 3)
    bullets = [
        f"**เกิดอะไร:** มีรายงาน {ctx['records']} รายงานในกลุ่มนี้ (สัดส่วน {ctx['share_pct']} ของทั้งหมด) "
        f"โดยมากที่สุดคือ {ctx['top_type']} ({ctx['top_type_records']} รายงาน) และพื้นที่เด่นคือ {ctx['top_province']} "
        f"({ctx['top_province_records']} รายงาน) {c}",
        f"**เปลี่ยนไปอย่างไร:** จัดกลุ่มเป็นเหตุการณ์โดยประมาณได้ {ctx['event_clusters']} กลุ่ม "
        f"(เฉลี่ย {ctx['reports_per_cluster']} รายงาน/กลุ่ม) และมีรายงานที่ `start` ซ้ำ {ctx['repeat_start_records']} รายการ "
        f"({ctx['repeat_start_share_pct']}) — เป็น heuristic ไม่ใช่ความจริงเชิงกายภาพ {c}",
        f"**เกี่ยวกับหน้าไหน:** ดูภาพรวมที่ [overview](../overview.md), นิยามที่ [schema](../schema.md) "
        f"และ hotspot/ถนนที่เกี่ยวข้อง — ตัวเลขทั้งหมดเป็นจำนวนรายงาน (records) {c}",
    ]
    if extra:
        bullets.extend(extra)
    return bullets


def _analysis_block(kind: str, slug: str, ctx: dict, sample_eids: list[int],
                    fallback: list[str], file_label: str) -> tuple[str, str]:
    md, source = render_analysis(kind, slug, ctx, sample_eids, fallback_bullets=fallback)
    header = f"## บทวิเคราะห์ (เกิดอะไร / เปลี่ยนไปอย่างไร / เกี่ยวกับหน้าไหน)\n"
    if source == "notes":
        note = f"\n> บทวิเคราะห์จาก `{file_label}` (มนุษย์/LLM เขียน; ตัวเลขใน `{{{{token}}}}` ถูกแทนจากข้อมูลจริง และอ้าง eid)\n"
    else:
        note = f"\n> ยังไม่มีบทวิเคราะห์ใน `{file_label}` — ข้อความนี้สร้างอัตโนมัติจากข้อมูลและอ้าง eid\n"
    return header + md + "\n" + note, source


# --------------------------------------------------------------------------
# Roads
# --------------------------------------------------------------------------
def write_road_pages(df: pd.DataFrame, stats: dict) -> list[dict]:
    total = stats["meta"]["records"]
    contexts: list[dict] = []
    roads = stats.get("roads", [])
    for idx, r in enumerate(roads):
        road = r["road"]
        slug = r["slug"]
        g = df[df["road"] == road]
        if not len(g):
            continue
        ctx = _context_base(g, total)
        ctx.update({
            "road": road,
            "province_count": f"{r.get('province_count', g['province_en'].nunique()):,}",
            "months_count": f"{r.get('months_count', g['month'].nunique()):,}",
            "median_duration_min": f"{r.get('median_duration_min') or 0:.0f}",
        })
        rank = idx + 1
        geo = g[g["geo_valid"]]
        lat = float(geo["latitude"].median()) if len(geo) else None
        lon = float(geo["longitude"].median()) if len(geo) else None
        sample_eids = [int(x) for x in g.sort_values(["start", "eid"], ascending=[False, False])["eid"].head(12)]
        top_prov = r.get("provinces", [])
        types = r.get("types", [])
        variants = r.get("hotspot_variants", [])
        months = r.get("monthly", [])
        monthly_map = {m["month"]: m["records"] for m in months}
        all_months = sorted(df["month"].unique())
        fallback = _auto_bullets(ctx, sample_eids[:3])
        analysis_md, _src = _analysis_block("roads", slug, ctx, sample_eids[:5], fallback,
                                           f"wiki/notes/analyses/roads/{slug}.md")
        contexts.append({"kind": "roads", "slug": slug, "tokens": ctx,
                         "scope_eids": [int(x) for x in g["eid"]], "page": f"roads/{slug}.md"})
        parts = [
            frontmatter(page_type="road", generated=True, road=road, slug=slug,
                        records=int(len(g)), updated=TODAY, source=stats["meta"]["input_path"]),
            f"# {road} — ถนน/ทางหลวง\n",
            f"> **สรุปสั้น:** พบ **{fmt(len(g))}** รายงานบน{esc(road)} ({pct(len(g), total)} ของทั้งหมด, อันดับ {rank} "
            f"ของถนน/ทางหลวง) ครอบคลุม {ctx['province_count']} จังหวัด, {ctx['months_count']} เดือน, "
            f"ประเภทเด่นคือ {ctx['top_type']} ({ctx['top_type_records']} รายงาน) และจังหวัดเด่นคือ {ctx['top_province']} "
            f"({ctx['top_province_records']} รายงาน)\n",
            "## ตัวเลขสำคัญ\n",
            md_table(["ตัวชี้วัด", "ค่า"], [
                ["ชื่อถนน/ทางหลวง (`road`)", esc(road)],
                ["จำนวนรายงาน (records)", fmt(len(g))],
                ["สัดส่วนของทั้งหมด", pct(len(g), total)],
                ["จำนวนจังหวัดที่พบ", ctx["province_count"]],
                ["จำนวนเดือนที่พบ", ctx["months_count"]],
                ["กลุ่มเหตุการณ์โดยประมาณ (`event_cluster_id`)", fmt(int(g["event_cluster_id"].nunique()))],
                ["รายงานที่ `start` ซ้ำ (ชื่อ/พิกัดเดียวกัน)", f"{fmt(int(g['is_repeat_start'].sum()))} ({pct(int(g['is_repeat_start'].sum()), len(g))})"],
                ["รายการที่ `stop` เป็นค่าเริ่มต้น 60 นาที", f"{fmt(int(g['stop_is_default'].sum()))} ({pct(int(g['stop_is_default'].sum()), len(g))})"],
                ["รายการที่เป็นการอัปเดต ('คืบหน้า')", fmt(int(g["is_update"].sum()))],
                ["จังหวัดที่พบบ่อยสุด", f"{_prov_link(r['top_province'])} ({fmt(int(top_prov[0]['records']) if top_prov else 0)})" if top_prov else "—"],
                ["ช่วงเวลา (start)", f"{ctx['first_datetime']} ถึง {ctx['last_datetime']}"],
                ["ค่ามัธยฐานพิกัด (centroid)", f"{lat:.5f}, {lon:.5f} (ไม่ใช่ตำแหน่งทางการ)" if lat is not None and lon is not None else "—"],
            ]),
            "\n## จังหวัดที่พบ\n",
            md_table(["จังหวัด", "จำนวนรายงาน", "สัดส่วนบนถนนนี้"],
                     [[_prov_link(p["en"]), fmt(p["records"]), pct(p["records"], len(g))] for p in top_prov])
            if top_prov else "_ไม่มีข้อมูลจังหวัด_",
            "\n## ประเภทเหตุการณ์บนถนนนี้\n",
            md_table(["รหัส", "ประเภท", "จำนวนรายงาน", "สัดส่วนบนถนนนี้"],
                     [[c["code"], type_link(c["code"], prefix="../"), fmt(c["records"]), pct(c["records"], len(g))] for c in types])
            if types else "_ไม่มีข้อมูลประเภท_",
            "\n## รูปแบบชื่อ hotspot ที่รวมอยู่ในถนนนี้\n",
            "ชื่อ hotspot มาจากหัวเรื่อง (normalize แล้ว) และอาจมีหลายรูปแบบสำหรับถนนเส้นเดียวกัน — รวมด้วยกฎ `road` ในสคริปต์\n",
            md_table(["hotspot (variant)", "จำนวนรายงาน"],
                     [[esc(v["hotspot"]), fmt(v["records"])] for v in variants]) if variants else "_ไม่มีข้อมูล_",
            "\n## แนวโน้มรายเดือน\n",
            md_table(["เดือน", "จำนวนรายงาน", "สัดส่วนบนถนนนี้"],
                     [[f"[{month_short(ym)}](../months/{ym}.md)", fmt(monthly_map.get(ym, 0)), pct(monthly_map.get(ym, 0), len(g))]
                      for ym in all_months]),
            "\n" + analysis_md,
            "\n## ตัวอย่างรายงานล่าสุด (8 รายการ)\n",
            md_table(["eid", "เริ่ม (start)", "จังหวัด", "ประเภท", "hotspot", "หัวเรื่อง"],
                     [[rr.eid, rr.start.strftime("%Y-%m-%d %H:%M:%S"), rr.province_th,
                       type_link(int(rr.type), prefix="../"), esc(rr.hotspot), esc(rr.title)]
                      for rr in g.sort_values(["start", "eid"], ascending=[False, False]).head(8).itertuples()]),
            "\n## ข้อควรระวัง\n",
            "- ตัวเลขคือ **จำนวนรายงาน (records)** ไม่ใช่จำนวนเหตุการณ์จริง; รายงานน้ำท่วม/อัปเดตอาจซ้ำกันหลายแถว\n",
            "- `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที; ใช้ `start` ในการวิเคราะห์เวลา\n",
            "- การรวมชื่อถนนอาศัยกฎข้อความ (regex) จาก hotspot; ถนนบางเส้นอาจมีชื่อเล่นหรือเลขทางหลวงปนกัน\n",
            "\n## วิธีดึงข้อมูล\n",
            "```sql\nSELECT eid, start, province_th, type_th, title, hotspot\n"
            "FROM read_parquet('derived/incidents_clean.parquet')\n"
            f"WHERE road = '{road.replace(chr(39), chr(39)*2)}'\nORDER BY start DESC\nLIMIT 50;\n```\n",
            "\n## หน้าอื่นที่เกี่ยวข้อง\n",
            "- [ถนน/ทางหลวงทั้งหมด](index.md)\n- [hotspots (ชื่อ + จังหวัด)](../hotspots.md)\n"
            "- [จุดเสี่ยงเชิงพื้นที่](../risk-points/index.md)\n- [ภาพรวมข้อมูล](../overview.md)\n"
            "- [นิยามข้อมูล](../schema.md)\n",
        ]
        if top_prov:
            for p in top_prov[:3]:
                slugp = "bangkok" if p["en"] == "Bangkok Metropolis" else p["en"].lower().replace(" ", "-")
                parts.append(f"- [{_prov_th(p['en'])} ({fmt(p['records'])} รายงาน)](../provinces/{slugp}.md)\n")
        write_text(WIKI / "roads" / f"{slug}.md", "\n".join(parts))

    rows = []
    for i, r in enumerate(roads):
        rows.append([i + 1, f"[{esc(r['road'])}]({r['slug']}.md)", fmt(r["records"]), pct(r["records"], total),
                     fmt(r.get("province_count", 0)), fmt(r.get("months_count", 0)),
                     type_link(r["top_type_code"], prefix="../"),
                     _prov_link(r["top_province"], prefix="../") if r.get("top_province") else "—",
                     ", ".join(str(e) for e in r.get("sample_eids", [])[:2])])
    text = [
        frontmatter(page_type="index", generated=True, section="roads", updated=TODAY),
        "# ถนน/ทางหลวงทั้งหมด (Roads & highways)\n",
        f"หน้านี้รวมถนน/ทางหลวงที่มีรายงานอย่างน้อย 2 รายการ เรียงตามจำนวนรายงาน — ทั้งหมด {len(roads)} เส้น "
        f"จาก {fmt(stats['quality'].get('road_records', 0))} รายงานที่มีชื่อถนน/ทางหลวงใน hotspot\n",
        "> **วิธีจัดกลุ่ม:** สกัดชื่อถนนจาก `hotspot` ด้วยกฎ regex (`ทางหลวง N` หรือชื่อขึ้นต้นด้วย ถนน/สะพาน/ทางด่วน/...) "
        "แล้ว normalize ช่วง/ทิศทางออก; เป็น heuristic และไม่ใช่ข้อมูลเส้นทางทางการ\n",
        md_table(["อันดับ", "ถนน/ทางหลวง", "จำนวนรายงาน", "สัดส่วน", "จังหวัด", "เดือน",
                  "ประเภทเด่น", "จังหวัดเด่น", "eid ตัวอย่าง"], rows) if rows else "_ไม่มีข้อมูล_",
        "\n- [กลับไปหน้า index รวม](../index.md)\n- [hotspots](../hotspots.md)\n"
        "- [จุดเสี่ยงเชิงพื้นที่](../risk-points/index.md)\n- [เหตุการณ์ใหญ่](../events/index.md)\n",
    ]
    write_text(WIKI / "roads" / "index.md", "\n".join(text))
    return contexts


# --------------------------------------------------------------------------
# Risk points (grid clusters ~1.1 km)
# --------------------------------------------------------------------------
def write_risk_point_pages(df: pd.DataFrame, stats: dict) -> list[dict]:
    total = stats["meta"]["records"]
    contexts: list[dict] = []
    points = stats.get("risk_points", [])
    for idx, r in enumerate(points):
        lat, lon, pid = r["lat"], r["lon"], r["id"]
        g = df[df["geo_valid"]
               & (df["latitude"].round(2) == lat)
               & (df["longitude"].round(2) == lon)
               & (df["province_en"] != UNKNOWN_EN)]
        if not len(g):
            continue
        ctx = _context_base(g, total)
        ctx.update({
            "lat": f"{lat:.2f}",
            "lon": f"{lon:.2f}",
            "province": _prov_th(r["province_en"]),
            "months_count": f"{r.get('months', g['month'].nunique()):,}",
            "top_hotspot": r.get("top_hotspot") or ctx["top_hotspot"],
            "top_hotspot_records": f"{r.get('top_hotspot_records', 0):,}",
        })
        sample_eids = [int(x) for x in g.sort_values(["start", "eid"], ascending=[False, False])["eid"].head(12)]
        types = r.get("types", [])
        top_hot = g.loc[g["hotspot"] != "", ["hotspot", "province_en"]].value_counts()
        monthly = g["month"].value_counts()
        fallback = _auto_bullets(ctx, sample_eids[:3])
        analysis_md, _src = _analysis_block("risk-points", pid, ctx, sample_eids[:5], fallback,
                                           f"wiki/notes/analyses/risk-points/{pid}.md")
        contexts.append({"kind": "risk-points", "slug": pid, "tokens": ctx,
                         "scope_eids": [int(x) for x in g["eid"]], "page": f"risk-points/{pid}.md"})
        parts = [
            frontmatter(page_type="risk_point", generated=True, id=pid, lat=lat, lon=lon,
                        province_th=_prov_th(r["province_en"]), province_en=r["province_en"],
                        slug=pid, records=int(len(g)), updated=TODAY, source=stats["meta"]["input_path"]),
            f"# จุดเสี่ยง {lat:.2f}, {lon:.2f} — {_prov_th(r['province_en'])}\n",
            f"> **สรุปสั้น:** กริดพิกัดประมาณ {lat:.2f}, {lon:.2f} (ขนาด ~1.1 กม.) ใน{_prov_th(r['province_en'])} "
            f"มี **{fmt(len(g))}** รายงาน ({pct(len(g), total)} ของทั้งหมด, อันดับ {idx + 1}) "
            f"ส่วนใหญ่เป็น {ctx['top_type']} ({ctx['top_type_records']} รายงาน)\n",
            "## ตัวเลขสำคัญ\n",
            md_table(["ตัวชี้วัด", "ค่า"], [
                ["พิกัดกริด (lat, lon)", f"{lat:.2f}, {lon:.2f}"],
                ["จังหวัด (เสียงส่วนใหญ่ในกริด)", _prov_link(r["province_en"])],
                ["จำนวนรายงาน (records)", fmt(len(g))],
                ["สัดส่วนของทั้งหมด", pct(len(g), total)],
                ["จำนวนเดือนที่พบ", ctx["months_count"]],
                ["กลุ่มเหตุการณ์โดยประมาณ", fmt(int(g["event_cluster_id"].nunique()))],
                ["รายงานที่ `start` ซ้ำ", f"{fmt(int(g['is_repeat_start'].sum()))} ({pct(int(g['is_repeat_start'].sum()), len(g))})"],
                ["รายการที่ `stop` เป็นค่าเริ่มต้น 60 นาที", f"{fmt(int(g['stop_is_default'].sum()))} ({pct(int(g['stop_is_default'].sum()), len(g))})"],
                ["ประเภทเด่น", f"{type_link(int(r['top_type_code']), prefix='../')} ({fmt(int(r['top_type_code'] and next((x['records'] for x in types if x['code'] == r['top_type_code']), 0)))})"],
                ["hotspot เด่นในกริด", f"{esc(r.get('top_hotspot') or '—')} ({fmt(r.get('top_hotspot_records', 0))})"],
                ["ช่วงเวลา (start)", f"{ctx['first_datetime']} ถึง {ctx['last_datetime']}"],
            ]),
            "\n## ประเภทเหตุการณ์ในกริดนี้\n",
            md_table(["รหัส", "ประเภท", "จำนวนรายงาน", "สัดส่วนในกริดนี้"],
                     [[t["code"], type_link(t["code"], prefix="../"), fmt(t["records"]), pct(t["records"], len(g))] for t in types])
            if types else "_ไม่มีข้อมูล_",
            "\n## hotspot ในกริดนี้ (ชื่อ + จังหวัด)\n",
            md_table(["อันดับ", "สถานที่/เส้นทาง", "จังหวัด", "จำนวนรายงาน"],
                     [[i + 1, esc(name), esc(_prov_th(prov)), fmt(int(cnt))]
                      for i, ((name, prov), cnt) in enumerate(top_hot.head(10).items())])
            if len(top_hot) else "_ไม่มีข้อมูล hotspot_",
            "\n## แนวโน้มรายเดือน\n",
            md_table(["เดือน", "จำนวนรายงาน", "สัดส่วนในกริดนี้"],
                     [[f"[{month_short(ym)}](../months/{ym}.md)", fmt(int(monthly.get(ym, 0))), pct(int(monthly.get(ym, 0)), len(g))]
                      for ym in sorted(df["month"].unique())]),
            "\n" + analysis_md,
            "\n## ตัวอย่างรายงานล่าสุด (8 รายการ)\n",
            md_table(["eid", "เริ่ม (start)", "ประเภท", "hotspot", "หัวเรื่อง", "รายละเอียด (ตัดทอน)"],
                     [[rr.eid, rr.start.strftime("%Y-%m-%d %H:%M:%S"), type_link(int(rr.type), prefix="../"),
                       esc(rr.hotspot), esc(rr.title),
                       snippet(rr.description if isinstance(rr.description, str) else rr.description_en, 120)]
                      for rr in g.sort_values(["start", "eid"], ascending=[False, False]).head(8).itertuples()]),
            "\n## ข้อควรระวัง\n",
            "- **จุดเสี่ยงเชิงพื้นที่นี้เป็นกริดประมาณ ~1.1 กม.** (ปัดละติจูด/ลองจิจูด 2 ตำแหน่ง) ไม่ใช่จุดเกิดเหตุจริงหรือขอบเขตทางการ\n",
            "- รายงานในกริดเดียวกันอาจเป็นเหตุการณ์เดียวกันหรือต่างเหตุการณ์ก็ได้; ตัวเลขคือ **จำนวนรายงาน (records)**\n",
            "- `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที; ใช้ `start` ในการวิเคราะห์เวลา\n",
            "\n## วิธีดึงข้อมูล\n",
            "```sql\nSELECT eid, start, type_th, hotspot, title, latitude, longitude\n"
            "FROM read_parquet('derived/incidents_clean.parquet')\n"
            f"WHERE round(latitude, 2) = {lat:.2f} AND round(longitude, 2) = {lon:.2f}\n"
            "  AND geo_valid AND province_en <> 'Unknown'\nORDER BY start DESC\nLIMIT 50;\n```\n",
            "\n## หน้าอื่นที่เกี่ยวข้อง\n",
            f"- [จุดเสี่ยงทั้งหมด](index.md)\n- [hotspots](../hotspots.md)\n- [ถนน/ทางหลวง](../roads/index.md)\n"
            f"- [จังหวัด {_prov_th(r['province_en'])}](../provinces/{'bangkok' if r['province_en'] == 'Bangkok Metropolis' else r['province_en'].lower().replace(' ', '-')}.md)\n"
            "- [ภาพรวมข้อมูล](../overview.md)\n",
        ]
        write_text(WIKI / "risk-points" / f"{pid}.md", "\n".join(parts))

    rows = []
    for i, r in enumerate(points):
        rows.append([i + 1, f"[{r['lat']:.2f}, {r['lon']:.2f}]({r['id']}.md)", _prov_link(r["province_en"], prefix="../"),
                     fmt(r["records"]), pct(r["records"], total),
                     type_link(r["top_type_code"], prefix="../"),
                     esc(r.get("top_hotspot") or "—"), fmt(r.get("top_hotspot_records", 0)),
                     ", ".join(str(e) for e in r.get("sample_eids", [])[:2])])
    text = [
        frontmatter(page_type="index", generated=True, section="risk-points", updated=TODAY),
        "# จุดเสี่ยงเชิงพื้นที่ (Risk points / dense grid cells)\n",
        f"หน้านี้จัดอันดับกริดพิกัดขนาด ~1.1 กม. (`round(lat, 2)`, `round(lon, 2)`) ที่มีรายงานอย่างน้อย 5 รายการ "
        f"เรียงตามจำนวนรายงาน — ทั้งหมด {len(points)} จุด จาก {fmt(total)} รายงานหลัง dedupe "
        f"(เฉพาะพิกัดที่ถูกต้องและระบุจังหวัดได้)\n",
        "> **ข้อจำกัด:** เป็นการรวมเชิงพื้นที่แบบ heuristic เพื่อชี้จุดที่ถูกรายงานหนาแน่น ไม่ใช่การวิเคราะห์ความเสี่ยงทางสถิติ "
        "และตัวเลขคือจำนวนรายงาน (records) ที่อาจมีรายงานซ้ำ/อัปเดตปนอยู่\n",
        md_table(["อันดับ", "พิกัด (lat, lon)", "จังหวัด", "จำนวนรายงาน", "สัดส่วน", "ประเภทเด่น",
                  "hotspot เด่น", "รายงาน hotspot", "eid ตัวอย่าง"], rows) if rows else "_ไม่มีข้อมูล_",
        "\n- [กลับไปหน้า index รวม](../index.md)\n- [hotspots](../hotspots.md)\n- [ถนน/ทางหลวง](../roads/index.md)\n"
        "- [เหตุการณ์ใหญ่](../events/index.md)\n",
    ]
    write_text(WIKI / "risk-points" / "index.md", "\n".join(text))
    return contexts


# --------------------------------------------------------------------------
# Major events
# --------------------------------------------------------------------------
def event_definitions(df: pd.DataFrame, stats: dict) -> list[dict]:
    peak_date = stats["top_days"][0]["date"] if stats.get("top_days") else df["start_date"].max()
    defs = [
        {
            "slug": "flood-sep-oct-2026", "kind": "flood_period", "is_flood": True,
            "title_th": "น้ำท่วม ก.ย.–ต.ค. 2026", "title_en": "Flooding Sep–Oct 2026",
            "entity_key": "type=6;month=2026-09..2026-10",
            "desc": "รายงานน้ำท่วม (type = 6) ในเดือนกันยายนและตุลาคม 2026 ครอบคลุมเหตุการณ์น้ำท่วมใหญ่และรายงานซ้ำจำนวนมากจาก DOH Admin",
            "mask": lambda d: (d["type"] == 6) & d["month"].isin(["2026-09", "2026-10"]),
        },
        {
            "slug": "flood-sep-2026", "kind": "flood_month", "is_flood": True,
            "title_th": "น้ำท่วม กันยายน 2026", "title_en": "Flooding September 2026",
            "entity_key": "type=6;month=2026-09",
            "desc": "รายงานน้ำท่วม (type = 6) ในเดือนกันยายน 2026 ซึ่งเป็นเดือนที่มียอดรายงานสูงสุดของชุดข้อมูล",
            "mask": lambda d: (d["type"] == 6) & (d["month"] == "2026-09"),
        },
        {
            "slug": "flood-oct-2026", "kind": "flood_month", "is_flood": True,
            "title_th": "น้ำท่วม ตุลาคม 2026", "title_en": "Flooding October 2026",
            "entity_key": "type=6;month=2026-10",
            "desc": "รายงานน้ำท่วม (type = 6) ในเดือนตุลาคม 2026 ต่อเนื่องจากเหตุการณ์กันยายน",
            "mask": lambda d: (d["type"] == 6) & (d["month"] == "2026-10"),
        },
        {
            "slug": f"peak-day-{peak_date}", "kind": "peak_day", "is_flood": False,
            "title_th": f"วันที่รายงานสูงสุด {peak_date}", "title_en": f"Peak report day {peak_date}",
            "entity_key": f"start_date={peak_date}",
            "desc": f"วันที่มียอดรายงานสูงสุดในชุดข้อมูล ({peak_date}) รวมทุกประเภทเหตุการณ์",
            "mask": lambda d, _d=peak_date: d["start_date"] == _d,
        },
    ]
    return defs


def _event_stats(sub: pd.DataFrame, is_flood: bool) -> dict:
    n = len(sub)
    clusters = int(sub["event_cluster_id"].nunique()) if n else 0
    firsts = sub.sort_values(["start", "eid"]).drop_duplicates("event_cluster_id") if n else sub
    hb = sub["hour"].value_counts().reindex(range(24), fill_value=0) if n else pd.Series(0, index=range(24))
    ha = firsts["hour"].value_counts().reindex(range(24), fill_value=0) if n else pd.Series(0, index=range(24))
    out = {
        "records": n, "event_clusters": clusters,
        "reports_per_cluster": round(n / clusters, 1) if clusters else 0,
        "repeat_start_records": int(sub["is_repeat_start"].sum()) if n else 0,
        "repeat_start_share": float(sub["is_repeat_start"].mean()) if n else 0.0,
        "repeat_groups": int((sub["repeat_start_group_size"] > 1).sum()) if n else 0,
        "default_stop_records": int(sub["stop_is_default"].sum()) if n else 0,
        "update_records": int(sub["is_update"].sum()) if n else 0,
        "hours_before": [{"hour": int(h), "records": int(c)} for h, c in hb.items()],
        "hours_after": [{"hour": int(h), "records": int(c)} for h, c in ha.items()],
        "first_start": sub["start"].min().isoformat() if n else None,
        "last_start": sub["start"].max().isoformat() if n else None,
        "province_count": int(sub.loc[sub["province_en"] != UNKNOWN_EN, "province_en"].nunique()) if n else 0,
    }
    if is_flood and n:
        pc = sub["passability"].value_counts()
        out["passability"] = {k: int(v) for k, v in pc.items()}
    return out


def write_event_pages(df: pd.DataFrame, stats: dict) -> list[dict]:
    total = stats["meta"]["records"]
    contexts: list[dict] = []
    events = []
    for ed in event_definitions(df, stats):
        sub = df[ed["mask"](df)].copy()
        ev = _event_stats(sub, ed["is_flood"])
        ev["sub"] = sub
        events.append({**ed, **ev})

    for idx, ev in enumerate(events):
        sub = ev["sub"]
        slug = ev["slug"]
        ctx = _context_base(sub, total)
        ctx.update({
            "title": ev["title_th"],
            "reports_per_cluster": f"{ev['reports_per_cluster']:.1f}",
            "repeat_groups": f"{ev['repeat_groups']:,}",
            "event_clusters": f"{ev['event_clusters']:,}",
            "hours_before_peak": hour_label(max(ev["hours_before"], key=lambda x: x["records"])["hour"]) if ev["records"] else "—",
            "hours_after_peak": hour_label(max(ev["hours_after"], key=lambda x: x["records"])["hour"]) if ev["records"] else "—",
        })
        if ev["is_flood"]:
            p = ev.get("passability", {})
            ctx["passability_pass"] = f"{p.get('ผ่านได้', 0):,}"
            ctx["passability_blocked"] = f"{p.get('ผ่านไม่ได้', 0):,}"
            ctx["passability_unknown"] = f"{p.get('ไม่ระบุ', 0):,}"
        sample_eids = [int(x) for x in sub.sort_values(["start", "eid"], ascending=[False, False])["eid"].head(12)]
        if not sample_eids:
            sample_eids = [int(x) for x in df["eid"].head(3)]
        extra = []
        if ev["is_flood"]:
            extra.append(f"**สถานะผ่านได้:** ผ่านได้ {ctx.get('passability_pass', '0')} รายงาน, ผ่านไม่ได้ {ctx.get('passability_blocked', '0')} รายงาน, "
                         f"ไม่ระบุ {ctx.get('passability_unknown', '0')} รายงาน — ควรอ่านคู่กับวันเวลาที่รายงาน {cite(sample_eids, 2)}")
        fallback = _auto_bullets(ctx, sample_eids[:3], extra)
        analysis_md, _src = _analysis_block("events", slug, ctx, sample_eids[:5], fallback,
                                           f"wiki/notes/analyses/events/{slug}.md")
        contexts.append({"kind": "events", "slug": slug, "tokens": ctx,
                         "scope_eids": [int(x) for x in sub["eid"]], "page": f"events/{slug}.md"})

        top_prov = sub.loc[sub["province_en"] != UNKNOWN_EN, "province_en"].value_counts()
        top_hot = sub.loc[sub["hotspot"] != "", ["hotspot", "province_en"]].value_counts()
        top_roads = sub.loc[sub["road"].fillna("") != "", "road"].value_counts()
        top_types = sub["type"].value_counts()
        top_before = sorted(ev["hours_before"], key=lambda x: -x["records"])[:6]
        after_map = {x["hour"]: x["records"] for x in ev["hours_after"]}
        hour_rows = [[hour_label(x["hour"]), fmt(x["records"]), fmt(after_map.get(x["hour"], 0)),
                      pct(x["records"], ev["records"]) if ev["records"] else "0.0%"] for x in top_before]

        if ev["slug"] == "flood-sep-oct-2026":
            where_sql = "type = 6 AND month IN ('2026-09', '2026-10')"
        elif ev["slug"] == "flood-sep-2026":
            where_sql = "type = 6 AND month = '2026-09'"
        elif ev["slug"] == "flood-oct-2026":
            where_sql = "type = 6 AND month = '2026-10'"
        else:
            where_sql = "start_date = '" + ev["slug"].replace("peak-day-", "") + "'"
        parts = [
            frontmatter(page_type="event", generated=True, entity_kind=ev["kind"], entity_key=ev["entity_key"],
                        slug=slug, title_th=ev["title_th"], title_en=ev["title_en"], records=int(ev["records"]),
                        updated=TODAY, source=stats["meta"]["input_path"]),
            f"# {ev['title_th']}\n",
            f"> **สรุปสั้น:** {ev['desc']} พบ **{fmt(ev['records'])}** รายงาน ({pct(ev['records'], total)} ของทั้งหมด) "
            f"จัดกลุ่มเหตุการณ์โดยประมาณได้ **{fmt(ev['event_clusters'])}** กลุ่ม (เฉลี่ย {ev['reports_per_cluster']} รายงาน/กลุ่ม) "
            f"โดยมีรายงานที่ `start` ซ้ำกัน {fmt(ev['repeat_start_records'])} รายการ ({pct(ev['repeat_start_records'], ev['records']) if ev['records'] else '0.0%'})\n",
            "## เกิดอะไรขึ้น (ตัวเลขสำคัญ)\n",
            md_table(["ตัวชี้วัด", "ค่า"], [
                ["ช่วงเวลา (start)", f"{ev['first_start']} ถึง {ev['last_start']}" if ev["first_start"] else "—"],
                ["จำนวนรายงาน (records)", fmt(ev["records"])],
                ["สัดส่วนของทั้งหมด", pct(ev["records"], total)],
                ["กลุ่มเหตุการณ์โดยประมาณ (`event_cluster_id`)", fmt(ev["event_clusters"])],
                ["รายงานเฉลี่ยต่อกลุ่ม", f"{ev['reports_per_cluster']}"],
                ["รายงานที่ `start` ซ้ำ (ชื่อ/พิกัดเดียวกัน)", f"{fmt(ev['repeat_start_records'])} ({pct(ev['repeat_start_records'], ev['records']) if ev['records'] else '0.0%'})"],
                ["แถวที่อยู่ในกลุ่ม start ซ้ำ (`repeat_start_group_size` > 1)", fmt(ev["repeat_groups"])],
                ["รายการที่เป็นการอัปเดต ('คืบหน้า')", fmt(ev["update_records"])],
                ["รายการที่ `stop` เป็นค่าเริ่มต้น 60 นาที", f"{fmt(ev['default_stop_records'])} ({pct(ev['default_stop_records'], ev['records']) if ev['records'] else '0.0%'})"],
                ["จำนวนจังหวัด", fmt(ev["province_count"])],
            ] + ([
                ["น้ำท่วม: ผ่านได้ / ผ่านไม่ได้ / ไม่ระบุ",
                 f"{fmt(ev.get('passability', {}).get('ผ่านได้', 0))} / {fmt(ev.get('passability', {}).get('ผ่านไม่ได้', 0))} / {fmt(ev.get('passability', {}).get('ไม่ระบุ', 0))}"],
            ] if ev["is_flood"] else [])),
            "\n## เปลี่ยนไปอย่างไร (รายงานซ้ำและการรวมกลุ่ม)\n",
            "**การกระจายตามชั่วโมง (ก่อนและหลังยุบเป็นกลุ่มเหตุการณ์โดยประมาณ)**\n",
            "ก่อนยุบ = นับทุกแถว; หลังยุบ = ใช้รายงานแรกสุดของแต่ละ `event_cluster_id` (hour ไม่ได้แปลว่าเป็นเวลาจริงของเหตุการณ์ในทุกกรณี)\n",
            md_table(["ชั่วโมง", "รายงานก่อนยุบ", "กลุ่มเหตุการณ์ (รายงานแรก)", "สัดส่วนก่อนยุบ"], hour_rows) if hour_rows else "_ไม่มีข้อมูล_",
            "\n**ตัวอย่างกลุ่ม `start` ซ้ำที่ใหญ่ที่สุด (type+title+start+พิกัด เดียวกัน)**\n",
        ]
        if ev["is_flood"] and stats.get("floods", {}).get("repeat_examples"):
            parts.append(md_table(["รายงาน", "eid (ตัวอย่าง)", "เริ่ม (start)", "จังหวัด", "hotspot", "หัวเรื่อง", "stop ต่ำสุด", "stop สูงสุด"],
                                  [[x["records"], ", ".join(str(e) for e in x["eids"]), x["start"], _prov_th(x["province_en"]),
                                    esc(x["hotspot"]), snippet(x["title"], 90), x["stop_min"], x["stop_max"]]
                                   for x in stats["floods"]["repeat_examples"][:6]]))
            parts.append("\n> รายงานเดียวกันอาจถูกส่งซ้ำด้วย `start` เดิมแต่ `stop` ต่างกันและไม่ถูก `is_update` จับ "
                         "— `is_repeat_start` และ `event_cluster_id` ใช้ตรวจ/ประมาณเท่านั้น ไม่ได้ลบแถวออกจากข้อมูล\n")
        else:
            rep = sub[sub["is_repeat_start"]].copy()
            if len(rep):
                g = (rep.assign(_g=rep["type"].astype(str) + "|" + rep["title"].fillna("") + "|" + rep["start"].astype("int64").astype(str))
                     .groupby("_g").agg(records=("eid", "size"), eids=("eid", lambda s: [int(x) for x in s.head(6)]),
                                        start=("start", "first"), title=("title", "first"), province=("province_en", "first"))
                     .sort_values("records", ascending=False).head(5).reset_index())
                parts.append(md_table(["รายงาน", "eid (ตัวอย่าง)", "เริ่ม (start)", "จังหวัด", "หัวเรื่อง"],
                                      [[int(x.records), ", ".join(str(e) for e in x.eids), x.start.isoformat(),
                                        _prov_th(x.province), snippet(x.title, 90)] for x in g.itertuples()]))
            else:
                parts.append("_ไม่มีกลุ่ม start ซ้ำในเหตุการณ์นี้_\n")
        parts += [
            "\n## ประเภทเหตุการณ์ในกลุ่มนี้\n",
            md_table(["รหัส", "ประเภท", "จำนวนรายงาน", "สัดส่วน"],
                     [[int(c), type_link(int(c), prefix="../"), fmt(int(n)), pct(int(n), ev["records"]) if ev["records"] else "0.0%"]
                      for c, n in top_types.items()]) if len(top_types) else "_ไม่มีข้อมูล_",
            "\n## จังหวัดที่พบบ่อย\n",
            md_table(["อันดับ", "จังหวัด", "จำนวนรายงาน", "สัดส่วน"],
                     [[i + 1, _prov_link(en), fmt(int(n)), pct(int(n), ev["records"]) if ev["records"] else "0.0%"]
                      for i, (en, n) in enumerate(top_prov.head(10).items())]) if len(top_prov) else "_ไม่มีข้อมูลจังหวัด_",
            "\n## สถานที่/เส้นทางที่พบบ่อย (ชื่อ + จังหวัด)\n",
            md_table(["อันดับ", "สถานที่/เส้นทาง", "จังหวัด", "จำนวนรายงาน"],
                     [[i + 1, esc(name), esc(_prov_th(prov)), fmt(int(n))]
                      for i, ((name, prov), n) in enumerate(top_hot.head(10).items())]) if len(top_hot) else "_ไม่มีข้อมูล hotspot_",
            "\n## ถนน/ทางหลวงที่พบบ่อยในเหตุการณ์นี้\n",
            md_table(["ถนน/ทางหลวง", "จำนวนรายงาน", "สัดส่วน"],
                     [[_road_link(r, "../"), fmt(int(n)), pct(int(n), ev["records"]) if ev["records"] else "0.0%"]
                      for r, n in top_roads.head(10).items()]) if len(top_roads) else "_ไม่มีข้อมูลถนน_",
            "\n" + analysis_md,
            "\n## ตัวอย่างรายงานล่าสุด (8 รายการ)\n",
            md_table(["eid", "เริ่ม (start)", "จังหวัด", "ประเภท", "hotspot", "หัวเรื่อง"],
                     [[rr.eid, rr.start.strftime("%Y-%m-%d %H:%M:%S"), rr.province_th,
                       type_link(int(rr.type), prefix="../"), esc(rr.hotspot), esc(rr.title)]
                      for rr in sub.sort_values(["start", "eid"], ascending=[False, False]).head(8).itertuples()])
            if len(sub) else "_ไม่มีข้อมูล_",
            "\n## ข้อควรระวัง\n",
            "- **จำนวนรายงาน ≠ จำนวนเหตุการณ์จริง:** รายงานน้ำท่วมจาก DOH Admin มีการส่งซ้ำด้วย `start`/ชื่อเดิมหลายครั้ง; "
            "`event_cluster_id` เป็น heuristic (ประเภท+จังหวัด+hotspot+กริด ~1.1 กม.+ช่วงเวลา) ใช้เพื่อประมาณจำนวนกลุ่มเหตุการณ์เท่านั้น\n",
            "- `stop` ส่วนใหญ่เป็น `start` + 60 นาที (ค่าเริ่มต้นระบบ) ไม่ใช่เวลาสิ้นสุดจริง\n",
            "- ข้อมูลครอบคลุม ม.ค.–พ.ย. 2026; การรายงานขึ้นกับผู้รายงาน (เช่น DOH Admin/RVP) ไม่ใช่การสุ่มทั่วประเทศ\n",
            "\n## วิธีดึงข้อมูล\n",
            "```sql\nSELECT eid, start, stop, province_th, hotspot, passability, event_cluster_id, is_cluster_first, is_repeat_start\n"
            "FROM read_parquet('derived/incidents_clean.parquet')\n"
            f"WHERE {where_sql}\n"
            "ORDER BY start;\n```\n",
            "\n## หน้าอื่นที่เกี่ยวข้อง\n",
            "- [เหตุการณ์ใหญ่ทั้งหมด](index.md)\n- [ภาพรวมข้อมูล](../overview.md)\n- [hotspots](../hotspots.md)\n"
            "- [ถนน/ทางหลวง](../roads/index.md)\n- [จุดเสี่ยงเชิงพื้นที่](../risk-points/index.md)\n"
            "- [นิยามและข้อจำกัดของ event_cluster_id](../schema.md)\n- [ประเภทน้ำท่วม](../types/flooding.md)\n",
        ]
        write_text(WIKI / "events" / f"{slug}.md", "\n".join(parts))

    rows = []
    for i, ev in enumerate(events):
        rows.append([i + 1, f"[{ev['title_th']}]({ev['slug']}.md)", fmt(ev["records"]), pct(ev["records"], total),
                     fmt(ev["event_clusters"]), f"{ev['reports_per_cluster']:.1f}",
                     fmt(ev["repeat_start_records"]),
                     pct(ev["repeat_start_records"], ev["records"]) if ev["records"] else "0.0%",
                     ", ".join(str(e) for e in ([int(x) for x in ev["sub"].sort_values(["start", "eid"])["eid"].head(2)]))])
    text = [
        frontmatter(page_type="index", generated=True, section="events", updated=TODAY),
        "# เหตุการณ์ใหญ่ (Major events)\n",
        f"หน้านี้รวมเหตุการณ์สำคัญที่นิยามจากข้อมูล (เช่น น้ำท่วม ก.ย.–ต.ค. 2026 และวันที่รายงานสูงสุด) "
        f"พร้อมการรวมรายงานซ้ำเป็น **กลุ่มเหตุการณ์โดยประมาณ** (`event_cluster_id`) — ทั้งหมด {len(events)} เหตุการณ์\n",
        "> **ข้อจำกัดสำคัญ:** ตัวเลขทุกตัวคือ **จำนวนรายงาน (records)** หลัง dedupe ด้วย `eid`; "
        "การยุบเป็นกลุ่มเหตุการณ์ (`event_cluster_id`) เป็น heuristic: ประเภทเดียวกัน + จังหวัดเดียวกัน + hotspot เดียวกัน "
        "+ กริดพิกัด ~1.1 กม. + `start` ห่างกันไม่เกิน 24 ชม. (น้ำท่วม) หรือ 6 ชม. (ประเภทอื่น) และใช้ `start` เท่านั้น "
        "(ไม่ใช้ `stop` เพราะส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที) — ไม่ใช่จำนวนเหตุการณ์จริงที่ยืนยันได้\n",
        md_table(["อันดับ", "เหตุการณ์", "รายงาน", "สัดส่วน", "กลุ่มเหตุการณ์โดยประมาณ", "รายงาน/กลุ่ม",
                  "รายงาน start ซ้ำ", "สัดส่วน start ซ้ำ", "eid ตัวอย่าง"], rows),
        "\n## วิธีอ่านหน้ารายเหตุการณ์\n",
        "- **เกิดอะไรขึ้น:** ตัวเลขรายงาน กลุ่มเหตุการณ์ จังหวัด/สถานที่/ถนนที่พบบ่อย และสถานะผ่านได้ (น้ำท่วม)\n"
        "- **เปลี่ยนไปอย่างไร:** การกระจายตามชั่วโมงก่อน/หลังยุบกลุ่ม และตัวอย่างกลุ่ม `start` ซ้ำ\n"
        "- **เกี่ยวกับหน้าไหน:** ลิงก์ไปหน้า overview/schema/hotspots/roads/risk-points/provinces/types และบทวิเคราะห์ใน `wiki/notes/analyses/`\n",
        "\n- [กลับไปหน้า index รวม](../index.md)\n- [ถนน/ทางหลวง](../roads/index.md)\n- [จุดเสี่ยงเชิงพื้นที่](../risk-points/index.md)\n"
        "- [hotspots](../hotspots.md)\n- [บันทึกและบทวิเคราะห์](../notes/README.md)\n",
    ]
    write_text(WIKI / "events" / "index.md", "\n".join(text))
    return contexts


# --------------------------------------------------------------------------
# Terms page
# --------------------------------------------------------------------------
def write_terms_page(stats: dict) -> None:
    meta = stats["meta"]
    text = [
        frontmatter(page_type="terms", generated=True, updated=TODAY),
        "# เงื่อนไขการใช้ข้อมูล (Data Terms)\n",
        "> **สรุปสั้น:** ข้อมูลในวิกินี้เป็นรายงานเหตุการณ์จราจรที่รวบรวมผ่านระบบ iTIC และมีแหล่งที่มาหลายส่วน "
        "รวมถึงข้อมูลจาก **RVP** และ **DOH Admin (กรมทางหลวง)** — ใช้เพื่อการวิจัย/วิเคราะห์/สื่อสารสาธารณะโดยอ้างอิงที่มา "
        "และไม่รับประกันความถูกต้องครบถ้วน; รายละเอียดเต็มอยู่ที่ [`DATA_TERMS.md`](../DATA_TERMS.md)\n",
        "## แหล่งที่มาและสิทธิ\n",
        "- **RVP** — รายงานเหตุการณ์/อุบัติเหตุที่ส่งผ่านช่องทาง RVP; ข้อมูลอาจมีข้อจำกัดการนำไปใช้ตามเงื่อนไขของหน่วยงานต้นทาง\n"
        "- **DOH Admin (กรมทางหลวง)** — รายงานน้ำท่วม/ปิดเบี่ยงจราจรบนทางหลวง; มีรายงานซ้ำ/อัปเดตจำนวนมาก ต้องใช้ `event_cluster_id` และ `is_repeat_start` ช่วยตีความ\n"
        "- **ผู้รายงานรายบุคคล/อาสาสมัคร/หน่วยงานอื่น** — ผ่านระบบ iTIC; ชื่อบัญชี/อีเมลถูก mask ในหน้าเผยแพร่\n"
        "- **iTIC Foundation** — เจ้าของระบบ/แพลตฟอร์ม; ช่องทางข้อมูลเพิ่มเติม: [iticfoundation.org](https://iticfoundation.org), "
        "[Traffic Data Hub](https://iticfoundation.org/open-data-sharing/), [iTIC Accidents API](https://api.iticfoundation.org/#/Accidents) "
        "(API เป็นข้อมูลอุบัติเหตุอีกชุด ต้อง login และไม่ควรนำมารวมกับจำนวนรายงานในวิกินี้โดยตรง)\n",
        "\n## ข้อกำหนดการใช้งานโดยสรุป\n",
        "1. **อ้างอิงที่มา** — ระบุ iTIC Traffic Wiki / iTIC Foundation และแหล่งข้อมูลต้นทาง (RVP, DOH ฯลฯ) เมื่อนำไปใช้\n"
        "2. **ไม่ใช่สถิติทางการ** — ตัวเลขเป็นจำนวนรายงาน (records) หลัง dedupe ด้วย `eid` ไม่ใช่จำนวนเหตุการณ์จริงหรือสถิติอุบัติเหตุทางการ; "
        "`stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที; `event_cluster_id`, hotspot, จังหวัด และรหัสประเภทเป็น heuristic/การอนุมานจากข้อความ\n"
        "3. **ห้ามระบุตัวบุคคล** — ห้ามพยายามระบุตัวผู้รายงานหรือนำข้อมูลส่วนบุคคลไปใช้; หน้าเผยแพร่ปิดบังอีเมลและชื่อบัญชี `itic.*` แล้ว\n"
        "4. **ไม่รับประกันความถูกต้อง** — ข้อมูล \"AS IS\" ไม่รับผิดชอบต่อความเสียหายจากการนำไปใช้; ตรวจสอบกับหน่วยงานต้นทางก่อนใช้ตัดสินใจสำคัญ\n"
        "5. **ไม่นำไปใช้ในทางที่ผิดกฎหมาย** หรือละเมิดสิทธิของบุคคล/หน่วยงานต้นทาง\n",
        "\n## ข้อมูลใน repo สาธารณะ\n",
        "- ข้อมูลดิบ `data/incidents/event2026.csv` และ `derived/` **ไม่ถูก commit** ขึ้น repo สาธารณะ (มี PII/ไฟล์ใหญ่)\n"
        "- ตัวอย่างข้อมูล `samples/incidents_sample.csv` ถูกเลือกแบบ stratified และลบ/ปิดบังอีเมล เบอร์โทร และชื่อบัญชีแล้ว — อยู่ภายใต้เงื่อนไขเดียวกัน\n"
        "- โค้ดใน repo อยู่ภายใต้ [`LICENSE`](../LICENSE) (MIT) ซึ่งแยกจากเงื่อนไขของข้อมูล\n",
        f"\n## สรุปชุดข้อมูลนี้\n",
        md_table(["รายการ", "ค่า"], [
            ["จำนวนรายงานหลัง dedupe", fmt(meta["records"])],
            ["ช่วงข้อมูล", f"{meta['first_start']} ถึง {meta['last_start']}"],
            ["แหล่งข้อมูล", "iTIC (รวม RVP, DOH Admin และผู้รายงานอื่น)"],
            ["ขอบเขตวันที่ build", meta["generated_on"]],
            ["เงื่อนไขเต็ม", "[DATA_TERMS.md](../DATA_TERMS.md)"],
        ]),
        "\n- [กลับไปหน้า index รวม](index.md)\n- [แหล่งข้อมูล](sources.md)\n- [ภาพรวม](overview.md)\n",
    ]
    write_text(WIKI / "terms.md", "\n".join(text))
