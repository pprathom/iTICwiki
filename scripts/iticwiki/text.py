"""Formatting, escaping, masking, and small text helpers."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .config import (
    MONTH_TH, PROVINCE_META, TYPE_META, UNKNOWN_EN, UNKNOWN_TH,
)


def province_slug(en_name: str) -> str:
    if en_name == "Bangkok Metropolis":
        return "bangkok"
    return en_name.lower().replace(" ", "-")


# --------------------------------------------------------------------------
# Small formatting helpers
# --------------------------------------------------------------------------
# Escape '&' unless it already starts a valid HTML entity, so repeated calls
# are idempotent (md_table(esc()) must not turn &lt; into &amp;lt;).
_AMP_RE = re.compile(r"&(?!(?:[a-zA-Z][a-zA-Z0-9]*|#\d+|#x[0-9a-fA-F]+);)")


def escape_html(value) -> str:
    """Escape &, <, > so untrusted report text cannot inject HTML/JS."""
    s = str(value if value is not None else "")
    s = _AMP_RE.sub("&amp;", s)
    return s.replace("<", "&lt;").replace(">", "&gt;")


def esc(value) -> str:
    """Normalize a value for a Markdown table cell and escape HTML/JS."""
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    s = str(value).replace("\r", " ").replace("\n", " ")
    s = s.replace("|", "\\|")
    s = re.sub(r"\s+", " ", s).strip()
    return escape_html(s)


def fmt(n) -> str:
    try:
        if pd.isna(n):
            return "—"
    except (TypeError, ValueError):
        pass
    if isinstance(n, (float, np.floating)):
        return f"{float(n):,.1f}"
    return f"{int(n):,}"


def pct(part, total, digits=1) -> str:
    if not total:
        return "0.0%"
    return f"{part / total * 100:.{digits}f}%"


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
EMAIL_ANY_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?66|0)\d(?:[\s.-]?\d){7,8}(?!\d)")


def mask_contributor(value) -> str:
    """Mask e-mail and personal `itic.<name>` contributor handles (PII)."""
    s = str(value or "").strip()
    if not s:
        return ""
    if EMAIL_RE.match(s):
        local, domain = s.split("@", 1)
        keep = local[:2] if len(local) > 2 else local[:1]
        return f"{keep}***@{domain}"
    if s.lower().startswith("itic."):
        return "itic.***"
    return s


def redact_text(value, limit: int | None = None) -> str:
    """Redact e-mails/phone numbers from free-text fields (for public samples)."""
    s = "" if value is None else str(value)
    try:
        if pd.isna(value):
            s = ""
    except (TypeError, ValueError):
        pass
    s = EMAIL_ANY_RE.sub("[อีเมล]", s)
    s = PHONE_RE.sub("[เบอร์โทร]", s)
    if limit and len(s) > limit:
        s = s[: limit - 1].rstrip() + "…"
    return s


def md_table(headers, rows) -> str:
    out = ["| " + " | ".join(str(h) for h in headers) + " |",
           "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        out.append("| " + " | ".join(esc(c) for c in row) + " |")
    return "\n".join(out)


def snippet(text, limit=180) -> str:
    """One-line excerpt safe for Markdown tables (escapes HTML and pipes)."""
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(s) > limit:
        s = s[: limit - 1].rstrip() + "…"
    return escape_html(s.replace("|", "\\|"))


def frontmatter(**kw) -> str:
    lines = ["---"]
    for k, v in kw.items():
        if isinstance(v, bool):
            val = "true" if v else "false"
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            val = str(v)
        else:
            val = json.dumps(str(v), ensure_ascii=False)
        lines.append(f"{k}: {val}")
    lines.append("---")
    return "\n".join(lines) + "\n"


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def month_label(ym: str) -> str:
    y, m = ym.split("-")
    return f"{MONTH_TH[int(m) - 1]} {int(y) + 543} ({ym})"


def month_short(ym: str) -> str:
    y, m = ym.split("-")
    return f"{MONTH_TH[int(m) - 1]} {int(y) + 543}"


def hour_label(h: int) -> str:
    return f"{h:02d}:00–{h:02d}:59"


def type_label(code: int) -> str:
    m = TYPE_META[int(code)]
    return f"{m['th']} ({m['en']})"


def type_link(code: int, prefix: str = "", label: str | None = None) -> str:
    m = TYPE_META[int(code)]
    if label is None:
        label = m["th"]
    return f"[{label}]({prefix}types/{m['slug']}.md)"


def province_link(en_name: str, prefix: str = "", label: str | None = None) -> str:
    th = UNKNOWN_TH if en_name == UNKNOWN_EN else PROVINCE_META[en_name][0]
    if label is None:
        label = th
    return f"[{label}]({prefix}provinces/{province_slug(en_name)}.md)"


def month_link(ym: str, prefix: str = "", label: str | None = None) -> str:
    if label is None:
        label = month_short(ym)
    return f"[{label}]({prefix}months/{ym}.md)"


def hotspot_label(s: str) -> str:
    return s if s else "(ไม่ระบุสถานที่)"


def to_native(obj):
    if isinstance(obj, dict):
        return {str(k): to_native(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_native(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (pd.Timestamp, datetime, date)):
        return obj.isoformat()
    if obj is pd.NA or obj is pd.NaT:
        return None
    if isinstance(obj, float) and (np.isnan(obj) or np.isinf(obj)):
        return None
    return obj


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
