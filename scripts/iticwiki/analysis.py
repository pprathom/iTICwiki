"""LLM-authored analysis blocks and template rendering with strict tokens/citations.

Hand-written analyses live in `wiki/notes/analyses/<kind>/<slug>.md` (never
overwritten by the build). They must:
- cite `[eid: 123456]` (or `[eid: 1, 2]`) on every claim line,
- use `{{token}}` placeholders for every number (the script computes values),
- link to related wiki pages.
The build substitutes tokens from a per-page computed context; the lint step
verifies citations, tokens, links, digits, and stale generated pages.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from .config import ANALYSES, WIKI

TOKEN_RE = re.compile(r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}")
CITATION_RE = re.compile(r"\[eid:\s*(\d+(?:\s*,\s*\d+)*)\]")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
URL_RE = re.compile(r"https?://\S+")
HTML_TAG_RE = re.compile(r"<[^>]+>")


class AnalysisError(ValueError):
    pass


def extract_citations(text: str) -> list[int]:
    out: list[int] = []
    for m in CITATION_RE.finditer(text or ""):
        for part in m.group(1).split(","):
            p = part.strip()
            if p:
                out.append(int(p))
    return out


def render_tokens(text: str, ctx: dict, strict: bool = True) -> str:
    def repl(m: re.Match) -> str:
        key = m.group(1)
        if key not in ctx:
            if strict:
                raise AnalysisError(f"ไม่รู้จัก token: {{{{{key}}}}}")
            return m.group(0)
        return str(ctx[key])
    return TOKEN_RE.sub(repl, text)


def unresolved_tokens(text: str) -> list[str]:
    return [m.group(1) for m in TOKEN_RE.finditer(text or "")]


def cite(eids, n: int = 3) -> str:
    vals = []
    for e in eids:
        try:
            v = int(e)
        except (TypeError, ValueError):
            continue
        if v not in vals:
            vals.append(v)
        if len(vals) >= n:
            break
    if not vals:
        return ""
    return "[eid: " + ", ".join(str(v) for v in vals) + "]"


def analysis_file(kind: str, slug: str) -> Path:
    return ANALYSES / kind / f"{slug}.md"


def strip_frontmatter(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end >= 0:
            return text[end + 4:].lstrip("\n")
    return text


def load_analysis_body(kind: str, slug: str) -> str | None:
    p = analysis_file(kind, slug)
    if not p.exists():
        return None
    return strip_frontmatter(p.read_text(encoding="utf-8")).strip()


def render_analysis(kind: str, slug: str, ctx: dict, sample_eids: list[int],
                    fallback_bullets: list[str] | None = None) -> tuple[str, str]:
    """Return (markdown, source) where source is 'notes' or 'auto'."""
    body = load_analysis_body(kind, slug)
    if body:
        rendered = render_tokens(body, ctx, strict=True)
        rendered = rendered.replace("{{", "&#123;&#123;")  # visual fallback if literal
        return rendered, "notes"
    bullets = fallback_bullets or [
        f"- กลุ่มนี้มี **{ctx.get('records', '—')}** รายงานหลัง dedupe ด้วย `eid` (ดูตัวเลขทั้งหมดในตารางด้านบน) {cite(sample_eids, 3)}"
    ]
    auto = "\n".join(f"- {b.lstrip('- ').strip()}" for b in bullets)
    auto += "\n\n> หมายเหตุ: หน้านี้ยังไม่มีบทวิเคราะห์ที่มนุษย์/LLM เขียนไว้ใน `wiki/notes/analyses/" + kind + "/" + slug + ".md` — ข้อความด้านบนเป็นข้อสังเกตอัตโนมัติจากข้อมูล\n"
    return auto, "auto"


def check_analysis_text_claims(kind: str, slug: str) -> list[str]:
    """Basic static checks on an analysis file (used by lint and tests)."""
    body = load_analysis_body(kind, slug)
    if body is None:
        return []
    errs: list[str] = []
    for i, line in enumerate(body.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith(">") or s.startswith("```"):
            continue
        if s.startswith("<!--"):
            continue
        # allow pure horizontal rule
        if set(s) <= {"-", "*", "_", " "}:
            continue
        if not extract_citations(s):
            errs.append(f"notes/analyses/{kind}/{slug}.md:{i}: ข้อความไม่มีหลักฐาน eid")
        # numbers must come from script tokens, not hand-typed
        tmp = CITATION_RE.sub("", s)
        tmp = TOKEN_RE.sub("", tmp)
        tmp = MD_LINK_RE.sub("", tmp)
        tmp = URL_RE.sub("", tmp)
        if re.search(r"\d", tmp):
            errs.append(f"notes/analyses/{kind}/{slug}.md:{i}: มีตัวเลขที่พิมพ์เอง (ให้ใช้ {{{{token}}}})")
    return errs
