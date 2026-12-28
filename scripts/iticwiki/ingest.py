"""Incremental feed ingestion (CSV/JSONL/JSON) with idempotent batch tracking.

Feeds are appended to `data/ingest/incidents_append.csv` (local, gitignored) and
recorded in `data/ingest/manifest.json` by content hash. The build combines the
immutable base CSV with this append store, so new feed chunks do not require
rewriting the raw source file.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .config import INGEST_DIR, ROOT
from .clean import REQUIRED_COLUMNS

APPEND_CSV = INGEST_DIR / "incidents_append.csv"
MANIFEST = INGEST_DIR / "manifest.json"
FEED_SUFFIXES = {".csv", ".jsonl", ".ndjson", ".json"}


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def _file_sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_feed(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
    elif suffix in (".jsonl", ".ndjson"):
        df = pd.read_json(path, lines=True, dtype=False)
    elif suffix == ".json":
        obj = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(obj, dict):
            for key in ("records", "data", "items"):
                if isinstance(obj.get(key), list):
                    obj = obj[key]
                    break
            else:
                obj = [obj]
        df = pd.DataFrame(obj)
    else:
        raise ValueError(f"unsupported feed format: {path.suffix}")
    if df.empty:
        return pd.DataFrame(columns=REQUIRED_COLUMNS)
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    df = df[REQUIRED_COLUMNS].copy()
    df["eid"] = pd.to_numeric(df["eid"], errors="coerce")
    df["type"] = pd.to_numeric(df["type"], errors="coerce")
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    df = df.dropna(subset=["eid", "type"])
    df["eid"] = df["eid"].astype("int64")
    df["type"] = df["type"].astype("int64")
    for col in ("title", "title_en", "description", "description_en", "start", "stop", "contributor"):
        df[col] = df[col].fillna("").astype(str)
    return df.reset_index(drop=True)


def _row_hash(row: pd.Series) -> str:
    payload = "|".join(
        f"{c}={'' if pd.isna(row.get(c)) else str(row.get(c)).strip()}"
        for c in REQUIRED_COLUMNS
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _load_manifest() -> dict:
    if MANIFEST.exists():
        try:
            return json.loads(MANIFEST.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            pass
    return {"version": 1, "total_rows": 0, "batches": [], "feeds": {}}


def _save_manifest(manifest: dict) -> None:
    INGEST_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")


def load_incremental() -> pd.DataFrame | None:
    if not APPEND_CSV.exists():
        return None
    df = pd.read_csv(APPEND_CSV, encoding="utf-8-sig", low_memory=False)
    if df.empty:
        return None
    return df


def ingest_paths(targets: list[Path], reset: bool = False) -> dict:
    """Ingest one or more feed files/directories incrementally.

    Returns a summary dict {feeds_processed, files_skipped, rows_added, total_rows}.
    Running the same feed twice is a no-op (batch sha256 tracked in manifest).
    """
    if reset:
        for p in (APPEND_CSV, MANIFEST):
            if p.exists():
                p.unlink()
    files: list[Path] = []
    for t in targets:
        p = Path(t)
        if p.is_dir():
            files.extend(sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in FEED_SUFFIXES))
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(f"ไม่พบ feed: {p}")

    manifest = _load_manifest()
    existing = load_incremental()
    existing_hashes: set[str] = set()
    if existing is not None:
        existing_hashes = {_row_hash(r) for _, r in existing.iterrows()}

    summary = {"feeds_processed": 0, "files_skipped": 0, "rows_added": 0, "total_rows": int(manifest.get("total_rows", 0))}
    for f in files:
        fsha = _file_sha(f)
        if fsha in manifest.get("feeds", {}):
            summary["files_skipped"] += 1
            continue
        df = _read_feed(f)
        keep = []
        added_hashes: set[str] = set()
        for _, row in df.iterrows():
            h = _row_hash(row)
            if h in existing_hashes or h in added_hashes:
                continue
            added_hashes.add(h)
            keep.append(row)
        added_df = pd.DataFrame(keep, columns=REQUIRED_COLUMNS) if keep else pd.DataFrame(columns=REQUIRED_COLUMNS)
        if len(added_df):
            INGEST_DIR.mkdir(parents=True, exist_ok=True)
            write_header = not APPEND_CSV.exists() or APPEND_CSV.stat().st_size == 0
            added_df.to_csv(APPEND_CSV, mode="a", header=write_header, index=False, encoding="utf-8")
            existing_hashes.update(added_hashes)
        entry = {
            "path": _rel(f), "sha256": fsha, "rows_in": int(len(df)),
            "rows_added": int(len(added_df)), "rows_skipped_dup": int(len(df) - len(added_df)),
            "ingested_at": _now(),
        }
        manifest.setdefault("feeds", {})[fsha] = entry
        manifest.setdefault("batches", []).append({"sha256": fsha, "rows_added": int(len(added_df)), "ingested_at": entry["ingested_at"], "path": _rel(f)})
        manifest["total_rows"] = int(manifest.get("total_rows", 0)) + int(len(added_df))
        _save_manifest(manifest)
        summary["feeds_processed"] += 1
        summary["rows_added"] += int(len(added_df))
        summary["total_rows"] = manifest["total_rows"]
    return summary


def ingest_status() -> dict:
    m = _load_manifest()
    return {
        "append_csv": _rel(APPEND_CSV),
        "append_exists": APPEND_CSV.exists(),
        "append_bytes": APPEND_CSV.stat().st_size if APPEND_CSV.exists() else 0,
        "total_rows": int(m.get("total_rows", 0)),
        "feeds": len(m.get("feeds", {})),
        "batches": m.get("batches", []),
    }
