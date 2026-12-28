"""Aggregate statistics for wiki pages, dashboard, and derived/stats.json."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from .clean import extract_road, road_slug
from .config import (
    PROVINCE_META, REGION_ORDER, TYPE_META, UNKNOWN_EN, UNKNOWN_REGION,
    UNKNOWN_SLUG, UNKNOWN_TH, WEEKDAY_TH,
)
from .text import mask_contributor, to_native


def _top_counts(series: pd.Series, n: int = 10) -> list[dict]:
    vc = series.value_counts()
    return [{"value": str(k), "records": int(v)} for k, v in vc.head(n).items()]


def _hotspot_groups(df: pd.DataFrame) -> pd.DataFrame:
    """Hotspots keyed by (name + province) — never merge same name across provinces."""
    h = df[df["hotspot"] != ""].copy()
    if h.empty:
        return h
    h["province_en"] = h["province_en"].fillna(UNKNOWN_EN)
    return h


def _point_clusters(sub: pd.DataFrame, top_n: int = 5) -> list[dict]:
    """Spatial sub-clusters inside one hotspot using ~1.1 km grid cells."""
    geo = sub[sub["geo_valid"]].copy()
    if geo.empty:
        return []
    geo["_latr"] = geo["latitude"].round(2)
    geo["_lonr"] = geo["longitude"].round(2)
    out = []
    for (la, lo), g in geo.groupby(["_latr", "_lonr"]):
        out.append({
            "lat": round(float(la), 2),
            "lon": round(float(lo), 2),
            "records": int(len(g)),
            "top_type_code": int(g["type"].value_counts().index[0]),
            "top_type_th": TYPE_META[int(g["type"].value_counts().index[0])]["th"],
            "sample_eids": [int(x) for x in g.sort_values("start")["eid"].head(3)],
        })
    out.sort(key=lambda c: (-c["records"], c["lat"], c["lon"]))
    return out[:top_n]


def hotspot_stats(df: pd.DataFrame, limit: int = 100) -> list[dict]:
    h = _hotspot_groups(df)
    if h.empty:
        return []
    hotspots = []
    for (name, prov), g in h.groupby(["hotspot", "province_en"], sort=True):
        if len(g) < 2:
            continue
        prov_th = UNKNOWN_TH if prov == UNKNOWN_EN else PROVINCE_META.get(prov, (prov, ""))[0]
        geo = g[g["geo_valid"]]
        clusters = _point_clusters(g)
        lat = float(geo["latitude"].median()) if len(geo) else None
        lon = float(geo["longitude"].median()) if len(geo) else None
        top_t = int(g["type"].value_counts().index[0])
        n_cells = int(geo.assign(_la=geo["latitude"].round(2), _lo=geo["longitude"].round(2))
                      .groupby(["_la", "_lo"]).ngroups) if len(geo) else 0
        hotspots.append({
            "hotspot": name,
            "province_en": prov,
            "province_th": prov_th,
            "key": f"{name}|{prov}",
            "kind": str(g["hotspot_kind"].iloc[0]),
            "records": int(len(g)),
            "top_type_code": top_t,
            "lat": round(lat, 5) if lat is not None else None,
            "lon": round(lon, 5) if lon is not None else None,
            "n_grid_cells": n_cells,
            "point_clusters": clusters,
            "sample_eids": [int(x) for x in g.sort_values(["start", "eid"], ascending=[False, False])["eid"].head(4)],
        })
    hotspots.sort(key=lambda x: (-x["records"], x["hotspot"], x["province_en"]))
    return hotspots[:limit]


def road_stats(df: pd.DataFrame, limit: int = 30) -> list[dict]:
    r = df[df["road"].fillna("") != ""].copy()
    if r.empty:
        return []
    r["road"] = r["road"].map(lambda s: extract_road(s) or s)
    out = []
    for road, g in r.groupby("road"):
        if len(g) < 2:
            continue
        top_prov = g.loc[g["province_en"] != UNKNOWN_EN, "province_en"].value_counts()
        top_type = g["type"].value_counts()
        variants = g.loc[g["hotspot"] != "", "hotspot"].value_counts()
        months = g["month"].value_counts().sort_index()
        out.append({
            "road": road,
            "slug": road_slug(road),
            "records": int(len(g)),
            "province_count": int(top_prov.size),
            "months_count": int(months.size),
            "top_type_code": int(top_type.index[0]),
            "top_province": str(top_prov.index[0]) if len(top_prov) else UNKNOWN_EN,
            "provinces": [{"en": str(k), "records": int(v)} for k, v in top_prov.head(6).items()],
            "types": [{"code": int(k), "records": int(v)} for k, v in top_type.head(8).items()],
            "hotspot_variants": [{"hotspot": str(k), "records": int(v)} for k, v in variants.head(6).items()],
            "monthly": [{"month": str(k), "records": int(v)} for k, v in months.items()],
            "first_start": g["start"].min().isoformat(),
            "last_start": g["start"].max().isoformat(),
            "median_duration_min": float(g["duration_min"].median()) if len(g) else None,
            "default_stop_records": int(g["stop_is_default"].sum()),
            "update_records": int(g["is_update"].sum()),
            "sample_eids": [int(x) for x in g.sort_values(["start", "eid"], ascending=[False, False])["eid"].head(5)],
        })
    out.sort(key=lambda x: (-x["records"], x["road"]))
    return out[:limit]


def risk_point_stats(df: pd.DataFrame, limit: int = 24) -> list[dict]:
    """Dense ~1 km grid cells (จุดเสี่ยงเชิงพื้นที่) from valid coordinates."""
    g0 = df[df["geo_valid"] & (df["province_en"] != UNKNOWN_EN)].copy()
    if g0.empty:
        return []
    g0["_latr"] = g0["latitude"].round(2)
    g0["_lonr"] = g0["longitude"].round(2)
    out = []
    for (la, lo), g in g0.groupby(["_latr", "_lonr"]):
        if len(g) < 5:
            continue
        top_prov = g["province_en"].value_counts()
        prov = str(top_prov.index[0])
        top_type = g["type"].value_counts()
        slug = f"lat{la:.2f}_lon{lo:.2f}".replace(".", "p").replace("-", "m")
        top_hot = g.loc[g["hotspot"] != "", "hotspot"].value_counts()
        out.append({
            "id": slug,
            "lat": round(float(la), 2),
            "lon": round(float(lo), 2),
            "records": int(len(g)),
            "province_en": prov,
            "province_th": PROVINCE_META.get(prov, (prov, ""))[0],
            "top_type_code": int(top_type.index[0]),
            "types": [{"code": int(k), "records": int(v)} for k, v in top_type.head(6).items()],
            "top_hotspot": str(top_hot.index[0]) if len(top_hot) else "",
            "top_hotspot_records": int(top_hot.iloc[0]) if len(top_hot) else 0,
            "months": len(g["month"].unique()),
            "sample_eids": [int(x) for x in g.sort_values(["start", "eid"], ascending=[False, False])["eid"].head(5)],
        })
    out.sort(key=lambda x: (-x["records"], x["province_en"], x["lat"], x["lon"]))
    return out[:limit]


def flood_stats(df: pd.DataFrame) -> dict:
    f = df[df["type"] == 6].copy()
    total = len(f)
    clusters = int(f["event_cluster_id"].nunique()) if total else 0

    def summarize(sub: pd.DataFrame) -> dict:
        n = int(len(sub))
        if not n:
            return {"records": 0, "event_clusters": 0}
        first = sub.sort_values("start").drop_duplicates("event_cluster_id")
        hours_before = [{"hour": int(h), "records": int(c)} for h, c in
                        sub["hour"].value_counts().reindex(range(24), fill_value=0).items()]
        hours_after = [{"hour": int(h), "records": int(c)} for h, c in
                       first["hour"].value_counts().reindex(range(24), fill_value=0).items()]
        top_prov = sub.loc[sub["province_en"] != UNKNOWN_EN, "province_en"].value_counts()
        top_hot = sub.loc[sub["hotspot"] != "", "hotspot"].value_counts()
        return {
            "records": n,
            "event_clusters": int(sub["event_cluster_id"].nunique()),
            "reports_per_cluster": round(n / max(int(sub["event_cluster_id"].nunique()), 1), 2),
            "repeat_start_records": int(sub["is_repeat_start"].sum()),
            "repeat_start_share": round(float(sub["is_repeat_start"].mean()), 4),
            "repeat_groups": int((sub["repeat_start_group_size"] > 1).sum()),
            "median_duration_min": float(sub["duration_min"].median()),
            "default_stop_records": int(sub["stop_is_default"].sum()),
            "update_records": int(sub["is_update"].sum()),
            "province_count": int(top_prov.size),
            "top_provinces": [{"en": str(k), "records": int(v)} for k, v in top_prov.head(8).items()],
            "top_hotspots": [{"hotspot": str(k), "records": int(v)} for k, v in top_hot.head(8).items()],
            "hours_before": hours_before,
            "hours_after": hours_after,
            "first_start": sub["start"].min().isoformat(),
            "last_start": sub["start"].max().isoformat(),
        }

    by_month = {}
    for ym in sorted(f["month"].dropna().unique()):
        by_month[str(ym)] = summarize(f[f["month"] == ym])
    sep = f[f["month"] == "2026-09"]
    oct_ = f[f["month"] == "2026-10"]
    sep_oct = f[f["month"].isin(["2026-09", "2026-10"])]
    # example repeated-start groups (top by group size then title)
    examples = []
    if not f.empty:
        rep = f[f["is_repeat_start"]].copy()
        if not rep.empty:
            rep["_g"] = (rep["type"].astype(str) + "|" + rep["title"].fillna("") + "|"
                         + rep["start"].astype("int64").astype(str) + "|"
                         + rep["latitude"].round(5).astype(str) + "|"
                         + rep["longitude"].round(5).astype(str))
            order = rep.groupby("_g").agg(
                records=("eid", "size"), eids=("eid", lambda s: [int(x) for x in s.head(6)]),
                title=("title", "first"), start=("start", "first"),
                province_en=("province_en", "first"), hotspot=("hotspot", "first"),
                stop_min=("stop", "min"), stop_max=("stop", "max"),
            ).reset_index()
            order = order.sort_values(["records", "start"], ascending=[False, True]).head(8)
            for r in order.itertuples():
                examples.append({
                    "records": int(r.records), "eids": r.eids,
                    "title": str(r.title), "start": r.start.isoformat(),
                    "province_en": str(r.province_en), "hotspot": str(r.hotspot),
                    "stop_min": r.stop_min.isoformat(), "stop_max": r.stop_max.isoformat(),
                })
    return {
        "records": total,
        "event_clusters": clusters,
        "reports_per_cluster": round(total / max(clusters, 1), 2) if total else 0,
        "repeat_start_records": int(f["is_repeat_start"].sum()) if total else 0,
        "repeat_start_share": round(float(f["is_repeat_start"].mean()), 4) if total else 0,
        "by_month": by_month,
        "sep": summarize(sep),
        "oct": summarize(oct_),
        "sep_oct": summarize(sep_oct),
        "repeat_examples": examples,
    }


def build_stats(df: pd.DataFrame, raw_meta: dict, input_path: Path) -> dict:
    total = len(df)

    def count_table(col: str, limit: int | None = None) -> list[dict]:
        vc = df[col].value_counts(dropna=False)
        if limit:
            vc = vc.head(limit)
        return [{"value": str(k), "records": int(v)} for k, v in vc.items()]

    types = []
    for code, meta in sorted(TYPE_META.items()):
        g = df[df["type"] == code]
        n = len(g)
        top_prov = g.loc[g["province_en"] != UNKNOWN_EN, "province_en"].value_counts()
        top_hot = g.loc[g["hotspot"] != "", ["hotspot", "province_en"]].value_counts()
        types.append({
            "code": int(code), "slug": meta["slug"], "th": meta["th"], "en": meta["en"],
            "records": int(n), "share": round(n / total, 4) if total else 0,
            "event_clusters": int(g["event_cluster_id"].nunique()) if n else 0,
            "median_duration_min": float(g["duration_min"].median()) if n else None,
            "default_stop_records": int(g["stop_is_default"].sum()),
            "update_records": int(g["is_update"].sum()),
            "top_province": top_prov.index[0] if len(top_prov) else None,
            "top_hotspot": f"{top_hot.index[0][0]} ({top_hot.index[0][1]})" if len(top_hot) else None,
        })

    provinces = []
    for en, g in df.groupby("province_en"):
        th, region = (UNKNOWN_TH, UNKNOWN_REGION) if en == UNKNOWN_EN else PROVINCE_META[en]
        top_hot = g.loc[g["hotspot"] != "", ["hotspot", "province_en"]].value_counts()
        top_type = g["type"].value_counts()
        provinces.append({
            "en": en, "th": th, "region": region, "slug": UNKNOWN_SLUG if en == UNKNOWN_EN else (
                "bangkok" if en == "Bangkok Metropolis" else en.lower().replace(" ", "-")),
            "records": int(len(g)), "share": round(len(g) / total, 4) if total else 0,
            "event_clusters": int(g["event_cluster_id"].nunique()),
            "top_type_code": int(top_type.index[0]) if len(top_type) else None,
            "top_hotspot": top_hot.index[0][0] if len(top_hot) else None,
            "first_start": g["start"].min().isoformat() if len(g) else None,
            "last_start": g["start"].max().isoformat() if len(g) else None,
        })
    provinces.sort(key=lambda p: (-p["records"], p["en"]))

    months = []
    for ym, g in df.groupby("month"):
        prov = g.loc[g["province_en"] != UNKNOWN_EN, "province_en"].value_counts()
        months.append({
            "month": ym, "records": int(len(g)),
            "event_clusters": int(g["event_cluster_id"].nunique()),
            "top_type_code": int(g["type"].value_counts().index[0]),
            "top_province": str(prov.index[0]) if len(prov) else UNKNOWN_EN,
        })
    months.sort(key=lambda m: m["month"])

    hvc = df["hour"].value_counts().reindex(range(24), fill_value=0)
    wvc = df["weekday_th"].value_counts().reindex(WEEKDAY_TH, fill_value=0)
    dvc = df.groupby("start_date").size().sort_values(ascending=False)

    passability = {k: int(v) for k, v in df.loc[df["type"] == 6, "passability"].value_counts().items()}

    masked_contrib = df["contributor"].map(mask_contributor).value_counts()
    by_contributor_masked = [{"value": str(k), "records": int(v)} for k, v in masked_contrib.items()]

    stats = {
        "meta": {
            **raw_meta,
            "generated_on": str(raw_meta.get("generated_on") or date.today().isoformat()),
            "first_start": df["start"].min().isoformat(),
            "last_start": df["start"].max().isoformat(),
            "stop_min": df["stop"].min().isoformat(),
            "stop_max": df["stop"].max().isoformat(),
            "n_types": int(df["type"].nunique()),
            "n_provinces": int(df.loc[df["province_en"] != UNKNOWN_EN, "province_en"].nunique()),
            "n_contributors": int(df["contributor"].nunique()),
            "n_days": int(df["start_date"].nunique()),
            "months": [m["month"] for m in months],
            "n_event_clusters": int(df["event_cluster_id"].nunique()),
            "geojson_source": "apisit/thailand.json (thailandWithName.json, simplified polygons)",
        },
        "quality": {
            "missing_title_en": int(df["title_en"].isna().sum()),
            "missing_description": int(df["description"].isna().sum()),
            "missing_description_en": int(df["description_en"].isna().sum()),
            "default_stop_records": int(df["stop_is_default"].sum()),
            "default_stop_share": round(float(df["stop_is_default"].mean()), 4),
            "update_records": int(df["is_update"].sum()),
            "update_share": round(float(df["is_update"].mean()), 4),
            "repeat_start_records": int(df["is_repeat_start"].sum()),
            "repeat_start_share": round(float(df["is_repeat_start"].mean()), 4),
            "negative_duration_records": int((df["duration_min"] < 0).sum()),
            "duration_gt_7d_records": int((df["duration_min"] > 7 * 1440).sum()),
            "invalid_geo_records": int((~df["geo_valid"]).sum()),
            "unknown_province_records": int((df["province_en"] == UNKNOWN_EN).sum()),
            "hotspot_empty_records": int((df["hotspot"] == "").sum()),
            "road_records": int((df["road"] != "").sum()),
            "flood_passability": passability,
        },
        "by_type": types,
        "by_province": provinces,
        "by_region": [{"region": r, "records": int((df["region_th"] == r).sum())}
                      for r in df["region_th"].value_counts().index],
        "by_month": months,
        "by_hour": [{"hour": int(h), "records": int(v)} for h, v in hvc.items()],
        "by_weekday": [{"weekday": d, "records": int(v)} for d, v in wvc.items()],
        "top_hotspots": hotspot_stats(df),
        "roads": road_stats(df),
        "risk_points": risk_point_stats(df),
        "floods": flood_stats(df),
        "top_days": [{"date": d, "records": int(v)} for d, v in dvc.head(20).items()],
        "by_contributor": count_table("contributor"),
        "by_contributor_masked": by_contributor_masked,
    }
    return to_native(stats)
