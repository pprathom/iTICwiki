"""Raw input loading, dedupe, enrichment, spatial joins, and event clustering."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from .config import (
    AMBIGUOUS_TH, GEOJSON, PROVINCE_META, ROOT, TYPE_META, UNKNOWN_EN,
    UNKNOWN_REGION, UNKNOWN_SLUG, UNKNOWN_TH, WEEKDAY_TH,
)
from .text import province_slug, sha256_of


REQUIRED_COLUMNS = [
    "eid", "title", "title_en", "description", "description_en",
    "latitude", "longitude", "type", "start", "stop", "contributor",
]

PREFIX_REMOVALS = ["คืบหน้าเหตุ", "คืบหน้า", "เหตุ", "อัพเดท", "อัปเดต", "แจ้งเตือน", "ประกาศ"]
CATEGORY_WORDS = [
    "เพลิงไหม้หญ้า", "เพลิงไหม้บ้านเรือนประชาชน", "เพลิงไหม้กองขยะ", "เพลิงไหม้",
    "ไฟฟ้าลัดวงจรที่", "ไฟฟ้าลัดวงจร", "อุบัติเหตุ", "รถเสีย", "ก่อสร้าง",
    "ฝนตกหนัก", "ฝนตก", "น้ำท่วมทางหลวง", "น้ำท่วม", "การชุมนุม", "ด่านตรวจ",
    "รถติด", "จิปาถะ", "ลดราคา", "ร้องเรียน",
    "ขยายเวลาปิดเบี่ยงจราจรชั่วคราว", "ขยายเวลาปิดเบี่ยงจราจร",
    "ปิดเบี่ยงจราจรชั่วคราว", "ปิดเบี่ยงจราจร", "เบี่ยงจราจร",
    "ถนนปิด", "เหตุสั่นสะเทือน",
]

# Roads / intersections / bridges vs. area / landmark names
ROAD_RE = re.compile(
    r"^(?:ทางหลวง|ถนน|ทล\.|ถ\.|แยก|สะพาน|อุโมงค์|วงเวียน|ต่างระดับ|ทางยกระดับ|ทางด่วน|ซอย)"
)
ROAD_NUMBER_RE = re.compile(r"(?:ทางหลวง(?:หมายเลข)?|ทล\.)\s*(?:เลขที่\s*)?(\d{1,4})")
ROAD_NAMED_RE = re.compile(r"(?:ถนน|ทางหลวง|สะพาน|ทางด่วน|ทางยกระดับ|อุโมงค์)([^,(]{1,40})")


def extract_place(title) -> str:
    t = str(title or "").strip()
    changed = True
    while changed:
        changed = False
        for p in PREFIX_REMOVALS:
            if t.startswith(p):
                t = t[len(p):].strip()
                changed = True
    for c in sorted(CATEGORY_WORDS, key=len, reverse=True):
        if t.startswith(c):
            t = t[len(c):].strip()
            break
    if t.startswith("ระวัง"):
        parts = t.split(None, 1)
        t = parts[1].strip() if len(parts) > 1 else ""
    if t.startswith("สั่นสะเทือน") and "ในพื้นที่" in t:
        t = t.split("ในพื้นที่", 1)[1].strip()
    return re.sub(r"\s+", " ", t).strip()


def normalize_hotspot(place: str) -> str:
    s = place.strip()
    s = re.sub(r"\s*\((?:ผ่านได้|ผ่านไม่ได้)\)\s*", " ", s)
    s = re.sub(r"\s*(?:ขาเข้า|ขาออก)\s*$", "", s)
    s = re.sub(r"\s*\(.*\)\s*$", "", s).strip()
    m = re.match(r"^(\d{1,4})(?:\s+ช่วง|\s*$)", s)
    if m:
        s = f"ทางหลวง {m.group(1)}"
    return re.sub(r"\s+", " ", s).strip()


def classify_hotspot(name: str) -> str:
    """Return 'road' | 'place' | 'unknown' for a normalized hotspot name."""
    s = (name or "").strip()
    if not s:
        return "unknown"
    return "road" if ROAD_RE.search(s) else "place"


def extract_road(hotspot: str) -> str:
    """Normalize the primary road name from a hotspot label ('' if not a road).

    Examples: 'ทางหลวง 1' -> 'ทางหลวง 1'; 'ถนนพหลโยธิน' -> 'ถนนพหลโยธิน';
    'แยกปากเกร็ด' -> '' (intersection names stay as hotspots, not road pages).
    """
    s = (hotspot or "").strip()
    if not s:
        return ""
    m = ROAD_NUMBER_RE.search(s)
    if m:
        return f"ทางหลวง {m.group(1)}"
    if re.match(r"^(?:ถนน|ทางด่วน|ทางยกระดับ|สะพาน|อุโมงค์)", s):
        # drop direction / sub-detail after separators
        return re.split(r"[\s,(]+(?:ช่วง|ขาเข้า|ขาออก|จาก|ถึง)", s)[0].strip()
    return ""


def road_slug(name: str) -> str:
    m = ROAD_NUMBER_RE.search(name or "")
    if m:
        return f"highway-{m.group(1)}"
    # transliteration not available: stable short hash for Thai names
    import hashlib
    h = hashlib.sha1((name or "road").encode("utf-8")).hexdigest()[:8]
    return f"road-{h}"


def assign_provinces(df: pd.DataFrame) -> pd.DataFrame:
    """Spatial join กับขอบเขตจังหวัด (within -> nearest <= 3 กม. -> text fallback)."""
    import geopandas as gpd

    geo = gpd.read_file(GEOJSON)
    missing_meta = set(geo["name"]) - set(PROVINCE_META)
    if missing_meta:
        raise RuntimeError(f"ไม่มี metadata จังหวัด: {sorted(missing_meta)}")

    out = pd.Series([None] * len(df), index=df.index, dtype=object)
    valid_idx = df.index[df["geo_valid"]]
    if len(valid_idx):
        pts = gpd.GeoDataFrame(
            {"row_id": valid_idx},
            geometry=gpd.points_from_xy(df.loc[valid_idx, "longitude"], df.loc[valid_idx, "latitude"]),
            crs="EPSG:4326",
        )
        j = gpd.sjoin(pts, geo[["name", "geometry"]], how="left", predicate="within")
        j = j[~j["row_id"].duplicated(keep="first")]
        out.loc[j.loc[j["name"].notna(), "row_id"].values] = j.loc[j["name"].notna(), "name"].values

        left = pts[~pts["row_id"].isin(j.loc[j["name"].notna(), "row_id"])]
        if len(left):
            pts_m = left.to_crs(32647)
            geo_m = geo[["name", "geometry"]].to_crs(32647)
            near = gpd.sjoin_nearest(pts_m, geo_m, how="left", max_distance=3000)
            near = near[~near["row_id"].duplicated(keep="first")]
            out.loc[near.loc[near["name"].notna(), "row_id"].values] = near.loc[near["name"].notna(), "name"].values

    # text fallback เฉพาะแถวที่ยังไม่รู้จังหวัด
    th_to_en = {v[0]: k for k, v in PROVINCE_META.items()}
    th_names = sorted(th_to_en, key=len, reverse=True)
    for idx in df.index[out.isna()]:
        text = f"{df.at[idx, 'title'] or ''} {df.at[idx, 'description'] or ''} {df.at[idx, 'title_en'] or ''} {df.at[idx, 'description_en'] or ''}"
        found = None
        for th in th_names:
            pos = text.find(th)
            if pos < 0:
                continue
            if th in AMBIGUOUS_TH:
                before = text[max(0, pos - 6):pos]
                if not re.search(r"(?:จ\.|จังหวัด|อำเภอ|อ\.|ตำบล|ต\.)$", before):
                    continue
            found = th_to_en[th]
            break
        if found:
            out.at[idx] = found

    out = out.fillna(UNKNOWN_EN)
    df["province_en"] = out.values
    df["province_th"] = df["province_en"].map(lambda x: UNKNOWN_TH if x == UNKNOWN_EN else PROVINCE_META[x][0])
    df["region_th"] = df["province_en"].map(lambda x: UNKNOWN_REGION if x == UNKNOWN_EN else PROVINCE_META[x][1])
    df["province_slug"] = df["province_en"].map(lambda x: UNKNOWN_SLUG if x == UNKNOWN_EN else province_slug(x))
    return df


def _cluster_by_time(key_values: list[np.ndarray], t_hours: np.ndarray, gap_hours: float) -> tuple[np.ndarray, np.ndarray]:
    """Sweep-line 1D temporal clustering per key.

    Returns (cluster_index per sorted position, cluster_sizes aligned to sorted positions).
    """
    n = len(t_hours)
    if n == 0:
        return np.empty(0, dtype=np.int64), np.empty(0, dtype=np.int64)
    keys = list(zip(*key_values))
    ids = np.empty(n, dtype=np.int64)
    cid = -1
    prev = None
    cur_end = -np.inf
    for i in range(n):
        k = keys[i]
        if k != prev or t_hours[i] > cur_end + gap_hours:
            cid += 1
            cur_end = t_hours[i]
            prev = k
        else:
            if t_hours[i] > cur_end:
                cur_end = t_hours[i]
        ids[i] = cid
    sizes = np.bincount(ids, minlength=cid + 1)
    return ids, sizes[ids]


def assign_event_clusters(df: pd.DataFrame, flood_gap_hours: float = 24.0,
                          other_gap_hours: float = 6.0, grid_decimals: int = 2) -> pd.DataFrame:
    """Group reports into probable events by type + place + ~1 km grid + time gap.

    Heuristic, NOT ground truth:
    - same `type`, `province_en`, `hotspot` (or title when hotspot empty)
    - same coordinate grid cell rounded to `grid_decimals` (~1.1 km at 2 decimals)
    - consecutive reports within `gap_hours` of each other (using `start` only,
      because `stop` is mostly a system default of start+60 min)
    Floods (type 6) use a longer 24 h gap because DOH re-reports the same stretch
    with the same original `start` across several days. Invalid/unknown coordinates
    get a unique cluster each (never merged blindly).
    """
    df = df.copy()
    cluster_ids = np.zeros(len(df), dtype=np.int64)
    cluster_first = np.ones(len(df), dtype=bool)
    cluster_size = np.ones(len(df), dtype=np.int64)
    next_id = 1

    for (typ, prov), idx in df.groupby(["type", "province_en"], sort=True).groups.items():
        sub = df.loc[idx]
        gap = flood_gap_hours if int(typ) == 6 else other_gap_hours
        geo = sub["geo_valid"].to_numpy()
        valid_pos = np.where(geo)[0]
        invalid_pos = np.where(~geo)[0]
        if len(valid_pos):
            v = sub.iloc[valid_pos].copy()
            lat_r = v["latitude"].round(grid_decimals).to_numpy()
            lon_r = v["longitude"].round(grid_decimals).to_numpy()
            place = np.where(v["hotspot"].to_numpy() != "", v["hotspot"].to_numpy(),
                             v["title_place"].to_numpy())
            # sort by key + start + eid
            order = np.lexsort((v["eid"].to_numpy(), v["start"].astype("int64").to_numpy(),
                                lon_r, lat_r, place.astype(str)))
            sv = v.iloc[order]
            lat_s = lat_r[order]
            lon_s = lon_r[order]
            place_s = place.astype(str)[order]
            t_s = (sv["start"].astype("int64").to_numpy() / 1e9 / 3600.0)
            ids, sizes = _cluster_by_time(
                [place_s, lat_s.astype(str), lon_s.astype(str)], t_s, gap)
            local_cid = ids + next_id
            next_id += int(ids.max()) + 1 if len(ids) else 0
            # first report in cluster = earliest start/eid (already sorted within key)
            seen = set()
            first_flags = np.zeros(len(sv), dtype=bool)
            for j, c in enumerate(ids):
                if c not in seen:
                    seen.add(c)
                    first_flags[j] = True
            orig_idx = v.index[order].to_numpy()
            # map back by positional index in df
            pos_map = df.index.get_indexer(orig_idx)
            cluster_ids[pos_map] = local_cid
            cluster_first[pos_map] = first_flags
            cluster_size[pos_map] = sizes
        for p in invalid_pos:
            pos = df.index.get_loc(sub.index[p])
            cluster_ids[pos] = next_id
            cluster_first[pos] = True
            cluster_size[pos] = 1
            next_id += 1

    df["event_cluster_id"] = cluster_ids
    df["is_cluster_first"] = cluster_first
    df["cluster_report_count"] = cluster_size
    return df


def add_repeat_flags(df: pd.DataFrame) -> pd.DataFrame:
    """Flag reports that repeat the exact same start/title/coordinate (bulk updates)."""
    key = [
        df["type"].astype(str), df["title"].fillna(""),
        df["start"].astype("int64").astype(str),
        df["latitude"].round(5).astype(str), df["longitude"].round(5).astype(str),
    ]
    rep = pd.Series(list(zip(*key)), index=df.index)
    grp_size = rep.groupby(rep).transform("size")
    df["repeat_start_group_size"] = grp_size.astype("int64").values
    df["is_repeat_start"] = (grp_size > 1).values
    # among identical start/title/coord repeats, the row with the longest stop is the latest update
    keep_score = df["stop"].astype("int64")
    df["_keep_score"] = keep_score
    order = df.sort_values(["type", "title", "start", "latitude", "longitude", "_keep_score", "eid"])
    latest_eid = set()
    for _, g in order.groupby(["type", "title", "start", "latitude", "longitude"], sort=False):
        latest_eid.add(int(g.iloc[-1]["eid"]))
    df["is_latest_repeat"] = df["eid"].isin(latest_eid)
    df.drop(columns=["_keep_score"], inplace=True)
    return df


def load_raw_frame(input_path: Path, incremental: bool = True) -> tuple[pd.DataFrame, dict]:
    """Read the immutable base CSV plus optional incremental ingest batches."""
    raw = pd.read_csv(input_path, encoding="utf-8-sig", low_memory=False)
    base_rows = len(raw)
    inc_files: list[str] = []
    inc_rows = 0
    if incremental:
        try:
            from .ingest import load_incremental
            inc = load_incremental()
            if inc is not None and len(inc):
                inc = inc.reindex(columns=raw.columns)
                raw = pd.concat([raw, inc], ignore_index=True)
                inc_rows = len(inc)
                inc_files = ["data/ingest/incidents_append.csv"]
        except Exception:
            # incremental store is optional; never break a base build
            pass
    raw["eid"] = raw["eid"].astype("int64")
    raw["type"] = raw["type"].astype("int64")
    meta = {
        "base_rows": int(base_rows),
        "incremental_rows": int(inc_rows),
        "incremental_files": inc_files,
        "input_path": str(input_path.relative_to(ROOT)).replace("\\", "/")
        if input_path.is_relative_to(ROOT) else str(input_path),
        "source_bytes": input_path.stat().st_size,
        "source_sha256": sha256_of(input_path),
    }
    return raw, meta


def prepare(input_path: Path, incremental: bool = True, assign_spatial: bool = True) -> tuple[pd.DataFrame, dict]:
    raw, load_meta = load_raw_frame(input_path, incremental=incremental)
    raw_rows = len(raw)
    exact_dup_rows = int(raw.duplicated().sum())

    exact_dedup = raw.drop_duplicates()
    nun = exact_dedup.groupby("eid").nunique()
    conflict_eids = int((nun.max(axis=1) > 1).sum()) if len(nun) else 0

    work = raw.copy()
    work["_filled"] = work.notna().sum(axis=1)
    work["_enlen"] = work["description_en"].fillna("").str.len()
    work["_thlen"] = work["description"].fillna("").str.len()
    work = work.sort_values(["eid", "_filled", "_enlen", "_thlen"],
                            ascending=[True, False, False, False], kind="mergesort")
    df = (work.drop_duplicates("eid", keep="first")
              .drop(columns=["_filled", "_enlen", "_thlen"])
              .reset_index(drop=True))

    df["start"] = pd.to_datetime(df["start"], errors="coerce")
    df["stop"] = pd.to_datetime(df["stop"], errors="coerce")
    df["duration_min"] = ((df["stop"] - df["start"]).dt.total_seconds() / 60.0).round(2)
    df["stop_is_default"] = df["duration_min"] == 60.0
    df["geo_valid"] = df["latitude"].between(5.5, 20.5) & df["longitude"].between(97.0, 106.0)

    df["is_update"] = df["title"].fillna("").str.contains("คืบหน้า|อัพเดท|อัปเดต")

    mask6 = df["type"] == 6
    txt = df["title"].fillna("") + " " + df["description"].fillna("")
    df["passability"] = ""
    df.loc[mask6, "passability"] = np.select(
        [txt[mask6].str.contains("ผ่านไม่ได้"), txt[mask6].str.contains("ผ่านได้")],
        ["ผ่านไม่ได้", "ผ่านได้"], default="ไม่ระบุ")

    df["start_date"] = df["start"].dt.strftime("%Y-%m-%d")
    df["month"] = df["start"].dt.strftime("%Y-%m")
    df["hour"] = df["start"].dt.hour.astype("int64")
    df["weekday_num"] = df["start"].dt.weekday.astype("int64")
    df["weekday_th"] = df["weekday_num"].map(lambda i: WEEKDAY_TH[i])

    df["title_place"] = df["title"].map(extract_place)
    df["hotspot"] = df["title_place"].map(normalize_hotspot)
    df["hotspot_kind"] = df["hotspot"].map(classify_hotspot)
    df["road"] = df["hotspot"].map(extract_road)

    df["type_th"] = df["type"].map(lambda c: TYPE_META[int(c)]["th"])
    df["type_en"] = df["type"].map(lambda c: TYPE_META[int(c)]["en"])
    df["type_slug"] = df["type"].map(lambda c: TYPE_META[int(c)]["slug"])

    if assign_spatial:
        df = assign_provinces(df)
    else:
        # useful for lightweight unit tests without geopandas/geojson join
        df["province_en"] = df.get("province_en", UNKNOWN_EN)
        df["province_th"] = df["province_en"].map(lambda x: UNKNOWN_TH if x == UNKNOWN_EN else PROVINCE_META[x][0])
        df["region_th"] = df["province_en"].map(lambda x: UNKNOWN_REGION if x == UNKNOWN_EN else PROVINCE_META[x][1])
        df["province_slug"] = df["province_en"].map(lambda x: UNKNOWN_SLUG if x == UNKNOWN_EN else province_slug(x))
    df["hotspot_key"] = df["hotspot"].str.cat(df["province_en"].fillna(UNKNOWN_EN), sep="|")
    df = df.sort_values(["start", "eid"], kind="mergesort").reset_index(drop=True)
    df = assign_event_clusters(df)
    df = add_repeat_flags(df)

    raw_meta = {
        **load_meta,
        "raw_rows": int(raw_rows),
        "exact_duplicate_rows": int(exact_dup_rows),
        "conflicting_eids": int(conflict_eids),
        "records": int(len(df)),
    }
    return df, raw_meta
