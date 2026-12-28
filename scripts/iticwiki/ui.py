"""UI data payload (`ui/data.js`): pages, link graph, summary, dashboard charts."""
from __future__ import annotations

import json
import re

import pandas as pd

from .config import GEOJSON, ROOT, TYPE_META, UNKNOWN_EN, UNKNOWN_REGION, WEEKDAY_TH, WIKI
from .text import month_short, to_native, write_text

UI_CORE_LABELS = {
    "index.md": "สารบัญ (Index)",
    "overview.md": "ภาพรวม",
    "schema.md": "Schema / นิยาม",
    "hotspots.md": "Hotspots",
    "queries.md": "คู่มือ Query",
    "sources.md": "แหล่งข้อมูล",
    "terms.md": "เงื่อนไขการใช้ข้อมูล",
    "log.md": "Build Log",
    "types/index.md": "ประเภททั้งหมด",
    "provinces/index.md": "จังหวัดทั้งหมด",
    "months/index.md": "เดือนทั้งหมด",
    "roads/index.md": "ถนน/ทางหลวงทั้งหมด",
    "risk-points/index.md": "จุดเสี่ยงทั้งหมด",
    "events/index.md": "เหตุการณ์ใหญ่ทั้งหมด",
    "notes/README.md": "บันทึก (Notes)",
}
MD_LINK_RE = re.compile(r"\]\(([^)]+)\)")


def _split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end < 0:
        return {}, text
    fm_text = text[4:end]
    body = text[end + 4:].lstrip("\n")
    fm: dict = {}
    for line in fm_text.splitlines():
        if ":" not in line or line.startswith((" ", "\t")):
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        try:
            fm[k.strip()] = json.loads(v)
        except (ValueError, TypeError):
            fm[k.strip()] = v.strip('"')
    return fm, body


def _category_for(pid: str, fm: dict) -> str:
    if pid == "index.md" or pid.endswith("/index.md"):
        return "index"
    if pid.startswith("notes/"):
        return "note"
    if pid.startswith("types/"):
        return "type"
    if pid.startswith("provinces/"):
        return "province"
    if pid.startswith("months/"):
        return "month"
    if pid.startswith("roads/"):
        return "road"
    if pid.startswith("risk-points/"):
        return "risk"
    if pid.startswith("events/"):
        return "event"
    return "core"


MONTH_AXIS_TH = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
                 "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]


def build_dashboard_payload(df: pd.DataFrame, stats: dict) -> dict:
    """Aggregates for the dashboard view (charts + province map)."""
    meta = stats["meta"]
    quality = stats["quality"]

    types = [
        {"code": int(t["code"]), "slug": t["slug"], "th": t["th"], "en": t["en"],
         "records": int(t["records"]), "share": float(t["share"])}
        for t in sorted(stats["by_type"], key=lambda x: (-x["records"], x["code"]))
    ]

    month_keys = sorted(df["month"].dropna().unique().tolist())
    mt_pivot = (df.groupby(["month", "type"]).size().unstack(fill_value=0)
                  .reindex(index=month_keys, fill_value=0))
    top6 = types[:6]
    top6_codes = [t["code"] for t in top6]
    months_out = []
    for ym in month_keys:
        y, m = ym.split("-")
        months_out.append({
            "ym": ym,
            "axis": f"{MONTH_AXIS_TH[int(m) - 1]} {(int(y) + 543) % 100:02d}",
            "label": month_short(ym),
            "records": int(mt_pivot.loc[ym].sum()),
        })
    monthly_series = []
    for t in top6:
        code = t["code"]
        monthly_series.append({
            "name": t["th"], "code": code,
            "data": [int(mt_pivot.at[ym, code]) if code in mt_pivot.columns else 0 for ym in month_keys],
        })
    other_codes = [c for c in mt_pivot.columns if int(c) not in top6_codes]
    if other_codes:
        monthly_series.append({
            "name": f"อื่น ๆ ({len(other_codes)} ประเภท)", "code": None,
            "data": [int(mt_pivot.loc[ym, other_codes].sum()) for ym in month_keys],
        })

    provinces_out = [
        {"en": p["en"], "th": p["th"], "region": p["region"], "slug": p["slug"],
         "records": int(p["records"]), "share": float(p["share"])}
        for p in stats["by_province"] if p["en"] != UNKNOWN_EN
    ]
    unknown_province = int(quality["unknown_province_records"])

    regions_out = [{"region": r["region"], "records": int(r["records"])}
                   for r in stats["by_region"] if r["region"] != UNKNOWN_REGION]

    wh = (df.groupby(["weekday_num", "hour"]).size().unstack(fill_value=0)
            .reindex(index=range(7), columns=range(24), fill_value=0))
    weekday_hour = {
        "days": list(WEEKDAY_TH),
        "hours": list(range(24)),
        "values": [[int(v) for v in row] for row in wh.values.tolist()],
        "max": int(wh.values.max()) if wh.size else 0,
    }

    daily_counts = df.groupby("start_date").size()
    full_days = pd.date_range(start=str(df["start_date"].min()),
                              end=str(df["start_date"].max()), freq="D").strftime("%Y-%m-%d")
    daily_series = daily_counts.reindex(full_days, fill_value=0).astype(int)
    roll7 = daily_series.rolling(7, center=True, min_periods=1).mean()
    daily_out = [{"d": d, "n": int(daily_series[d]), "r": round(float(roll7[d]), 1)} for d in full_days]

    hotspots_out = []
    for h in stats["top_hotspots"][:15]:
        code = h.get("top_type_code")
        hotspots_out.append({
            "name": h["hotspot"],
            "provinceTh": h.get("province_th") or "",
            "provinceEn": h.get("province_en") or "",
            "kind": h.get("kind") or "",
            "lat": h.get("lat"),
            "lon": h.get("lon"),
            "records": int(h["records"]),
            "typeCode": int(code) if code is not None else None,
            "typeTh": TYPE_META[int(code)]["th"] if code is not None else "",
        })

    top_days_out = [{"date": d["date"], "records": int(d["records"])} for d in stats["top_days"][:6]]

    geo = json.loads(GEOJSON.read_text(encoding="utf-8"))
    map_features = [
        {"type": "Feature",
         "properties": {"name": f["properties"]["name"]},
         "geometry": f["geometry"]}
        for f in geo["features"]
    ]

    kpis = {
        "records": int(meta["records"]),
        "rawRows": int(meta["raw_rows"]),
        "exactDuplicates": int(meta["exact_duplicate_rows"]),
        "conflictingEids": int(meta["conflicting_eids"]),
        "eventClusters": int(meta.get("n_event_clusters", 0)),
        "types": int(meta["n_types"]),
        "provinces": int(meta["n_provinces"]),
        "contributors": int(meta["n_contributors"]),
        "days": int(meta["n_days"]),
        "firstStart": meta["first_start"],
        "lastStart": meta["last_start"],
        "unknownProvince": unknown_province,
        "invalidGeo": int(quality["invalid_geo_records"]),
        "defaultStopRecords": int(quality["default_stop_records"]),
        "defaultStopShare": float(quality["default_stop_share"]),
        "updateRecords": int(quality["update_records"]),
        "updateShare": float(quality["update_share"]),
        "repeatStartRecords": int(quality.get("repeat_start_records", 0)),
        "hotspotEmpty": int(quality["hotspot_empty_records"]),
    }

    passability = [{"label": k, "records": int(v)}
                   for k, v in quality["flood_passability"].items()]

    floods = stats.get("floods", {})
    flood_summary = {
        "records": floods.get("records", 0),
        "clusters": floods.get("event_clusters", 0),
        "repeatStart": floods.get("repeat_start_records", 0),
        "sep": {k: floods.get("sep", {}).get(k, 0) for k in ("records", "event_clusters", "repeat_start_records")},
        "oct": {k: floods.get("oct", {}).get(k, 0) for k in ("records", "event_clusters", "repeat_start_records")},
    }

    return to_native({
        "kpis": kpis,
        "types": types,
        "monthly": {"months": months_out, "series": monthly_series},
        "provinces": provinces_out,
        "regions": regions_out,
        "weekdayHour": weekday_hour,
        "daily": daily_out,
        "topDays": top_days_out,
        "hotspots": hotspots_out,
        "passability": passability,
        "floods": flood_summary,
        "unknownProvince": unknown_province,
        "geojson": {"type": "FeatureCollection", "features": map_features},
    })


def write_ui_data(stats: dict, df: pd.DataFrame) -> None:
    import posixpath
    from urllib.parse import unquote

    wiki_files = sorted(WIKI.rglob("*.md"))
    raw_pages: dict[str, dict] = {}
    for f in wiki_files:
        pid = f.relative_to(WIKI).as_posix()
        fm, body = _split_frontmatter(f.read_text(encoding="utf-8"))
        raw_pages[pid] = {"fm": fm, "body": body}

    all_ids = set(raw_pages)
    pages: dict[str, dict] = {}
    edges: dict[tuple[str, str], int] = {}

    for pid, item in raw_pages.items():
        fm, body = item["fm"], item["body"]
        category = _category_for(pid, fm)

        heading = ""
        for line in body.splitlines():
            if line.startswith("# "):
                heading = line[2:].strip()
                break
        if pid in UI_CORE_LABELS:
            label = UI_CORE_LABELS[pid]
        elif category == "type":
            label = str(fm.get("title_th") or heading.split(" — ")[0])
        elif category == "province":
            label = str(fm.get("province_th") or heading.split(" — ")[0])
        elif category == "month":
            label = str(fm.get("month_th") or heading)
        elif category == "road":
            label = str(fm.get("road") or heading.split(" — ")[0])
        elif category == "risk":
            label = str(fm.get("province_th") or heading.split(" — ")[0])
        elif category == "event":
            label = str(fm.get("title_th") or heading.split(" — ")[0])
        elif category == "note":
            label = heading or pid
        else:
            label = heading or pid

        if category == "type":
            subtitle = f"รหัส {fm.get('code', '')} · {fm.get('title_en', '')}".strip(" ·")
        elif category == "province":
            subtitle = f"{fm.get('province_en', '')} · {fm.get('region_th', '')}".strip(" ·")
        elif category == "month":
            subtitle = str(fm.get("month", ""))
        elif category == "road":
            subtitle = f"ถนน/ทางหลวง · {fm.get('records', 0)} รายงาน"
        elif category == "risk":
            subtitle = f"จุดเสี่ยง · {fm.get('province_th', '')} · {fm.get('lat', '')},{fm.get('lon', '')}"
        elif category == "event":
            subtitle = str(fm.get("entity_key", fm.get("page_type", "event")))
        elif category == "note":
            subtitle = "note (แก้มือได้)"
        else:
            subtitle = str(fm.get("page_type", category))

        targets: list[str] = []
        for m in MD_LINK_RE.finditer(body):
            t = m.group(1).strip().split("#")[0].strip()
            if not t or t.startswith(("http://", "https://", "mailto:", "#")):
                continue
            if not t.endswith(".md"):
                continue
            tgt = posixpath.normpath(posixpath.join(posixpath.dirname(pid), unquote(t)))
            if tgt in all_ids and tgt != pid:
                targets.append(tgt)
                key = tuple(sorted((pid, tgt)))
                edges[key] = edges.get(key, 0) + 1
        targets = sorted(set(targets))

        meta = {k: fm.get(k) for k in (
            "page_type", "code", "slug", "title_th", "title_en",
            "province_th", "province_en", "region_th", "month", "month_th",
            "records", "updated", "generated", "source", "road", "entity_kind",
            "entity_key", "lat", "lon") if k in fm}
        pages[pid] = {
            "id": pid,
            "label": label,
            "title": heading or label,
            "subtitle": subtitle,
            "category": category,
            "records": int(fm.get("records") or 0),
            "meta": meta,
            "body": body,
            "links": targets,
        }

    graph_nodes = [
        {"id": pid, "label": p["label"], "category": p["category"], "records": p["records"]}
        for pid, p in pages.items()
    ]
    graph_links = [{"source": a, "target": b, "weight": w} for (a, b), w in sorted(edges.items())]
    meta = stats["meta"]
    quality = stats["quality"]
    payload = {
        "generatedOn": meta["generated_on"],
        "summary": {
            "records": meta["records"],
            "rawRows": meta["raw_rows"],
            "types": meta["n_types"],
            "provinces": meta["n_provinces"],
            "months": len(meta["months"]),
            "contributors": meta["n_contributors"],
            "eventClusters": meta.get("n_event_clusters", 0),
            "firstStart": meta["first_start"],
            "lastStart": meta["last_start"],
            "defaultStopShare": quality["default_stop_share"],
            "updateShare": quality["update_share"],
            "repeatStartShare": quality.get("repeat_start_share", 0),
        },
        "graph": {"nodes": graph_nodes, "links": graph_links},
        "pages": pages,
        "charts": build_dashboard_payload(df, stats),
    }
    js = "window.WIKI_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    js = js.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    write_text(ROOT / "ui" / "data.js", js)
