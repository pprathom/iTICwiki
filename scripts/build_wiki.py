#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_wiki.py — สร้าง "iTIC Wiki" (LLM Wiki) — หน้าชุดข้อมูลรายงานเหตุการณ์และ UI

อ่าน      : data/incidents/event2026.csv  (raw, ไม่แก้ไข)
สร้าง     : derived/incidents_clean.parquet, derived/stats.json, derived/geocodes.parquet (+ csv.gz), derived/README.md
            wiki/index.md (หน้าแรก iTIC Wiki), wiki/datasets/incidents-2026/*.md (overview, schema, hotspots, queries, types/, provinces/, months/)
            wiki/sources.md, wiki/log.md, README.md, llms.txt, AGENTS.md, ui/data.js
            (หน้า wiki/about/, wiki/knowledge/, wiki/topics/, wiki/datasets/index.md, wiki/datasets/accidents-api/, wiki/notes/ เขียนมือ ไม่ถูกเขียนทับ)

รัน       : python scripts/build_wiki.py
ต้องมี    : pandas, numpy, geopandas, pyarrow
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import warnings
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "incidents" / "event2026.csv"
GEOJSON = ROOT / "scripts" / "data" / "thailand_provinces.geojson"
GEOCODE_DIR = ROOT / "scripts" / "data" / "geocodes"  # provinces.csv (77), areas.csv (อำเภอ/ตำบล)
DERIVED = ROOT / "derived"
WIKI = ROOT / "wiki"
DATASET_SLUG = "incidents-2026"
DATASET_DIR = WIKI / "datasets" / DATASET_SLUG
TODAY = date.today().isoformat()
REVIEWER = "ทีม iTIC Wiki"
ISSUES_URL = "https://github.com/pprathom/iTICwiki/issues/new"
LIMITATIONS_LINK = "ข้อจำกัดและคุณภาพข้อมูลฉบับเต็มดูที่ [ภาพรวมชุดข้อมูล]({href}) — ตัวเลขคือจำนวนรายงานหลัง dedupe ไม่ใช่จำนวนเหตุการณ์จริง และ `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที"

# --------------------------------------------------------------------------
# Metadata: incident types (รหัสอ้างอิงจากรูปแบบหัวเรื่องในข้อมูล)
# --------------------------------------------------------------------------
TYPE_META = {
    1: dict(slug="vehicle-breakdown", th="รถเสีย", en="Vehicle breakdown",
            desc="ยานพาหนะจอดเสียหรือขัดข้องบนถนน (มักมีคำว่า 'รถเสีย' หรือ 'คืบหน้ารถเสีย' นำหน้า)",
            caution="ส่วนใหญ่เป็นรายงานสั้น ๆ ที่ระบุเพียงถนน/ทิศทาง; รายการ 'คืบหน้า' คือการอัปเดตของเหตุเดิม"),
    2: dict(slug="road-construction", th="ก่อสร้าง", en="Road construction",
            desc="งานก่อสร้างหรือปรับปรุงเส้นทาง (ขึ้นต้นด้วย 'ก่อสร้าง')",
            caution="มีจำนวนน้อย (26 รายการ) จึงไม่ควรสรุปเป็นตัวแทนงานก่อสร้างทั้งหมดในประเทศ"),
    3: dict(slug="accident", th="อุบัติเหตุ", en="Traffic accident",
            desc="อุบัติเหตุจราจร (ขึ้นต้นด้วย 'อุบัติเหตุ' หรือ 'คืบหน้าอุบัติเหตุ')",
            caution="เป็นประเภทที่ใหญ่ที่สุด (ประมาณ 59% ของข้อมูล) และมีรายงานอัปเดต ('คืบหน้า') ปะปนอยู่มาก; รายละเอียดมักบอกประเภทยานพาหนะและสถานที่"),
    5: dict(slug="heavy-rain", th="ฝนตก", en="Rain / heavy rain",
            desc="รายงานฝนตกหรือฝนตกหนักในพื้นที่ (ขึ้นต้นด้วย 'ฝนตก')",
            caution="เป็นการรายงานสภาพอากาศที่อาจกระทบการจราจร ไม่ใช่เหตุขัดขวางการจราจรโดยตรง"),
    6: dict(slug="flooding", th="น้ำท่วม", en="Flooding",
            desc="น้ำท่วมหรือน้ำท่วมขังบนถนน/ทางหลวง (ขึ้นต้นด้วย 'น้ำท่วม' หรือ 'น้ำท่วมทางหลวง')",
            caution="ข้อมูลส่วนใหญ่มาจาก DOH Admin และมักระบุสถานะการผ่านได้ในหัวเรื่อง (ดูคอลัมน์ passability); ระยะเวลาอาจยาวหลายวันถึงหลายสัปดาห์"),
    7: dict(slug="assembly", th="การชุมนุม", en="Assembly / protest",
            desc="การชุมนุมหรือกิจกรรมรวมกลุ่มที่อาจกระทบการจราจร (ขึ้นต้นด้วย 'การชุมนุม')",
            caution="มีจำนวนน้อย (43 รายการ)"),
    8: dict(slug="announcement", th="ประกาศ/กิจกรรม", en="Announcement / advisory",
            desc="ประกาศ แนะนำเลี่ยงจราจร กิจกรรม ราคาน้ำมัน และข่าวสารอื่น ๆ ที่ไม่ใช่เหตุขัดขวางโดยตรง",
            caution="เนื้อหาหลากหลาย (ประกาศ, ซ้อมแผนดับเพลิง, ราคาน้ำมัน, ทางด่วนฟรี) ควรอ่านหัวเรื่องก่อนใช้งาน"),
    9: dict(slug="checkpoint", th="ด่านตรวจ", en="Checkpoint",
            desc="ด่านตรวจหรือจุดตรวจ (ขึ้นต้นด้วย 'ด่านตรวจ')",
            caution="มีจำนวนน้อย (40 รายการ) และหลายรายการไม่มีรายละเอียดสถานที่"),
    10: dict(slug="congestion", th="รถติด", en="Traffic congestion",
            desc="การจราจรติดขัด (ขึ้นต้นด้วย 'รถติด')",
            caution="เป็นการสังเกตการณ์ ณ เวลาหนึ่ง ไม่มีข้อมูลความเร็วหรือความยาวคิว"),
    11: dict(slug="misc", th="จิปาถะ", en="Miscellaneous",
            desc="เหตุการณ์เบ็ดเตล็ด (ขึ้นต้นด้วย 'จิปาถะ')",
            caution="มีเพียง 11 รายการ และข้อมูลไม่เป็นมาตรฐาน"),
    12: dict(slug="hazard-warning", th="ระวังเหตุ/สิ่งกีดขวาง", en="Hazard warning",
            desc="คำเตือนอันตรายหรือสิ่งกีดขวางบนถนน เช่น สิ่งของตกหล่น ต้นไม้ล้ม คราบน้ำมัน ไฟจราจรขัดข้อง",
            caution="หัวเรื่องขึ้นต้นด้วย 'ระวัง...' หลายแบบ จึงจัดกลุ่มด้วยกฎในสคริปต์; บางรายการเป็นเหตุที่เกิดขึ้นแล้ว"),
    13: dict(slug="ceremony-event", th="งานพิธี/กิจกรรม", en="Ceremony / event",
            desc="งานพิธี งานรับปริญญา การจัดงานวิ่ง/คอนเสิร์ต และกิจกรรมที่อาจกระทบการจราจร",
            caution="เป็นเหตุการณ์ตามกำหนดการ ไม่ใช่เหตุฉุกเฉิน"),
    14: dict(slug="promotion", th="ลดราคา", en="Promotion / sale",
            desc="ประกาศลดราคาหรือโปรโมชัน (ขึ้นต้นด้วย 'ลดราคา')",
            caution="มีเพียง 5 รายการ และไม่ใช่เหตุจราจรโดยตรง"),
    15: dict(slug="fire", th="เพลิงไหม้", en="Fire / short circuit",
            desc="เหตุเพลิงไหม้ หญ้าไหม้ กองขยะไหม้ หรือไฟฟ้าลัดวงจร (มีทั้งรายงานเหตุและ 'คืบหน้า')",
            caution="มีรายงานอัปเดต ('คืบหน้า') จำนวนมากของเหตุเดิม แต่ละเหตุจึงปรากฏหลายแถว"),
    16: dict(slug="complaint", th="ร้องเรียน", en="Complaint",
            desc="เรื่องร้องเรียนเกี่ยวกับการจราจรหรือการก่อสร้าง (ขึ้นต้นด้วย 'ร้องเรียน')",
            caution="มีเพียง 16 รายการ"),
    18: dict(slug="traffic-diversion", th="เบี่ยงจราจร", en="Traffic diversion",
            desc="การเบี่ยงหรือเปลี่ยนเส้นทางจราจร (ขึ้นต้นด้วย 'เบี่ยงจราจร' หรือ 'ปิดเบี่ยงจราจร')",
            caution="มักเป็นแผนงานล่วงหน้าที่มีระยะเวลาหลายวัน (stop ไม่ใช่ค่าเริ่มต้น 60 นาที)"),
    19: dict(slug="road-closure", th="ถนนปิด", en="Road closure",
            desc="ถนนปิดหรือปิดการจราจรชั่วคราว (ขึ้นต้นด้วย 'ถนนปิด' หรือ 'ปิดการจราจร')",
            caution="มีจำนวนน้อย (72 รายการ) แต่ผลกระทบสูง"),
    20: dict(slug="vibration", th="เหตุสั่นสะเทือน", en="Vibration / earthquake alert",
            desc="การแจ้งเตือนเหตุสั่นสะเทือน (ระดับต่าง ๆ) ในพื้นที่ตำบล/แขวง",
            caution="ทั้ง 1,309 รายการมาจาก contributor เดียว (rugon) และเป็นการแจ้งเตือนอัตโนมัติ ไม่ใช่เหตุจราจรโดยตรง; ตำแหน่งเป็นระดับพื้นที่ ไม่ใช่จุดเกิดเหตุ",
            ),
}

# --------------------------------------------------------------------------
# Metadata: 77 provinces from bundled GeoJSON (apisit/thailand.json, simplified)
# --------------------------------------------------------------------------
PROVINCE_META = {
    "Mae Hong Son": ("แม่ฮ่องสอน", "ภาคเหนือ"),
    "Chiang Mai": ("เชียงใหม่", "ภาคเหนือ"),
    "Chiang Rai": ("เชียงราย", "ภาคเหนือ"),
    "Lamphun": ("ลำพูน", "ภาคเหนือ"),
    "Lampang": ("ลำปาง", "ภาคเหนือ"),
    "Phrae": ("แพร่", "ภาคเหนือ"),
    "Nan": ("น่าน", "ภาคเหนือ"),
    "Phayao": ("พะเยา", "ภาคเหนือ"),
    "Phitsanulok": ("พิษณุโลก", "ภาคเหนือ"),
    "Sukhothai": ("สุโขทัย", "ภาคเหนือ"),
    "Uttaradit": ("อุตรดิตถ์", "ภาคเหนือ"),
    "Tak": ("ตาก", "ภาคเหนือ"),
    "Kamphaeng Phet": ("กำแพงเพชร", "ภาคเหนือ"),
    "Phichit": ("พิจิตร", "ภาคเหนือ"),
    "Phetchabun": ("เพชรบูรณ์", "ภาคเหนือ"),
    "Nakhon Sawan": ("นครสวรรค์", "ภาคเหนือ"),
    "Uthai Thani": ("อุทัยธานี", "ภาคเหนือ"),
    "Chumphon": ("ชุมพร", "ภาคใต้"),
    "Nakhon Si Thammarat": ("นครศรีธรรมราช", "ภาคใต้"),
    "Phuket": ("ภูเก็ต", "ภาคใต้"),
    "Phangnga": ("พังงา", "ภาคใต้"),
    "Ranong": ("ระนอง", "ภาคใต้"),
    "Surat Thani": ("สุราษฎร์ธานี", "ภาคใต้"),
    "Krabi": ("กระบี่", "ภาคใต้"),
    "Phatthalung": ("พัทลุง", "ภาคใต้"),
    "Satun": ("สตูล", "ภาคใต้"),
    "Songkhla": ("สงขลา", "ภาคใต้"),
    "Trang": ("ตรัง", "ภาคใต้"),
    "Yala": ("ยะลา", "ภาคใต้"),
    "Narathiwat": ("นราธิวาส", "ภาคใต้"),
    "Pattani": ("ปัตตานี", "ภาคใต้"),
    "Suphan Buri": ("สุพรรณบุรี", "ภาคตะวันตก"),
    "Kanchanaburi": ("กาญจนบุรี", "ภาคตะวันตก"),
    "Ang Thong": ("อ่างทอง", "ภาคกลาง"),
    "Chai Nat": ("ชัยนาท", "ภาคกลาง"),
    "Lop Buri": ("ลพบุรี", "ภาคกลาง"),
    "Nakhon Nayok": ("นครนายก", "ภาคกลาง"),
    "Prachin Buri": ("ปราจีนบุรี", "ภาคตะวันออก"),
    "Phra Nakhon Si Ayutthaya": ("พระนครศรีอยุธยา", "ภาคกลาง"),
    "Pathum Thani": ("ปทุมธานี", "ภาคกลาง"),
    "Sing Buri": ("สิงห์บุรี", "ภาคกลาง"),
    "Saraburi": ("สระบุรี", "ภาคกลาง"),
    "Bangkok Metropolis": ("กรุงเทพมหานคร", "ภาคกลาง"),
    "Nonthaburi": ("นนทบุรี", "ภาคกลาง"),
    "Nakhon Pathom": ("นครปฐม", "ภาคกลาง"),
    "Phetchaburi": ("เพชรบุรี", "ภาคตะวันตก"),
    "Prachuap Khiri Khan": ("ประจวบคีรีขันธ์", "ภาคตะวันตก"),
    "Ratchaburi": ("ราชบุรี", "ภาคตะวันตก"),
    "Samut Prakan": ("สมุทรปราการ", "ภาคกลาง"),
    "Samut Sakhon": ("สมุทรสาคร", "ภาคกลาง"),
    "Samut Songkhram": ("สมุทรสงคราม", "ภาคกลาง"),
    "Si Sa Ket": ("ศรีสะเกษ", "ภาคตะวันออกเฉียงเหนือ"),
    "Ubon Ratchathani": ("อุบลราชธานี", "ภาคตะวันออกเฉียงเหนือ"),
    "Amnat Charoen": ("อำนาจเจริญ", "ภาคตะวันออกเฉียงเหนือ"),
    "Yasothon": ("ยโสธร", "ภาคตะวันออกเฉียงเหนือ"),
    "Chon Buri": ("ชลบุรี", "ภาคตะวันออก"),
    "Chachoengsao": ("ฉะเชิงเทรา", "ภาคตะวันออก"),
    "Chanthaburi": ("จันทบุรี", "ภาคตะวันออก"),
    "Sa Kaeo": ("สระแก้ว", "ภาคตะวันออก"),
    "Rayong": ("ระยอง", "ภาคตะวันออก"),
    "Trat": ("ตราด", "ภาคตะวันออก"),
    "Buri Ram": ("บุรีรัมย์", "ภาคตะวันออกเฉียงเหนือ"),
    "Chaiyaphum": ("ชัยภูมิ", "ภาคตะวันออกเฉียงเหนือ"),
    "Khon Kaen": ("ขอนแก่น", "ภาคตะวันออกเฉียงเหนือ"),
    "Kalasin": ("กาฬสินธุ์", "ภาคตะวันออกเฉียงเหนือ"),
    "Maha Sarakham": ("มหาสารคาม", "ภาคตะวันออกเฉียงเหนือ"),
    "Nakhon Ratchasima": ("นครราชสีมา", "ภาคตะวันออกเฉียงเหนือ"),
    "Roi Et": ("ร้อยเอ็ด", "ภาคตะวันออกเฉียงเหนือ"),
    "Surin": ("สุรินทร์", "ภาคตะวันออกเฉียงเหนือ"),
    "Loei": ("เลย", "ภาคตะวันออกเฉียงเหนือ"),
    "Nong Khai": ("หนองคาย", "ภาคตะวันออกเฉียงเหนือ"),
    "Sakon Nakhon": ("สกลนคร", "ภาคตะวันออกเฉียงเหนือ"),
    "Udon Thani": ("อุดรธานี", "ภาคตะวันออกเฉียงเหนือ"),
    "Nong Bua Lam Phu": ("หนองบัวลำภู", "ภาคตะวันออกเฉียงเหนือ"),
    "Nakhon Phanom": ("นครพนม", "ภาคตะวันออกเฉียงเหนือ"),
    "Mukdahan": ("มุกดาหาร", "ภาคตะวันออกเฉียงเหนือ"),
    "Bueng Kan": ("บึงกาฬ", "ภาคตะวันออกเฉียงเหนือ"),
}

REGION_ORDER = ["ภาคเหนือ", "ภาคตะวันออกเฉียงเหนือ", "ภาคกลาง", "ภาคตะวันออก", "ภาคตะวันตก", "ภาคใต้", "ไม่ทราบ"]
UNKNOWN_EN, UNKNOWN_TH, UNKNOWN_REGION, UNKNOWN_SLUG = "Unknown", "ไม่ทราบพื้นที่", "ไม่ทราบ", "unknown"
AMBIGUOUS_TH = {"เลย", "ตาก", "แพร่", "น่าน", "พะเยา", "ตรัง", "ระนอง", "ยะลา", "สตูล"}

WEEKDAY_TH = ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์"]
MONTH_TH = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
            "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]


def province_slug(en_name: str) -> str:
    if en_name == "Bangkok Metropolis":
        return "bangkok"
    return en_name.lower().replace(" ", "-")


# --------------------------------------------------------------------------
# Small formatting helpers
# --------------------------------------------------------------------------
def esc(value) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    s = str(value).replace("\r", " ").replace("\n", " ")
    s = html.escape(s, quote=False)  # source text is untrusted
    s = s.replace("|", "\\|")
    return re.sub(r"\s+", " ", s).strip()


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


def mask_contributor(value) -> str:
    """Mask e-mail style contributor handles before publishing wiki pages (PII)."""
    s = str(value or "").strip()
    if not EMAIL_RE.match(s):
        return s
    local, domain = s.split("@", 1)
    keep = local[:2] if len(local) > 2 else local[:1]
    return f"{keep}***@{domain}"


def md_table(headers, rows) -> str:
    out = ["| " + " | ".join(str(h) for h in headers) + " |",
           "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        out.append("| " + " | ".join(esc(c) for c in row) + " |")
    return "\n".join(out)


def snippet(text, limit=180) -> str:
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(s) > limit:
        s = s[: limit - 1].rstrip() + "…"
    return s  # md_table() escapes every cell; escaping here would double it


def frontmatter(**kw) -> str:
    kw.setdefault("reviewer", REVIEWER)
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


def review_footer() -> str:
    return (f"\n> ผู้ตรวจทาน: {REVIEWER} · พบข้อมูลผิดหรือลิงก์เสีย? "
            f"[แจ้งแก้ไขที่ GitHub Issues]({ISSUES_URL})\n")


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


# --------------------------------------------------------------------------
# Cleaning / enrichment
# --------------------------------------------------------------------------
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


def place_kind(name: str) -> str:
    road = ("ถนน", "ทางหลวง", "ซอย", "สะพาน", "แยก", "อุโมงค์", "ทางด่วน", "ทางพิเศษ")
    return "ถนน/จุดจราจร" if name.startswith(road) else "พื้นที่/อื่น ๆ"


# Heuristic thresholds: validate against real data before quoting the results.
FLOOD_LINK_M, FLOOD_LINK_HOURS = 200, 48
AREA_LINK_M = 10_000


def link_clusters(df: pd.DataFrame, max_m: float, max_hours: float | None = None) -> pd.Series:
    """Single-linkage clusters by distance (and start-time gap). Returns smallest eid per cluster."""
    d = df.sort_values(["start", "eid"], kind="mergesort")
    lat = np.radians(d["latitude"].to_numpy(float))
    lon = np.radians(d["longitude"].to_numpy(float))
    hrs = ((d["start"] - d["start"].min()).dt.total_seconds() / 3600).to_numpy()
    ok = d["geo_valid"].to_numpy(bool)
    parent = list(range(len(d)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    first = 0
    for i in range(len(d)):
        if max_hours is not None:
            while hrs[i] - hrs[first] > max_hours:
                first += 1
        if not ok[i] or i == first:
            continue
        x = (lon[first:i] - lon[i]) * np.cos(lat[i])
        y = lat[first:i] - lat[i]
        near = np.nonzero((np.hypot(x, y) * 6_371_000 <= max_m) & ok[first:i])[0]
        for j in near + first:
            parent[find(int(j))] = find(i)
    roots = [find(i) for i in range(len(d))]
    return d["eid"].groupby(roots).transform("min").reindex(df.index)


def add_clusters(df: pd.DataFrame) -> pd.DataFrame:
    # incident_id: repeated flood reports at one spot share an id; other types stay 1 report = 1 id
    df["incident_id"] = df["eid"]
    flood = df[df["type"] == 6]
    if len(flood):
        df.loc[flood.index, "incident_id"] = link_clusters(flood, FLOOD_LINK_M, FLOOD_LINK_HOURS)

    # split identical area names that are far apart; roads are long, so keep them whole
    df["hotspot_site"] = 1
    areas = df[(df["hotspot"] != "") & df["geo_valid"]]
    for (name, _), g in areas.groupby(["hotspot", "province_en"]):
        if place_kind(name) == "ถนน/จุดจราจร" or len(g) < 2:
            continue
        cid = link_clusters(g, AREA_LINK_M)
        rank = {c: n for n, c in enumerate(cid.value_counts().index, 1)}
        df.loc[g.index, "hotspot_site"] = cid.map(rank)
    return df


def normalize_hotspot(place: str) -> str:
    s = place.strip()
    s = re.sub(r"\s*\((?:ผ่านได้|ผ่านไม่ได้)\)\s*", " ", s)
    s = re.sub(r"\s*(?:ขาเข้า|ขาออก)\s*$", "", s)
    s = re.sub(r"\s*\(.*\)\s*$", "", s).strip()
    m = re.match(r"^(\d{1,4})(?:\s+ช่วง|\s*$)", s)
    if m:
        s = f"ทางหลวง {m.group(1)}"
    return re.sub(r"\s+", " ", s).strip()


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


def load_geocodes() -> pd.DataFrame:
    """อ่านตาราง geocode อ้างอิง (จังหวัด/อำเภอ/ตำบล) แล้วคืนเป็นตารางยาว 1 แถว/1 รหัส

    ที่มา: `scripts/data/geocodes/provinces.csv` (77 จังหวัด) และ `areas.csv` (อำเภอ/ตำบล)
    ตรวจสอบความสอดคล้องกับ PROVINCE_META และกฎ Prefix ของรหัสก่อนสร้าง outputs
    """
    prov = pd.read_csv(GEOCODE_DIR / "provinces.csv", dtype=str, encoding="utf-8-sig")
    areas = pd.read_csv(GEOCODE_DIR / "areas.csv", dtype=str, encoding="utf-8-sig")
    prov = prov.rename(columns={"Code": "province_code", "Province_TH": "name_th", "Province_EN": "name_en"})

    # -- validation: จังหวัด
    if len(prov) != 77 or prov["province_code"].nunique() != 77:
        raise ValueError(f"provinces.csv ต้องมี 77 จังหวัดไม่ซ้ำ (พบ {len(prov)} แถว, {prov['province_code'].nunique()} รหัส)")
    meta_th = {v[0] for v in PROVINCE_META.values()}
    if set(prov["name_th"]) != meta_th:
        raise ValueError("ชื่อจังหวัดใน provinces.csv ไม่ตรงกับ PROVINCE_META ของสคริปต์")

    # -- validation: อำเภอ/ตำบล
    if set(areas["province_code"]) != set(prov["province_code"]):
        raise ValueError("รหัสจังหวัดใน areas.csv ไม่ตรงกับ provinces.csv")
    if not areas.apply(lambda r: r["district_code"].startswith(r["province_code"]), axis=1).all():
        raise ValueError("district_code บางแถวไม่ขึ้นต้นด้วยรหัสจังหวัด")
    if not areas.apply(lambda r: r["subdistrict_code"].startswith(r["district_code"]), axis=1).all():
        raise ValueError("subdistrict_code บางแถวไม่ขึ้นต้นด้วยรหัสอำเภอ")
    if areas["subdistrict_code"].duplicated().any():
        raise ValueError("subdistrict_code ซ้ำใน areas.csv")
    name_map = prov.set_index("province_code")["name_th"].to_dict()
    if (areas["province_name"] != areas["province_code"].map(name_map)).any():
        raise ValueError("ชื่อจังหวัดใน areas.csv ไม่ตรงกับ provinces.csv")

    # -- tidy long table: province → district → subdistrict
    out = pd.concat([
        prov[["province_code", "name_th", "name_en"]].assign(
            level="province", code=prov["province_code"], parent_code="",
            district_code=""),
        areas[["province_code", "district_code", "district_name"]].drop_duplicates(
            "district_code").assign(
            level="district", code=lambda d: d["district_code"],
            parent_code=lambda d: d["province_code"], district_code=lambda d: d["district_code"],
            name_th=lambda d: d["district_name"], name_en=""),
        areas[["province_code", "province_name", "district_code", "subdistrict_code", "subdistrict_name"]].assign(
            level="subdistrict", code=lambda d: d["subdistrict_code"],
            parent_code=lambda d: d["district_code"], district_code=lambda d: d["district_code"],
            name_th=lambda d: d["subdistrict_name"], name_en=""),
    ], ignore_index=True)
    out["province_name"] = out["province_code"].map(name_map)
    out = out[["level", "code", "name_th", "name_en", "parent_code",
               "province_code", "province_name", "district_code"]]
    for c in ["code", "parent_code", "province_code", "district_code"]:
        out[c] = out[c].fillna("")
    # รหัสมาตรฐาน: จังหวัด 2 หลัก / อำเภอ 4 หลัก / ตำบล 6 หลัก
    expect = {"province": 2, "district": 4, "subdistrict": 6}
    bad = out[out.apply(lambda r: len(r["code"]) != expect[r["level"]], axis=1)]
    if len(bad):
        raise ValueError(f"รหัส geocode ยาวผิดรูปแบบ {len(bad)} แถว (เช่น {bad.iloc[0]['level']}={bad.iloc[0]['code']})")
    counts = out["level"].value_counts()
    assert counts.get("province", 0) == 77, counts
    return out.reset_index(drop=True)


def prepare(input_path: Path) -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(input_path, encoding="utf-8-sig", low_memory=False)
    raw["eid"] = raw["eid"].astype("int64")
    raw["type"] = raw["type"].astype("int64")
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
    # 60 min = the entry program's default for "end time unknown"; keep those out of duration stats
    df["duration_known_min"] = df["duration_min"].where(~df["stop_is_default"] & (df["duration_min"] > 0))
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

    df["type_th"] = df["type"].map(lambda c: TYPE_META[int(c)]["th"])
    df["type_en"] = df["type"].map(lambda c: TYPE_META[int(c)]["en"])
    df["type_slug"] = df["type"].map(lambda c: TYPE_META[int(c)]["slug"])

    df = assign_provinces(df)
    df = add_clusters(df)
    df = df.sort_values(["start", "eid"], kind="mergesort").reset_index(drop=True)

    raw_meta = {
        "input_path": str(input_path.relative_to(ROOT)).replace("\\", "/") if input_path.is_relative_to(ROOT) else str(input_path),
        "source_bytes": input_path.stat().st_size,
        "source_sha256": sha256_of(input_path),
        "raw_rows": raw_rows,
        "exact_duplicate_rows": exact_dup_rows,
        "conflicting_eids": conflict_eids,
        "records": int(len(df)),
    }
    return df, raw_meta


# --------------------------------------------------------------------------
# Aggregates / stats.json
# --------------------------------------------------------------------------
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
        top_hot = g.loc[g["hotspot"] != "", "hotspot"].value_counts()
        types.append({
            "code": int(code), "slug": meta["slug"], "th": meta["th"], "en": meta["en"],
            "records": int(n), "share": round(n / total, 4) if total else 0,
            "median_duration_min": float(g["duration_known_min"].median()) if g["duration_known_min"].notna().any() else None,
            "duration_known_records": int(g["duration_known_min"].notna().sum()),
            "default_stop_records": int(g["stop_is_default"].sum()),
            "update_records": int(g["is_update"].sum()),
            "top_province": top_prov.index[0] if len(top_prov) else None,
            "top_hotspot": top_hot.index[0] if len(top_hot) else None,
        })

    provinces = []
    for en, g in df.groupby("province_en"):
        th, region = (UNKNOWN_TH, UNKNOWN_REGION) if en == UNKNOWN_EN else PROVINCE_META[en]
        top_hot = g.loc[g["hotspot"] != "", "hotspot"].value_counts()
        top_type = g["type"].value_counts()
        provinces.append({
            "en": en, "th": th, "region": region, "slug": UNKNOWN_SLUG if en == UNKNOWN_EN else province_slug(en),
            "records": int(len(g)), "share": round(len(g) / total, 4) if total else 0,
            "top_type_code": int(top_type.index[0]) if len(top_type) else None,
            "top_hotspot": top_hot.index[0] if len(top_hot) else None,
            "first_start": g["start"].min().isoformat() if len(g) else None,
            "last_start": g["start"].max().isoformat() if len(g) else None,
        })
    provinces.sort(key=lambda p: (-p["records"], p["en"]))

    months = []
    for ym, g in df.groupby("month"):
        months.append({"month": ym, "records": int(len(g)),
                       "top_type_code": int(g["type"].value_counts().index[0]),
                       "top_province": str(g.loc[g["province_en"] != UNKNOWN_EN, "province_en"].value_counts().idxmax())})
    months.sort(key=lambda m: m["month"])

    hvc = df["hour"].value_counts().reindex(range(24), fill_value=0)
    wvc = df["weekday_th"].value_counts().reindex(WEEKDAY_TH, fill_value=0)
    dvc = df.groupby("start_date").size().sort_values(ascending=False)

    hotspots = []
    hsub = df[df["hotspot"] != ""]
    # same name in different provinces = different places
    for (name, prov, site), g in hsub.groupby(["hotspot", "province_en", "hotspot_site"]):
        if len(g) < 2:
            continue
        hotspots.append({
            "hotspot": name if site == 1 else f"{name} (จุดที่ {site})", "records": int(len(g)),
            "top_type_code": int(g["type"].value_counts().index[0]),
            "top_province": str(prov),
            "kind": place_kind(name),
        })
    hotspots.sort(key=lambda h: (-h["records"], h["hotspot"], h["top_province"]))
    hotspots = hotspots[:100]

    passability = {k: int(v) for k, v in df.loc[df["type"] == 6, "passability"].value_counts().items()}

    stats = {
        "meta": {
            **raw_meta,
            "generated_on": TODAY,
            "first_start": df["start"].min().isoformat(),
            "last_start": df["start"].max().isoformat(),
            "stop_min": df["stop"].min().isoformat(),
            "stop_max": df["stop"].max().isoformat(),
            "n_types": int(df["type"].nunique()),
            "n_provinces": int(df.loc[df["province_en"] != UNKNOWN_EN, "province_en"].nunique()),
            "n_contributors": int(df["contributor"].nunique()),
            "n_days": int(df["start_date"].nunique()),
            "months": [m["month"] for m in months],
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
            "negative_duration_records": int((df["duration_min"] < 0).sum()),
            "duration_gt_7d_records": int((df["duration_min"] > 7 * 1440).sum()),
            "invalid_geo_records": int((~df["geo_valid"]).sum()),
            "unknown_province_records": int((df["province_en"] == UNKNOWN_EN).sum()),
            "hotspot_empty_records": int((df["hotspot"] == "").sum()),
            "flood_passability": passability,
        },
        "by_type": types,
        "by_province": provinces,
        "by_region": [{"region": r, "records": int((df["region_th"] == r).sum())}
                      for r in df["region_th"].value_counts().index],
        "by_month": months,
        "by_hour": [{"hour": int(h), "records": int(v)} for h, v in hvc.items()],
        "by_weekday": [{"weekday": d, "records": int(v)} for d, v in wvc.items()],
        "top_hotspots": hotspots,
        "top_days": [{"date": d, "records": int(v)} for d, v in dvc.head(20).items()],
        "by_contributor": count_table("contributor"),
    }
    return to_native(stats)


# --------------------------------------------------------------------------
# Wiki page writers
# --------------------------------------------------------------------------
def type_stats_map(stats: dict) -> dict[int, dict]:
    return {t["code"]: t for t in stats["by_type"]}


def province_rows(df: pd.DataFrame) -> list[dict]:
    return []


def write_type_pages(df: pd.DataFrame, stats: dict) -> None:
    total = len(df)
    tstats = type_stats_map(stats)
    hours_all = df["hour"].value_counts()
    for code, meta in sorted(TYPE_META.items()):
        g = df[df["type"] == code]
        n = len(g)
        ts = tstats[code]
        rank = sorted(stats["by_type"], key=lambda t: -t["records"]).index(ts) + 1
        first, last = g["start"].min(), g["start"].max()
        top_prov = g.loc[g["province_en"] != UNKNOWN_EN, "province_en"].value_counts()
        top_hot = g.loc[g["hotspot"] != "", "hotspot"].value_counts()
        top_hour = int(g["hour"].value_counts().idxmax()) if n else 0
        top_wd = g["weekday_th"].value_counts().idxmax() if n else "—"
        top_month = g["month"].value_counts().idxmax() if n else "—"
        unknown_n = int((g["province_en"] == UNKNOWN_EN).sum())

        parts = [
            frontmatter(page_type="incident_type", pillar="datasets", generated=True, code=code, slug=meta["slug"],
                        title_th=meta["th"], title_en=meta["en"], records=n,
                        updated=TODAY, source=stats["meta"]["input_path"]),
            f"# {meta['th']} — {meta['en']} (รหัสประเภท {code})\n",
            f"> **สรุปสั้น:** {meta['desc']} พบ **{fmt(n)}** เหตุการณ์ ({pct(n, total)} ของทั้งหมด) "
            f"เป็นอันดับ **{rank}** ของข้อมูล ระหว่าง {first:%Y-%m-%d} ถึง {last:%Y-%m-%d}\n",
            "## ตัวเลขสำคัญ\n",
            md_table(["ตัวชี้วัด", "ค่า"], [
                ["รหัสประเภท (`type`)", code],
                ["จำนวนรายงาน (หลัง dedupe ด้วย `eid`)", fmt(n)],
                ["สัดส่วนของทั้งหมด", pct(n, total)],
                ["อันดับความถี่", rank],
                ["จังหวัดที่พบบ่อยสุด", f"{province_link(top_prov.index[0], prefix='../')} ({fmt(top_prov.iloc[0])})" if len(top_prov) else "—"],
                ["สถานที่/เส้นทางที่พบบ่อยสุด", f"{hotspot_label(top_hot.index[0])} ({fmt(top_hot.iloc[0])})" if len(top_hot) else "—"],
                ["เดือนที่พบบ่อยสุด", f"{month_link(top_month, prefix='../', label=month_label(top_month))}" if top_month != "—" else "—"],
                ["ชั่วโมงที่พบบ่อยสุด", hour_label(top_hour)],
                ["วันในสัปดาห์ที่พบบ่อยสุด", top_wd],
                ["ค่ากลางระยะเวลา (เฉพาะที่ระบุเวลาสิ้นสุด)", f"{fmt(ts['median_duration_min'])} นาที (จาก {fmt(ts['duration_known_records'])} รายการ)" if ts["median_duration_min"] is not None else "—"],
                ["รายการที่ไม่ระบุเวลาสิ้นสุด (ค่า default 60 นาที)", f"{fmt(ts['default_stop_records'])} ({pct(ts['default_stop_records'], n)})"],
                ["รายการที่เป็นการอัปเดต ('คืบหน้า'/'อัปเดต')", f"{fmt(ts['update_records'])} ({pct(ts['update_records'], n)})"],
                ["จำนวนพื้นที่ไม่ทราบจังหวัด", fmt(unknown_n)],
                ["เหตุการณ์ล่าสุด", f"{last:%Y-%m-%d %H:%M:%S}"],
            ]),
            "\n## แนวโน้มรายเดือน\n",
            md_table(["เดือน", "จำนวน", "สัดส่วนของประเภทนี้", "สัดส่วนในเดือนนั้น"],
                     [[month_link(ym, prefix='../'), fmt(cnt), pct(cnt, n),
                       pct(cnt, int((df["month"] == ym).sum()))]
                      for ym, cnt in g["month"].value_counts().reindex(sorted(df["month"].unique()), fill_value=0).items()]),
            "\n## พื้นที่ที่พบบ่อย (จังหวัด)\n",
            md_table(["จังหวัด", "จำนวน", "สัดส่วนของประเภทนี้"],
                     [[province_link(en, prefix='../'), fmt(cnt), pct(cnt, n)] for en, cnt in top_prov.head(10).items()]) if len(top_prov) else "_ไม่มีข้อมูลจังหวัด_",
            "\n## สถานที่/เส้นทางที่พบบ่อย (hotspot)\n",
            md_table(["อันดับ", "สถานที่/เส้นทาง", "จำนวน", "สัดส่วนของประเภทนี้"],
                     [[i + 1, name, fmt(cnt), pct(cnt, n)] for i, (name, cnt) in enumerate(top_hot.head(12).items())]) if len(top_hot) else "_ไม่มีข้อมูลสถานที่_",
            "\n## ช่วงเวลาที่เกิดเหตุ\n",
            "### ตามชั่วโมงของวัน (0–23)\n",
            md_table(["ชั่วโมง", "จำนวน", "สัดส่วนของประเภทนี้"],
                     [[hour_label(h), fmt(int(g["hour"].value_counts().get(h, 0))),
                       pct(int(g["hour"].value_counts().get(h, 0)), n)] for h in range(24)]),
            "\n### ตามวันในสัปดาห์\n",
            md_table(["วัน", "จำนวน", "สัดส่วนของประเภทนี้"],
                     [[d, fmt(int(g["weekday_th"].value_counts().get(d, 0))),
                       pct(int(g["weekday_th"].value_counts().get(d, 0)), n)] for d in WEEKDAY_TH]),
        ]
        caution = [meta["caution"]]
        if code == 6:
            fp = stats["quality"]["flood_passability"]
            caution.append("สถานะการผ่านได้ในหัวเรื่อง/คำอธิบาย: ผ่านได้ " + fmt(fp.get("ผ่านได้", 0)) + " รายการ, ผ่านไม่ได้ " +
                           fmt(fp.get("ผ่านไม่ได้", 0)) + " รายการ, ไม่ระบุ " + fmt(fp.get("ไม่ระบุ", 0)) + " รายการ (ใช้คอลัมน์ `passability` ได้)")
        parts.append("\n## ข้อควรระวัง\n")
        parts.extend(f"- {c}\n" for c in caution)
        parts.append("\n" + LIMITATIONS_LINK.format(href="../overview.md") + "\n")
        parts.append("\n## วิธีดึงข้อมูล\n")
        parts.append("รันจากโฟลเดอร์รากของโปรเจกต์ (ดู [คู่มือ query](../queries.md)):\n")
        parts.append("```sql\n-- เหตุการณ์ประเภทนี้ล่าสุด 20 รายการ\nSELECT eid, start, province_th, title, hotspot, latitude, longitude\nFROM read_parquet('derived/incidents_clean.parquet')\n"
                     f"WHERE type = {code}\nORDER BY start DESC\nLIMIT 20;\n```\n")
        parts.append("\n## หน้าอื่นที่เกี่ยวข้อง\n")
        parts.append(f"- [ประเภทเหตุการณ์ทั้งหมด](index.md)\n- [ภาพรวมชุดข้อมูล](../overview.md)\n- [นิยามข้อมูลและรหัสประเภท](../schema.md)\n- [จังหวัดทั้งหมด](../provinces/index.md)\n- [แนวโน้มรายเดือน](../months/index.md)\n- [ชุดข้อมูลรายงานเหตุการณ์ 2569](../index.md)\n- [หน้าแรกของวิกิ](../../../index.md)\n")
        if code == 6 and len(g):
            by_m = g.groupby("month").agg(r=("eid", "size"), i=("incident_id", "nunique"))
            parts.append("\n## รายงานเทียบกับเหตุการณ์โดยประมาณ\n")
            parts.append(f"รายงานจุดเดิม (ห่างไม่เกิน {FLOOD_LINK_M} ม. และเวลาเริ่มห่างไม่เกิน {FLOOD_LINK_HOURS} ชม.) "
                         f"นับเป็นเหตุการณ์เดียว: {fmt(len(g))} รายงาน ≈ {fmt(g['incident_id'].nunique())} เหตุการณ์ (ค่าประมาณ)\n")
            parts.append(md_table(["เดือน", "รายงาน", "เหตุการณ์ (ประมาณ)"],
                                  [[month_link(m, "../"), fmt(int(v.r)), fmt(int(v.i))] for m, v in by_m.iterrows()]))
        write_text(DATASET_DIR / "types" / f"{meta['slug']}.md", "\n".join(parts))

    # types/index.md
    rows = []
    for t in sorted(stats["by_type"], key=lambda x: -x["records"]):
        m = TYPE_META[t["code"]]
        rows.append([t["code"], f"[{m['th']}]({m['slug']}.md)", m["en"], fmt(t["records"]),
                     pct(t["records"], total), fmt(t["median_duration_min"]) if t["median_duration_min"] is not None else "—",
                     t["top_province"] or "—", snippet(m["desc"], 80)])
    text = [
        frontmatter(page_type="index", pillar="datasets", generated=True, section="types", updated=TODAY),
        "# ประเภทเหตุการณ์ทั้งหมด (Incident types)\n",
        f"ข้อมูลมีรหัสประเภท (`type`) ทั้งหมด {len(stats['by_type'])} รหัส รวม {fmt(total)} รายงานหลัง dedupe "
        "ชื่อประเภทและคำอธิบายสรุปจากรูปแบบหัวเรื่องในข้อมูล (รหัสทางการดูใน [schema](../schema.md))\n",
        "> หมายเหตุ: รหัสประเภทที่ไม่มีในข้อมูล (เช่น 4, 17) ไม่ปรากฏในชุดข้อมูลนี้\n",
        md_table(["รหัส", "ประเภท", "English", "จำนวน", "สัดส่วน", "ค่ากลางระยะเวลา (นาที, เฉพาะที่ระบุ)", "จังหวัดที่พบบ่อยสุด", "ลักษณะโดยสรุป"], rows),
        "\n- [กลับไปหน้าชุดข้อมูลรายงานเหตุการณ์ 2569](../index.md)\n- [หน้าแรกของวิกิ](../../../index.md)\n",
    ]
    write_text(DATASET_DIR / "types" / "index.md", "\n".join(text))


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
        top_hot = g.loc[g["hotspot"] != "", "hotspot"].value_counts()
        top_month = g["month"].value_counts().idxmax()
        top_hour = int(g["hour"].value_counts().idxmax())
        first, last = g["start"].min(), g["start"].max()
        unknown_n = int((g["province_en"] == UNKNOWN_EN).sum())

        parts = [
            frontmatter(page_type="province", pillar="datasets", generated=True, province_th=th, province_en=en,
                        region_th=region, slug=slug, records=n, updated=TODAY, source=stats["meta"]["input_path"]),
            f"# {th} — {en}" + (f" ({region})" if region != UNKNOWN_REGION else "") + "\n",
            f"> **สรุปสั้น:** พบเหตุการณ์ **{fmt(n)}** รายการ ({pct(n, total)} ของทั้งหมด) "
            + (f"อันดับ **{rank}** ของประเทศ " if en != UNKNOWN_EN else "เป็นกลุ่มที่ระบุจังหวัดไม่ได้ ")
            + f"ข้อมูลตั้งแต่ {first:%Y-%m-%d} ถึง {last:%Y-%m-%d}\n",
            "## ตัวเลขสำคัญ\n",
            md_table(["ตัวชี้วัด", "ค่า"], [
                ["จำนวนเหตุการณ์", fmt(n)],
                ["สัดส่วนทั่วประเทศ", pct(n, total)],
                ["อันดับ", rank if en != UNKNOWN_EN else "—"],
                ["ภูมิภาค", region],
                ["ประเภทที่พบบ่อยสุด", f"{type_link(int(top_type.index[0]), prefix='../')} ({fmt(int(top_type.iloc[0]))}, {pct(int(top_type.iloc[0]), n)})" if len(top_type) else "—"],
                ["สถานที่/เส้นทางที่พบบ่อยสุด", f"{hotspot_label(top_hot.index[0])} ({fmt(int(top_hot.iloc[0]))})" if len(top_hot) else "—"],
                ["เดือนที่พบบ่อยสุด", month_link(top_month, prefix='../', label=month_label(top_month))],
                ["ชั่วโมงที่พบบ่อยสุด", hour_label(top_hour)],
                ["เหตุการณ์แรก–ล่าสุด", f"{first:%Y-%m-%d %H:%M} ถึง {last:%Y-%m-%d %H:%M}"],
            ]),
            "\n## สัดส่วนตามประเภทเหตุการณ์\n",
            md_table(["รหัส", "ประเภท", "จำนวน", "สัดส่วนในพื้นที่นี้"],
                     [[int(code), type_link(int(code), prefix='../'), fmt(int(cnt)), pct(int(cnt), n)]
                      for code, cnt in top_type.items()]),
            "\n## แนวโน้มรายเดือน\n",
            md_table(["เดือน", "จำนวน", "สัดส่วนในพื้นที่นี้"],
                     [[month_link(ym, prefix='../'), fmt(int(g["month"].value_counts().get(ym, 0))),
                       pct(int(g["month"].value_counts().get(ym, 0)), n)] for ym in all_months]),
            "\n## สถานที่/เส้นทางที่พบบ่อย (hotspot)\n",
            md_table(["อันดับ", "สถานที่/เส้นทาง", "จำนวน", "สัดส่วนในพื้นที่นี้"],
                     [[i + 1, name, fmt(int(cnt)), pct(int(cnt), n)] for i, (name, cnt) in enumerate(top_hot.head(10).items())]) if len(top_hot) else "_ไม่มีข้อมูลสถานที่_",
        ]
        parts.append("\n## ข้อควรระวัง\n"
                     + ("- จังหวัดนี้เป็นกลุ่มที่จับคู่พิกัดกับขอบเขตจังหวัดไม่ได้และไม่พบชื่อจังหวัดในข้อความ จึงอาจกระจายอยู่หลายพื้นที่\n" if en == UNKNOWN_EN else "")
                     + "- การจับคู่จังหวัดใช้พิกัด (spatial join) กับขอบเขตจังหวัดแบบ simplified; จุดชายฝั่ง/ชายแดนอาจคลาดเคลื่อนเล็กน้อย\n\n"
                     + LIMITATIONS_LINK.format(href="../overview.md") + "\n")
        parts.append("\n## วิธีดึงข้อมูล\n")
        if en == UNKNOWN_EN:
            cond = "province_en = 'Unknown'"
        else:
            cond = f"province_en = '{en}'"
        parts.append("```sql\nSELECT eid, start, type_th, title, hotspot, latitude, longitude\nFROM read_parquet('derived/incidents_clean.parquet')\n"
                     f"WHERE {cond}\nORDER BY start DESC\nLIMIT 20;\n```\n")
        parts.append("\n## หน้าอื่นที่เกี่ยวข้อง\n")
        parts.append("- [จังหวัดทั้งหมด](index.md)\n- [ประเภทเหตุการณ์ทั้งหมด](../types/index.md)\n- [แนวโน้มรายเดือน](../months/index.md)\n- [ภาพรวมชุดข้อมูล](../overview.md)\n- [ชุดข้อมูลรายงานเหตุการณ์ 2569](../index.md)\n- [หน้าแรกของวิกิ](../../../index.md)\n")
        write_text(DATASET_DIR / "provinces" / f"{slug}.md", "\n".join(parts))

    # provinces/index.md
    p_by_region: dict[str, list[dict]] = {}
    for p in stats["by_province"]:
        p_by_region.setdefault(p["region"], []).append(p)
    text = [
        frontmatter(page_type="index", pillar="datasets", generated=True, section="provinces", updated=TODAY),
        "# จังหวัดทั้งหมด (Provinces)\n",
        f"พบข้อมูลครอบคลุม {stats['meta']['n_provinces']} จังหวัดจาก 77 จังหวัด และมีอีก {fmt(stats['quality']['unknown_province_records'])} รายการที่ระบุจังหวัดไม่ได้ "
        f"(รวม {fmt(total)} รายการหลัง dedupe) การกำหนดจังหวัดใช้พิกัดของเหตุการณ์จับคู่กับขอบเขตจังหวัด (GeoJSON แบบ simplified) "
        "โดยถ้าจุดอยู่นอกขอบเขตจะใช้จังหวัดที่ใกล้ที่สุดภายใน 3 กม. แล้วจึงค้นหาชื่อจังหวัดในข้อความ\n",
    ]
    for region in REGION_ORDER:
        items = p_by_region.get(region)
        if not items:
            continue
        text.append(f"\n## {region} ({sum(i['records'] for i in items):,} รายการ)\n")
        text.append(md_table(["จังหวัด", "English", "จำนวน", "สัดส่วน", "ประเภทที่พบบ่อยสุด"],
                             [[f"[{p['th']}]({p['slug']}.md)", p["en"], fmt(p["records"]), pct(p["records"], total),
                               type_link(p["top_type_code"], prefix='../') if p["top_type_code"] else "—"] for p in items]))
    text.append("\n- [กลับไปหน้าชุดข้อมูลรายงานเหตุการณ์ 2569](../index.md)\n- [หน้าแรกของวิกิ](../../../index.md)\n")
    write_text(DATASET_DIR / "provinces" / "index.md", "\n".join(text))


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
            delta = f"{(n - prev_n) / prev_n * 100:+.1f}% ({n - prev_n:+,} รายการ)"
        elif prev_n is not None:
            delta = "— (เดือนก่อนไม่มีข้อมูล)"
        else:
            delta = "— (เดือนแรกของข้อมูล)"
        top_type = g["type"].value_counts()
        top_prov = g.loc[g["province_en"] != UNKNOWN_EN, "province_en"].value_counts()
        top_hot = g.loc[g["hotspot"] != "", "hotspot"].value_counts()
        day_counts = g.groupby("start_date").size()
        peak_day, peak_n = day_counts.idxmax(), int(day_counts.max())
        top_hour = int(g["hour"].value_counts().idxmax())
        unk_prov = int((g["province_en"] == UNKNOWN_EN).sum())

        parts = [
            frontmatter(page_type="month", pillar="datasets", generated=True, month=ym, month_th=month_short(ym),
                        records=n, updated=TODAY, source=stats["meta"]["input_path"]),
            f"# {month_label(ym)}\n",
            f"> **สรุปสั้น:** มีเหตุการณ์ **{fmt(n)}** รายการ ({pct(n, total)} ของทั้งหมด) เป็นอันดับ **{rankings[ym]}** ของเดือนทั้งหมด "
            f"เทียบเดือนก่อนหน้า: {delta} ประเภทที่พบบ่อยสุดคือ {type_link(int(top_type.index[0]), prefix='../')} "
            f"({pct(int(top_type.iloc[0]), n)}) และวันที่พบมากที่สุดคือ {peak_day} ({fmt(peak_n)} รายการ)\n",
            "## ตัวเลขสำคัญ\n",
            md_table(["ตัวชี้วัด", "ค่า"], [
                ["จำนวนเหตุการณ์", fmt(n)],
                ["สัดส่วนของทั้งปี (11 เดือน)", pct(n, total)],
                ["อันดับของเดือน", rankings[ym]],
                ["เทียบเดือนก่อนหน้า", delta],
                ["ประเภทที่พบบ่อยสุด", f"{type_link(int(top_type.index[0]), prefix='../')} ({fmt(int(top_type.iloc[0]))}, {pct(int(top_type.iloc[0]), n)})"],
                ["จังหวัดที่พบบ่อยสุด", f"{province_link(top_prov.index[0], prefix='../')} ({fmt(int(top_prov.iloc[0]))})" if len(top_prov) else "—"],
                ["วันที่พบบ่อยสุด", f"{peak_day} ({fmt(peak_n)} รายการ)"],
                ["จำนวนวันที่มีเหตุการณ์", f"{len(day_counts)} วัน"],
                ["ชั่วโมงที่พบบ่อยสุด", hour_label(top_hour)],
                ["จำนวนรายการที่ไม่ทราบจังหวัด", fmt(unk_prov)],
            ]),
            "\n## ประเภทเหตุการณ์ในเดือนนี้\n",
            md_table(["รหัส", "ประเภท", "จำนวน", "สัดส่วนในเดือนนี้"],
                     [[int(code), type_link(int(code), prefix='../'), fmt(int(cnt)), pct(int(cnt), n)]
                      for code, cnt in top_type.items()]),
            "\n## จังหวัดที่พบบ่อย (10 อันดับ)\n",
            md_table(["อันดับ", "จังหวัด", "จำนวน", "สัดส่วนในเดือนนี้"],
                     [[i + 1, province_link(en, prefix='../'), fmt(int(cnt)), pct(int(cnt), n)]
                      for i, (en, cnt) in enumerate(top_prov.head(10).items())]) if len(top_prov) else "_ไม่มีข้อมูลจังหวัด_",
            "\n## สถานที่/เส้นทางที่พบบ่อย (10 อันดับ)\n",
            md_table(["อันดับ", "สถานที่/เส้นทาง", "จำนวน"],
                     [[i + 1, name, fmt(int(cnt))] for i, (name, cnt) in enumerate(top_hot.head(10).items())]) if len(top_hot) else "_ไม่มีข้อมูลสถานที่_",
            "\n## วันที่พบเหตุการณ์มากที่สุด (5 อันดับ)\n",
            md_table(["วันที่", "จำนวน", "ประเภทเด่น"],
                     [[d, fmt(int(c)), type_link(int(g.loc[g["start_date"] == d, "type"].value_counts().index[0]), prefix='../')]
                      for d, c in day_counts.sort_values(ascending=False).head(5).items()]),
        ]
        parts.append("\n## ข้อควรระวัง\n"
                     + LIMITATIONS_LINK.format(href="../overview.md") + "\n")
        parts.append("\n## วิธีดึงข้อมูล\n")
        parts.append("```sql\nSELECT eid, start, type_th, province_th, title, hotspot\nFROM read_parquet('derived/incidents_clean.parquet')\n"
                     f"WHERE month = '{ym}'\nORDER BY start\nLIMIT 50;\n```\n")
        parts.append("\n## หน้าอื่นที่เกี่ยวข้อง\n")
        parts.append("- [แนวโน้มรายเดือนทั้งหมด](index.md)\n- [ประเภทเหตุการณ์ทั้งหมด](../types/index.md)\n- [จังหวัดทั้งหมด](../provinces/index.md)\n- [ภาพรวมชุดข้อมูล](../overview.md)\n- [ชุดข้อมูลรายงานเหตุการณ์ 2569](../index.md)\n- [หน้าแรกของวิกิ](../../../index.md)\n")
        write_text(DATASET_DIR / "months" / f"{ym}.md", "\n".join(parts))

    # months/index.md
    rows = []
    for ym in months:
        n = int(month_totals[ym])
        idx = months.index(ym)
        prev = int(month_totals[months[idx - 1]]) if idx > 0 else None
        delta = f"{(n - prev) / prev * 100:+.1f}%" if prev else "—"
        mstats = next(m for m in stats["by_month"] if m["month"] == ym)
        rows.append([f"[{month_label(ym)}]({ym}.md)", fmt(n), pct(n, total), delta,
                     type_link(mstats["top_type_code"], prefix='../'), province_link(mstats["top_province"], prefix='../') if mstats["top_province"] != UNKNOWN_EN else "—"])
    text = [
        frontmatter(page_type="index", pillar="datasets", generated=True, section="months", updated=TODAY),
        "# แนวโน้มรายเดือน (Months)\n",
        f"ข้อมูลครอบคลุม {len(months)} เดือน ({months[0]} ถึง {months[-1]}) รวม {fmt(total)} รายงานหลัง dedupe\n",
        md_table(["เดือน", "จำนวน", "สัดส่วน", "เปลี่ยนแปลงจากเดือนก่อน", "ประเภทสูงสุด", "จังหวัดสูงสุด"], rows),
        "\n- [กลับไปหน้าชุดข้อมูลรายงานเหตุการณ์ 2569](../index.md)\n- [หน้าแรกของวิกิ](../../../index.md)\n",
    ]
    write_text(DATASET_DIR / "months" / "index.md", "\n".join(text))


def write_hotspots_page(stats: dict) -> None:
    total = stats["meta"]["records"]
    rows = []
    for i, h in enumerate(stats["top_hotspots"][:60]):
        rows.append([i + 1, h["hotspot"], h["kind"], fmt(h["records"]), pct(h["records"], total),
                     type_link(h["top_type_code"]), province_link(h["top_province"])])
    text = [
        frontmatter(page_type="hotspots", pillar="datasets", generated=True, records=total, updated=TODAY, source="derived/stats.json"),
        "# สถานที่/เส้นทางที่พบบ่อยที่สุด (Hotspots)\n",
        "> **สรุปสั้น:** ตารางนี้จัดอันดับสถานที่/เส้นทางจากส่วนที่เหลือของหัวเรื่องหลังตัดคำนำหน้าประเภทเหตุการณ์ (เช่น 'อุบัติเหตุ', 'รถเสีย', 'น้ำท่วม') "
        "และปรับให้เป็นมาตรฐาน (ตัดทิศทาง ขาเข้า/ขาออก, ตัดวงเล็บชื่อถนนอื่น, ยุบเลขทางหลวง)\n",
        f"- คำนวณจาก {fmt(total)} รายงานหลัง dedupe; รายการที่ไม่มีชื่อสถานที่ในหัวเรื่อง ({fmt(stats['quality']['hotspot_empty_records'])} รายการ) ไม่ถูกนับ\n"
        "- เป็นการนับ *จำนวนรายการที่รายงาน* ไม่ใช่จำนวนเหตุการณ์ไม่ซ้ำกันทางกายภาพ และสะท้อนความครอบคลุมของผู้รายงาน\n"
        "- " + LIMITATIONS_LINK.format(href="overview.md") + "\n",
        md_table(["อันดับ", "สถานที่/เส้นทาง", "ลักษณะ", "จำนวน", "สัดส่วน", "ประเภทเด่น", "จังหวัด"], rows),
        "\n- [ภาพรวมชุดข้อมูล](overview.md)\n- [ประเภทเหตุการณ์ทั้งหมด](types/index.md)\n- [จังหวัดทั้งหมด](provinces/index.md)\n- [ชุดข้อมูลรายงานเหตุการณ์ 2569](index.md)\n- [หน้าแรกของวิกิ](../../index.md)\n",
    ]
    write_text(DATASET_DIR / "hotspots.md", "\n".join(text))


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

    parts = [
        frontmatter(page_type="overview", pillar="datasets", generated=True, updated=TODAY, source=meta["input_path"],
                    records=total, start=meta["first_start"], end=meta["last_start"]),
        "# ภาพรวมชุดข้อมูลรายงานเหตุการณ์จราจร iTIC ปี 2569 (ม.ค.–พ.ย. 2026)\n",
        f"> **สรุปสั้น:** ชุดข้อมูลมี **{fmt(total)}** รายงานไม่ซ้ำ (`eid`) จากรายงานดิบ {fmt(meta['raw_rows'])} แถว "
        f"ครอบคลุม {meta['first_start'][:10]} ถึง {meta['last_start'][:10]} รวม {meta['n_days']} วัน, "
        f"{meta['n_types']} ประเภทเหตุการณ์, {meta['n_provinces']} จังหวัด และ {meta['n_contributors']} ผู้รายงาน\n",
        f"เหตุการณ์ประเภทที่พบบ่อยที่สุดคือ **{type_link(top_type['code'], label=type_label(top_type['code']))}** ({fmt(top_type['records'])} รายการ, {pct(top_type['records'], total)}) "
        f"รองลงมาคือ {type_link(top_type_sorted[1]['code'])} ({pct(top_type_sorted[1]['records'], total)}) และ {type_link(top_type_sorted[2]['code'])} ({pct(top_type_sorted[2]['records'], total)}) "
        f"กรุงเทพมหานครมีสัดส่วน {pct(bangkok, total)} ของทั้งหมด และเดือนที่พบมากที่สุดคือ {month_link(peak_month['month'], label=month_label(peak_month['month']))} ({fmt(peak_month['records'])} รายการ)\n",
        "## ข้อมูลชุดนี้คืออะไร\n",
        "เป็นบันทึกรายงานเหตุการณ์ด้านการจราจรและเหตุการณ์ที่เกี่ยวข้อง (อุบัติเหตุ รถเสีย น้ำท่วม ฝนตก เพลิงไหม้ งานก่อสร้าง ประกาศ ฯลฯ) "
        "จากระบบ iTIC โดยรายงานมาจากหลายช่องทาง (เจ้าหน้าที่ หน่วยงาน อาสาสมัคร และประชาชน) แต่ละแถวคือรายงานหนึ่งครั้ง/หนึ่งการอัปเดต "
        "ไม่ใช่หนึ่งเหตุการณ์เชิงกายภาพเสมอไป รายละเอียดฟิลด์ดูที่ [Schema / นิยามข้อมูล](schema.md) และข้อจำกัดดูที่หัวข้อ \"คุณภาพข้อมูลและข้อควรระวัง\" ด้านล่าง\n",
        "## ตัวเลขสำคัญ\n",
        md_table(["ตัวชี้วัด", "ค่า"], [
            ["รายงานดิบในไฟล์ CSV", fmt(meta["raw_rows"]) + " แถว"],
            ["แถวซ้ำทุกคอลัมน์ (exact duplicates)", fmt(meta["exact_duplicate_rows"])],
            ["eid ที่มีข้อมูลขัดแย้งกัน (เลือกแถวที่ข้อมูลครบที่สุด)", fmt(meta["conflicting_eids"])],
            ["รายงานไม่ซ้ำ (`eid`) หลัง dedupe", fmt(total)],
            ["ช่วงวันที่เริ่มเหตุการณ์ (`start`)", f"{meta['first_start']} ถึง {meta['last_start']}"],
            ["จำนวนวันที่มีข้อมูล", fmt(meta["n_days"]) + " วัน"],
            ["จำนวนประเภทเหตุการณ์ (`type`)", meta["n_types"]],
            ["จำนวนจังหวัดที่พบ", f"{meta['n_provinces']} / 77 (+ ไม่ทราบพื้นที่ {fmt(q['unknown_province_records'])} รายการ)"],
            ["จำนวนผู้รายงาน (`contributor`)", meta["n_contributors"]],
            ["วันที่พบมากที่สุด", f"{peak_day['date']} ({fmt(peak_day['records'])} รายการ)"],
            ["ชั่วโมงที่พบบ่อยสุด", hour_label(int(top_hours.index[0])) + f" ({fmt(int(top_hours.iloc[0]))} รายการ)"],
            ["วันในสัปดาห์ที่พบบ่อยสุด", max(wd, key=wd.get)],
            ["รายการที่ `stop` เป็นค่าเริ่มต้น 60 นาที", f"{fmt(q['default_stop_records'])} ({pct(q['default_stop_records'], total)})"],
            ["รายการที่เป็นการอัปเดต ('คืบหน้า'/'อัปเดต')", f"{fmt(q['update_records'])} ({pct(q['update_records'], total)})"],
        ]),
        "\n## องค์ประกอบตามประเภทเหตุการณ์\n",
        md_table(["รหัส", "ประเภท", "จำนวน", "สัดส่วน", "ค่ากลางระยะเวลา (นาที, เฉพาะที่ระบุ)", "จังหวัดที่พบบ่อยสุด"],
                 [[t["code"], type_link(t["code"]), fmt(t["records"]), pct(t["records"], total),
                   fmt(t["median_duration_min"]) if t["median_duration_min"] is not None else "—",
                   province_link(t["top_province"]) if t["top_province"] else "—"] for t in top_type_sorted]),
        "\n## การกระจายตามภูมิภาคและจังหวัด\n",
        md_table(["ภูมิภาค", "จำนวน", "สัดส่วน"],
                 [[r, fmt(region_counts.get(r, 0)), pct(region_counts.get(r, 0), total)] for r in REGION_ORDER if r in region_counts]),
        "\n**15 จังหวัดที่พบบ่อยที่สุด** (ดูทั้งหมดที่ [จังหวัดทั้งหมด](provinces/index.md))\n",
        md_table(["อันดับ", "จังหวัด", "ภูมิภาค", "จำนวน", "สัดส่วน", "ประเภทเด่น"],
                 [[i + 1, province_link(p["en"]), p["region"], fmt(p["records"]), pct(p["records"], total),
                   type_link(p["top_type_code"]) if p["top_type_code"] else "—"] for i, p in enumerate(top_prov)]),
        "\n## แนวโน้มรายเดือน\n",
        md_table(["เดือน", "จำนวน", "สัดส่วน", "ประเภทสูงสุด", "จังหวัดสูงสุด"],
                 [[month_link(m["month"], label=month_label(m["month"])), fmt(m["records"]), pct(m["records"], total),
                   type_link(m["top_type_code"]), province_link(m["top_province"]) if m["top_province"] != UNKNOWN_EN else "—"] for m in stats["by_month"]]),
        f"\nเดือนที่มีรายงานมากที่สุดคือ {month_link(peak_month['month'])} และน้อยที่สุดคือ {month_link(low_month['month'])} "
        f"(รายละเอียดรายเดือนดูที่ [แนวโน้มรายเดือน](months/index.md))\n",
        "\n## รูปแบบเวลา\n",
        "**ชั่วโมงเริ่มเหตุการณ์ที่พบบ่อย 5 อันดับแรก**\n",
        md_table(["อันดับ", "ชั่วโมง", "จำนวน", "สัดส่วน"],
                 [[i + 1, hour_label(int(h)), fmt(int(c)), pct(int(c), total)] for i, (h, c) in enumerate(top_hours.items())]),
        "\n**วันในสัปดาห์**\n",
        md_table(["วัน", "จำนวน", "สัดส่วน"], [[d, fmt(wd[d]), pct(wd[d], total)] for d in WEEKDAY_TH]),
        "\n## สถานที่/เส้นทางที่พบบ่อยที่สุด (hotspots)\n",
        md_table(["อันดับ", "สถานที่/เส้นทาง", "จำนวน", "สัดส่วน", "ประเภทเด่น", "จังหวัดเด่น"],
                 [[i + 1, h["hotspot"], fmt(h["records"]), pct(h["records"], total),
                   type_link(h["top_type_code"]), province_link(h["top_province"])] for i, h in enumerate(stats["top_hotspots"][:15])]),
        "\nดู 60 อันดับแรกได้ที่ [สถานที่/เส้นทางที่พบบ่อย](hotspots.md) (หมายเหตุ: นับจากคำในหัวเรื่อง ไม่ใช่จำนวนเหตุการณ์ไม่ซ้ำเชิงกายภาพ)\n",
        "\n## วันที่พบเหตุการณ์มากที่สุด (10 อันดับ)\n",
        md_table(["อันดับ", "วันที่", "จำนวน", "ประเภทเด่น"],
                 [[i + 1, d["date"], fmt(d["records"]),
                   type_link(int(df.loc[df["start_date"] == d["date"], "type"].value_counts().index[0]))]
                  for i, d in enumerate(stats["top_days"][:10])]),
        "\n## ผู้รายงาน (contributor)\n",
        "ผู้รายงานคือบัญชีที่ส่งข้อมูลเข้า iTIC ความครอบคลุมของข้อมูลจึงขึ้นกับพื้นที่และเวลาที่แต่ละบัญชีทำงาน "
        "ไม่ใช่การสุ่มตัวอย่างทั่วประเทศ\n",
        md_table(["อันดับ", "ผู้รายงาน", "จำนวน", "สัดส่วน"],
                 [[i + 1, mask_contributor(c["value"]), fmt(c["records"]), pct(c["records"], total)] for i, c in enumerate(stats["by_contributor"][:10])]),
        "\n> หมายเหตุ: อีเมลของผู้รายงานถูกปิดบางส่วน (mask) ในหน้านี้เพื่อความเป็นส่วนตัว — ค่าเต็มอยู่ในข้อมูลต้นทาง/`derived/stats.json` ซึ่งไม่เผยแพร่สาธารณะ\n",
        "\n## คุณภาพข้อมูลและข้อควรระวัง\n",
        f"- **แถวซ้ำ:** มีแถวซ้ำทุกคอลัมน์ {fmt(meta['exact_duplicate_rows'])} แถว (ลบออกแล้ว) และมี `eid` ที่ข้อมูลต่างกัน {fmt(meta['conflicting_eids'])} รหัส (เก็บแถวที่ข้อมูลครบที่สุด) เหลือ {fmt(total)} แถว\n"
        f"- **`stop` ไม่ใช่เวลาสิ้นสุดจริง:** {fmt(q['default_stop_records'])} รายการ ({pct(q['default_stop_records'], total)}) มีระยะเวลา 60 นาทีพอดี ซึ่งเป็นค่า default ของโปรแกรมกรอกข้อมูลเมื่อไม่ทราบเวลาสิ้นสุด สถิติระยะเวลาจึงใช้เฉพาะรายการอื่น (`duration_known_min`) ซึ่งอาจไม่เป็นตัวแทนของทุกเหตุการณ์\n"
        f"- **รายงานอัปเดต:** {fmt(q['update_records'])} รายการ ({pct(q['update_records'], total)}) เป็นรายงานติดตาม ('คืบหน้า'/'อัปเดต') ของเหตุเดิม ทำให้เหตุการณ์เดียวปรากฏหลายแถว\n"
        f"- **พิกัด:** {fmt(q['invalid_geo_records'])} รายการ มีพิกัดอยู่นอกประเทศไทย/เป็น 0,0 → ระบุจังหวัดไม่ได้ {fmt(q['unknown_province_records'])} รายการ (ใช้ spatial join แบบ simplified จึงอาจคลาดเคลื่อนใกล้ชายฝั่ง/ชายแดน)\n"
        f"- **ข้อความภาษาอังกฤษ:** `title_en` หายไป {fmt(q['missing_title_en'])} รายการ และ `description_en` หายไป {fmt(q['missing_description_en'])} รายการ (ข้อมูลไทยครบกว่า)\n"
        f"- **ระยะเวลาผิดปกติ:** duration ติดลบ {fmt(q['negative_duration_records'])} รายการ, ยาวกว่า 7 วัน {fmt(q['duration_gt_7d_records'])} รายการ (ส่วนใหญ่เป็นน้ำท่วม/แผนงานล่วงหน้า/ข้อมูลค้าง)\n"
        "- **อคติของผู้รายงาน:** เช่น RVP และ DOH Admin ส่งข้อมูลเฉพาะบางพื้นที่/บางประเภท; ตัวเลขจึงบอก 'จำนวนรายงาน' ไม่ใช่ความถี่ที่แท้จริงของเหตุการณ์\n"
        "- **ช่วงเวลา:** ข้อมูลเริ่ม 2026-01-01 ถึง 2026-11-30 (ยังไม่ครบปี 2026)\n"
        "- **รหัสประเภท:** ชื่อในวิกิอนุมานจากหัวเรื่อง รหัสทางการอยู่ในตารางท้ายหน้า schema\n",
        "\n## วิธีเริ่มใช้งาน\n",
        "- อยากรู้ความหมายของแต่ละคอลัมน์/รหัสประเภท → [Schema / นิยามข้อมูล](schema.md)\n"
        "- อยากดึงข้อมูลเอง (SQL/Python) → [คู่มือ Query](queries.md)\n"
        "- อยากได้สรุปรายประเภท/จังหวัด/เดือน → [ประเภทเหตุการณ์ทั้งหมด](types/index.md), [จังหวัดทั้งหมด](provinces/index.md), [แนวโน้มรายเดือน](months/index.md)\n"
        "- อยากดูชุดข้อมูลอื่น/ภาพรวมวิกิ → [ชุดข้อมูลและผลวิเคราะห์](../index.md), [หน้าแรกของวิกิ](../../index.md)\n",
        "## หน้าอื่นที่เกี่ยวข้อง\n",
        "- [ชุดข้อมูลรายงานเหตุการณ์ 2569](index.md) — สารบัญชุดข้อมูล\n- [สถานที่/เส้นทางที่พบบ่อย](hotspots.md) — 60 อันดับ\n- [ชุดข้อมูลทั้งหมด](../index.md) | [หน้าแรกของวิกิ](../../index.md)\n",
    ]
    write_text(DATASET_DIR / "overview.md", "\n".join(parts))


def write_schema_page(stats: dict, geocodes: pd.DataFrame) -> None:
    total = stats["meta"]["records"]
    gc = stats["meta"]["geocodes"]
    trows = []
    for code, m in sorted(TYPE_META.items()):
        t = next(x for x in stats["by_type"] if x["code"] == code)
        trows.append([code, f"[{m['th']}](types/{m['slug']}.md)", m["en"], fmt(t["records"]), pct(t["records"], total)])
    th_to_en = {v[0]: k for k, v in PROVINCE_META.items()}
    rec_by_th = {p["th"]: p for p in stats["by_province"]}
    prows = []
    for _, r in geocodes[geocodes["level"] == "province"].sort_values("code").iterrows():
        en = th_to_en[r["name_th"]]
        rec = rec_by_th.get(r["name_th"], {}).get("records")
        prows.append([
            f"`{r['code']}`",
            province_link(en),
            r["name_en"],
            PROVINCE_META[en][1],
            fmt(rec) if rec is not None else "—",
        ])
    text = [
        frontmatter(page_type="schema", pillar="datasets", generated=True, updated=TODAY),
        "# Schema — โครงสร้างข้อมูลและนิยาม\n",
        "> **สรุปสั้น:** ไฟล์ต้นทาง `data/incidents/event2026.csv` เป็น CSV (UTF-8 with BOM) 11 คอลัมน์; "
        "ไฟล์ที่ทำความสะอาดแล้ว `derived/incidents_clean.parquet` เพิ่มคอลัมน์ที่คำนวณไว้ (จังหวัด ภูมิภาค เวลา hotspot ฯลฯ)\n",
        "## 1) ฟิลด์ในไฟล์ต้นทาง (`event2026.csv`)\n",
        md_table(["คอลัมน์", "ชนิด", "ความหมาย", "หมายเหตุ"], [
            ["`eid`", "integer", "รหัสเหตุการณ์/รายงาน", "ไม่ซ้ำทุกแถวโดยสมบูรณ์ — มีแถวซ้ำและ eid ซ้ำ (ดู overview)"],
            ["`title`", "string (ไทย)", "หัวเรื่องสั้นของเหตุการณ์", "มักขึ้นต้นด้วยประเภท เช่น 'อุบัติเหตุ ...', 'น้ำท่วม ...'"],
            ["`title_en`", "string (อังกฤษ)", "หัวเรื่องภาษาอังกฤษ", f"หายไป {fmt(stats['quality']['missing_title_en'])} รายการ"],
            ["`description`", "string (ไทย)", "รายละเอียดเหตุการณ์ (หลายบรรทัดได้)", f"หายไป {fmt(stats['quality']['missing_description'])} รายการ"],
            ["`description_en`", "string (อังกฤษ)", "รายละเอียดภาษาอังกฤษ", f"หายไป {fmt(stats['quality']['missing_description_en'])} รายการ"],
            ["`latitude`", "float", "ละติจูด (WGS84)", "มี 0,0 และค่านอกประเทศไทยบางรายการ"],
            ["`longitude`", "float", "ลองจิจูด (WGS84)", ""],
            ["`type`", "integer", "รหัสประเภทเหตุการณ์ (1–20 เฉพาะที่มีในข้อมูล)", "ดูตารางรหัสด้านล่าง"],
            ["`start`", "datetime `YYYY-MM-DD HH:MM:SS`", "วันเวลาที่เริ่ม/รายงานเหตุการณ์", "ใช้เป็นแกนเวลาหลัก"],
            ["`stop`", "datetime", "วันเวลาที่ระบบปิดรายการ (ไม่ใช่เวลาสิ้นสุดจริงเสมอไป)", "ส่วนใหญ่ = start + 60 นาที (ค่าเริ่มต้นระบบ)"],
            ["`contributor`", "string", "บัญชีผู้ส่งรายงาน", "มีทั้งบัญชีเจ้าหน้าที่ หน่วยงาน และประชาชน"],
        ]),
        "\n## 2) คอลัมน์ที่เพิ่มใน `derived/incidents_clean.parquet`\n",
        "หนึ่งแถวต่อหนึ่ง `eid` (dedupe: เก็บแถวที่มีข้อมูลครบที่สุดถ้าซ้ำ) เรียงตาม `start`\n",
        md_table(["คอลัมน์", "ชนิด", "ที่มา/นิยาม"], [
            ["คอลัมน์ต้นทางทั้งหมด 11 ตัว", "—", "คงค่าเดิม (ยกเว้น `start`/`stop` เป็น timestamp)"],
            ["`type_th`, `type_en`, `type_slug`", "string", "ชื่อประเภทไทย/อังกฤษ/สลักจากรหัส `type` (ดูตารางรหัส)"],
            ["`duration_min`", "float", "`(stop - start)` เป็นนาที; ระวังค่าเริ่มต้น 60 นาที"],
            ["`duration_known_min`", "float", "ระยะเวลาเฉพาะรายการที่ระบุเวลาสิ้นสุด; ว่าง = ไม่ทราบ"],
            ["`stop_is_default`", "boolean", "true เมื่อ `duration_min == 60` (น่าสงสัยว่าเป็นค่าเริ่มต้นระบบ)"],
            ["`is_update`", "boolean", "true เมื่อหัวเรื่องมีคำว่า 'คืบหน้า' / 'อัพเดท' / 'อัปเดต'"],
            ["`passability`", "string", "เฉพาะ `type = 6` (น้ำท่วม): 'ผ่านได้' | 'ผ่านไม่ได้' | 'ไม่ระบุ'; ประเภทอื่นเป็นค่าว่าง"],
            ["`geo_valid`", "boolean", "true เมื่อพิกัดอยู่ในกรอบประเทศไทย (lat 5.5–20.5, lon 97–106)"],
            ["`province_en`, `province_th`, `province_slug`, `region_th`", "string", "จังหวัด/ภูมิภาคจาก spatial join กับ GeoJSON (within → nearest ≤ 3 กม. → ค้นชื่อจังหวัดในข้อความ); ถ้าไม่ได้ = 'Unknown'/'ไม่ทราบพื้นที่'"],
            ["`start_date`", "string `YYYY-MM-DD`", "วันที่ของ `start`"],
            ["`month`", "string `YYYY-MM`", "เดือนของ `start` (สำหรับ group by)"],
            ["`hour`", "integer 0–23", "ชั่วโมงของ `start`"],
            ["`weekday_num`, `weekday_th`", "integer 0–6 (จันทร์=0), string", "วันในสัปดาห์ของ `start`"],
            ["`title_place`", "string", "ข้อความสถานที่ที่ตัดคำนำหน้าประเภทออกจาก `title`"],
            ["`hotspot`", "string", "`title_place` ที่ปรับมาตรฐาน: ตัดขาเข้า/ขาออก, ตัดวงเล็บชื่ออื่น, ยุบเลขทางหลวงเป็น 'ทางหลวง N'; ค่าว่าง = ไม่ระบุสถานที่"],
        ]),
        "\n## 3) รหัสประเภทเหตุการณ์ (`type`)\n",
        "ชื่อประเภทในวิกิอนุมานจากคำนำหน้าหัวเรื่อง ส่วนรหัสทางการ 1–15 ดูตารางด้านล่าง (16, 18, 19, 20 ไม่อยู่ในไฟล์รหัส) — ตรวจสอบตัวอย่างได้ในหน้าแต่ละประเภท\n",
        md_table(["รหัส", "ประเภท", "English", "จำนวน", "สัดส่วน"], trows),
        "\n## 4) กฎการทำความสะอาด (ลำดับที่สคริปต์ทำ)\n",
        f"1. อ่าน CSV แบบ `utf-8-sig`: ได้ {fmt(stats['meta']['raw_rows'])} แถว\n"
        f"2. ลบแถวซ้ำทุกคอลัมน์: เหลือ {fmt(stats['meta']['raw_rows'] - stats['meta']['exact_duplicate_rows'])} แถว (ลบ {fmt(stats['meta']['exact_duplicate_rows'])})\n"
        f"3. จัดกลุ่มด้วย `eid` และเก็บแถวที่จำนวนฟิลด์ไม่ว่างมากที่สุด (ถ้าเท่ากันเลือก `description_en` ยาวกว่า): ได้ {fmt(total)} แถว (มี {fmt(stats['meta']['conflicting_eids'])} eid ที่ข้อมูลต่างกัน)\n"
        "4. แปลง `start`/`stop` เป็น datetime, คำนวณ `duration_min`, `stop_is_default`, `is_update`, `passability`\n"
        "5. จับคู่จังหวัดจากพิกัดด้วย GeoJSON (`scripts/data/thailand_provinces.geojson`, ที่มา apisit/thailand.json)\n"
        "6. สร้าง `month`, `hour`, `weekday_th`, `title_place`, `hotspot`\n",
        "\n## 5) รหัส geocode (จังหวัด/อำเภอ/ตำบล)\n",
        "ตารางอ้างอิงรหัสพื้นที่ไทยเก็บที่ `scripts/data/geocodes/` (`provinces.csv` + `areas.csv`) build ออกมาเป็น `derived/geocodes.parquet` และ `derived/geocodes.csv.gz` — ตารางยาว 1 แถว/1 รหัส "
        "คอลัมน์: `level`, `code`, `name_th`, `name_en`, `parent_code`, `province_code`, `province_name`, `district_code`\n",
        md_table(["level", "จำนวน",  "รูปแบบ `code`", "`parent_code`"], [
            ["`province`", fmt(gc["provinces"]), "2 หลัก (เช่น `10` = กรุงเทพมหานคร)", "—"],
            ["`district`", fmt(gc["districts"]), "4 หลัก = รหัสจังหวัด + 2 หลัก (เช่น `1001` = พระนคร)", "รหัสจังหวัด"],
            ["`subdistrict`", fmt(gc["subdistricts"]), "6 หลัก = รหัสอำเภอ + 2 หลัก (เช่น `100101` = พระบรมมหาราชวัง)", "รหัสอำเภอ"],
        ]),
        "\n- ใช้ join กับชุดข้อมูลอื่นที่มีรหัสพื้นที่ หรือผูกกับ records ด้วยชื่อจังหวัด เช่น "
        "`... FROM derived/incidents_clean.parquet i JOIN derived/geocodes.parquet g ON g.level = 'province' AND g.name_th = i.province_th` (ดูตัวอย่างใน [queries.md](queries.md))\n"
        "- ชุดข้อมูลรายงานเหตุการณ์ 2569 **ไม่มีฟิลด์อำเภอ/ตำบล** — จึงผูกกับ records ได้เฉพาะระดับจังหวัด (ด้วยชื่อ ไม่ใช่รหัส) ส่วนการกำหนดจังหวัดของ records มาจากพิกัดตามข้อ 4\n"
        "- ต้นทาง `scripts/data/geocodes/*.csv` เป็นตารางรหัส/ชื่อทางการ (ไม่มี PII) — สคริปต์ตรวจสอบความครบ 77 จังหวัด, ความตรงกับ `PROVINCE_META` และกฎ prefix ของรหัสทุกครั้งตอน build\n",
        "\n### ตารางรหัสจังหวัด (77 จังหวัด)\n",
        "เรียงตาม `province_code` — คอลัมน์จังหวัดลิงก์ไปหน้าจังหวัดนั้น และแสดงจำนวนรายงานหลัง dedupe ในชุดรายงานเหตุการณ์ 2569\n",
        md_table(["รหัส (`province_code`)", "จังหวัด", "English", "ภาค", "รายงาน (records)"], prows),
        "\n## 6) ข้อจำกัดสำคัญ\n",
        "- " + LIMITATIONS_LINK.format(href="overview.md") + "\n"
        "\n- [กลับไปภาพรวมชุดข้อมูล](overview.md) | [คู่มือ Query](queries.md) | [ชุดข้อมูลรายงานเหตุการณ์ 2569](index.md) | [หน้าแรกของวิกิ](../../index.md)\n",
    ]
    codes = pd.read_csv(ROOT / "scripts" / "data" / "event_code.csv", dtype=str)
    text.append("\n## รหัสเหตุการณ์ทางการ\n\nที่มา: [event_code.csv](https://traffic.longdo.com/feed/doc/event_code.csv)\n\n"
                + md_table(["รหัส", "ชื่อ", "TIS-2604", "ISO-14819", "ISO-14819 cancel"], codes.values.tolist()))
    write_text(DATASET_DIR / "schema.md", "\n".join(text))


def write_queries_page(stats: dict) -> None:
    gc = stats["meta"]["geocodes"]
    text = f"""---
page_type: query_cookbook
pillar: "datasets"
generated: true
updated: {TODAY}
reviewer: "{REVIEWER}"
---

# คู่มือการ query ข้อมูล (Query cookbook)

> **สรุปสั้น:** ไฟล์วิเคราะห์หลักคือ `derived/incidents_clean.parquet` ({fmt(stats['meta']['records'])} แถว) รัน SQL ด้วย DuckDB หรืออ่านด้วย pandas/pyarrow ตัวอย่างด้านล่างรันจากโฟลเดอร์รากของโปรเจกต์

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

## รหัส geocode (จังหวัด/อำเภอ/ตำบล)

ตาราง geocode อ้างอิง (`derived/geocodes.parquet`) เป็นตารางยาว 1 แถว/1 รหัส — ระดับ `province` ({fmt(gc['provinces'])} รหัส), `district` ({fmt(gc['districts'])}), `subdistrict` ({fmt(gc['subdistricts'])}); join กับ records ได้ด้วยชื่อจังหวัด (records ไม่มีฟิลด์อำเภอ/ตำบล)

```sql
-- 11) ผูก province_code geocode กับรายการเหตุการณ์ (ระดับจังหวัด)
SELECT g.province_code, i.province_th, count(*) AS n
FROM read_parquet('derived/incidents_clean.parquet') i
JOIN read_parquet('derived/geocodes.parquet') g
  ON g.level = 'province' AND g.name_th = i.province_th
GROUP BY ALL
ORDER BY n DESC
LIMIT 10;

-- 12) รหัสตำบลในจังหวัดที่มีรายงานมากที่สุด (ตัวอย่างการใช้ตารางอ้างอิง)
SELECT code, name_th, province_name
FROM read_parquet('derived/geocodes.parquet')
WHERE level = 'subdistrict' AND province_code = '10'
ORDER BY code
LIMIT 20;
```

## Python (pandas / pyarrow)

```python
import pandas as pd

df = pd.read_parquet("derived/incidents_clean.parquet")
print(df.shape)                                   # ({fmt(stats['meta']['records'])}, 30 คอลัมน์)
print(df["type_th"].value_counts().head(10))       # ตามประเภท
print(df.groupby("month").size())                  # รายเดือน
print(df[(df["type"] == 6) & (df["passability"] == "ผ่านไม่ได้")][["eid", "start", "province_th", "title"]])

# กรองช่วงเวลาและพื้นที่
sub = df[(df["start"] >= "2026-09-01") & (df["start"] < "2026-10-01") & (df["province_en"] == "Bangkok Metropolis")]
print(len(sub), sub["hotspot"].value_counts().head(10))

# ผูกกับรหัส geocode (ระดับจังหวัด)
gc = pd.read_parquet("derived/geocodes.parquet")
gc[gc["level"] == "province"][["code", "name_th", "name_en"]].head()   # 77 จังหวัด
merged = df.merge(gc[gc["level"] == "province"], left_on="province_th", right_on="name_th", how="left")
print(merged["code"].isna().sum())        # records ที่จับคู่จังหวัดไม่ได้ (Unknown)
```

## ไฟล์ที่ใช้ได้

- `derived/incidents_clean.parquet` — ตารางหลักหนึ่งแถวต่อ `eid` (ดูฟิลด์ใน [Schema / นิยามข้อมูล](schema.md))
- `derived/stats.json` — ค่าสรุปทั้งหมดที่ใช้สร้างวิกิ (`by_type`, `by_province`, `by_month`, `by_hour`, `top_hotspots`, `top_days`, `quality` ฯลฯ)
- `derived/incidents_clean.csv.gz` — สำเนา CSV แบบ gzip สำหรับเครื่องมือที่ไม่รองรับ Parquet
- `derived/geocodes.parquet` / `derived/geocodes.csv.gz` — ตารางรหัส geocode จังหวัด/อำเภอ/ตำบล (ดูหัวข้อ geocode ใน [Schema / นิยามข้อมูล](schema.md))

## ข้อควรระวังเวลาตีความผลลัพธ์

{LIMITATIONS_LINK.format(href='overview.md')}

- [กลับไปภาพรวมชุดข้อมูล](overview.md) | [Schema / นิยามข้อมูล](schema.md) | [ชุดข้อมูลรายงานเหตุการณ์ 2569](index.md) | [หน้าแรกของวิกิ](../../index.md)
"""
    write_text(DATASET_DIR / "queries.md", text)


def write_sources_page(stats: dict, input_path: Path) -> None:
    meta = stats["meta"]
    parquet = DERIVED / "incidents_clean.parquet"
    csv_gz = DERIVED / "incidents_clean.csv.gz"
    stats_json = DERIVED / "stats.json"
    gc_parquet = DERIVED / "geocodes.parquet"
    gc_csv_gz = DERIVED / "geocodes.csv.gz"
    def info(p: Path):
        if not p.exists():
            return ["—", "—", "—"]
        return [f"`{p.relative_to(ROOT).as_posix()}`", fmt(p.stat().st_size) + " bytes", f"`{sha256_of(p)[:16]}…`"]
    text = [
        frontmatter(page_type="sources", generated=True, updated=TODAY),
        "# แหล่งข้อมูลและไฟล์ที่สร้าง (Sources & artifacts)\n",
        "> **สรุปสั้น:** ข้อมูลดิบคือ `data/incidents/event2026.csv` (ไม่ได้แก้ไข) "
        "ไฟล์ที่วิเคราะห์ได้คือ `derived/incidents_clean.parquet` และเอกสารวิกิทั้งหมดสร้างจากสคริปต์ `scripts/build_wiki.py`\n",
        "## ไฟล์ต้นทาง (raw — ห้ามแก้)\n",
        md_table(["รายการ", "ค่า"], [
            ["path", f"`{meta['input_path']}`"],
            ["ขนาดไฟล์", f"{fmt(meta['source_bytes'])} bytes"],
            ["SHA-256", f"`{meta['source_sha256']}`"],
            ["encoding", "UTF-8 with BOM (`utf-8-sig`)"],
            ["จำนวนแถว", f"{fmt(meta['raw_rows'])} แถว (+ header 1 บรรทัด; ฟิลด์มี multiline)"],
            ["คอลัมน์", "`eid, title, title_en, description, description_en, latitude, longitude, type, start, stop, contributor`"],
            ["ช่วงข้อมูล", f"{meta['first_start']} ถึง {meta['last_start']}"],
            ["วันที่ build", meta["generated_on"]],
        ]),
        "\n## ไฟล์ที่สร้าง (derived)\n",
        md_table(["ไฟล์", "ขนาด", "SHA-256 (16 ตัวแรก)"], [info(parquet), info(csv_gz), info(stats_json), info(gc_parquet), info(gc_csv_gz)]),
        "\n- `derived/incidents_clean.parquet` — ตารางหลัก {n} แถว (1 แถว/1 eid) ดู schema ที่ [schema.md](datasets/incidents-2026/schema.md)\n"
        "- `derived/incidents_clean.csv.gz` — สำเนา CSV แบบ gzip\n"
        "- `derived/stats.json` — ค่าสรุปทั้งหมดที่ใช้สร้างหน้า wiki\n"
        "- `derived/geocodes.parquet` / `geocodes.csv.gz` — ตาราง geocode อ้างอิง จังหวัด/อำเภอ/ตำบล (ดูหัวข้อ geocode ใน [schema.md](datasets/incidents-2026/schema.md))\n".format(n=fmt(meta["records"])),
        "\n## แหล่งอ้างอิงภายนอก\n",
        "- ขอบเขตจังหวัดไทย (GeoJSON แบบ simplified 77 จังหวัด): `apisit/thailand.json` → `thailandWithName.json` (คัดลอกไว้ที่ `scripts/data/thailand_provinces.geojson`) ใช้เฉพาะการจับคู่พิกัด→จังหวัด\n",
        "- รหัส geocode จังหวัด/อำเภอ/ตำบล: `scripts/data/geocodes/provinces.csv` + `areas.csv` (ตารางรหัส/ชื่อทางการ ไม่มี PII) ใช้เป็นตารางอ้างอิง ไม่ได้ผูกกับ records โดยตรง\n",
        "- ชื่อประเภทเหตุการณ์และ hotspot: อนุมานจากข้อความในชุดข้อมูลเอง ไม่มีแหล่งภายนอก\n",
        "\n## วิธีสร้างใหม่\n",
        "```bash\npython scripts/build_wiki.py\n# หรือระบุไฟล์อื่น\npython scripts/build_wiki.py --input data/incidents/event2026.csv\n```\n",
        "- [ชุดข้อมูลรายงานเหตุการณ์ 2569](datasets/incidents-2026/overview.md) | [ชุดข้อมูลทั้งหมด](datasets/index.md) | [หน้าแรกของวิกิ](index.md) | [log.md](log.md)\n",
    ]
    write_text(WIKI / "sources.md", "\n".join(text))


def write_index(stats: dict) -> None:
    """iTIC Wiki hub — เริ่มจากคำถามที่ผู้อ่านอยากรู้."""
    meta = stats["meta"]
    total = meta["records"]
    dataset_href = f"datasets/{DATASET_SLUG}"
    text = [
        frontmatter(page_type="index", pillar="hub", generated=True, updated=TODAY, records=total),
        "# iTIC Wiki — วิกิข้อมูลการเดินทาง ความปลอดภัยทางถนน และโครงการ iTIC\n",
        "> **สรุปสั้น:** คลังความรู้สำหรับมนุษย์และ LLM ของมูลนิธิศูนย์ข้อมูลจราจรอัจฉริยะไทย (iTIC) "
        "ครอบคลุมข้อมูลการเดินทาง ความปลอดภัยทางถนน เครื่องมือ/มาตรฐาน และกรณีศึกษา\n",
        "## เริ่มจากคำถาม\n",
        "| คำถาม | ดูที่ |\n| --- | --- |\n"
        "| ถนนไหนเสี่ยง? ดูอะไรบ้าง | [สถานที่/เส้นทางที่พบบ่อย](datasets/incidents-2026/hotspots.md) · [DRRS — ทฤษฎีและวิธีใช้](knowledge/drrs.md) · [ThaiRAP — Star Rating และผลประเมินของกรมทางหลวง](knowledge/thairap.md) |\n"
        "| กทม. แก้จุดเสี่ยงอย่างไร | [การแก้จุดเสี่ยงของกรุงเทพมหานคร](topics/bma-blackspots.md) |\n"
        "| ทางหลวงหมายเลข 4 กม. 151+500 เสี่ยงตรงไหน | [กรณีศึกษา ทล.4 กม. 151+500](topics/highway-4-km151.md) |\n"
        "| น้ำท่วม ก.ย.–ต.ค. 2569 เกิดอะไรขึ้น | [กรณีศึกษาน้ำท่วม ก.ย.–ต.ค. 2569](topics/flood-sep-oct-2026.md) · [น้ำท่วม (Flooding)](datasets/incidents-2026/types/flooding.md) |\n"
        "| ตรวจจับน้ำท่วมบนถนนจากข้อมูล GPS ได้อย่างไร | [Flood scan — ตรวจจับน้ำท่วมบนถนนจากข้อมูล GPS](topics/flood-scan-gps.md) |\n"
        "| วิเคราะห์สภาพจราจรและคอขวด 4 จังหวัดได้อย่างไร | [Traffic Intelligence Portal (TEDSS) — วิเคราะห์สภาพจราจรและคอขวด 4 จังหวัด](topics/traffic-scan-tedss.md) |\n"
        "| DRRS คืออะไร ใช้อย่างไร | [DRRS — ทฤษฎีและวิธีใช้](knowledge/drrs.md) |\n"
        "| ThaiRAP, SUMO, Accidents API, RAIS, Lively คืออะไร | [เครื่องมือและมาตรฐาน](knowledge/index.md) |\n"
        "| ตัวเลขรายงานเหตุการณ์จราจร 2569 | [ชุดข้อมูลรายงานเหตุการณ์ 2569](datasets/incidents-2026/index.md) · [ภาพรวมชุดข้อมูล](datasets/incidents-2026/overview.md) |\n"
        "| iTIC คืออะไร วิกินี้ใช้อย่างไร | [เกี่ยวกับ iTIC Wiki](about/index.md) · [วิธีใช้วิกิและการถามคำถาม](about/guide.md) |\n",
        "## หมวดในวิกิ\n",
        "- [เกี่ยวกับ iTIC Wiki](about/index.md) — มูลนิธิ iTIC · วิธีใช้วิกิ · คำศัพท์\n"
        "- [เครื่องมือและมาตรฐาน](knowledge/index.md) — DRRS · ThaiRAP/iRAP · Digital Twin & SUMO · API · RAIS · Lively · แหล่งข้อมูล\n"
        "- [กรณีศึกษา](topics/index.md) — การนำไปใช้ โครงการ และกรณีศึกษา\n"
        "- [ชุดข้อมูลและผลวิเคราะห์](datasets/index.md) — ชุดข้อมูลรายงานเหตุการณ์ 2569 และ Accidents API\n",
        "## ชุดข้อมูลรายงานเหตุการณ์จราจร 2569\n",
        f"มี **{fmt(total)}** รายงาน (หลัง dedupe ด้วย `eid`) ครอบคลุม {meta['first_start'][:10]} ถึง {meta['last_start'][:10]} "
        f"({meta['n_days']} วัน) · {meta['n_types']} ประเภท · {meta['n_provinces']} จังหวัด · {meta['n_contributors']} ผู้รายงาน\n",
        "| หน้า | เนื้อหา |\n| --- | --- |\n"
        f"| [ชุดข้อมูลรายงานเหตุการณ์ 2569]({dataset_href}/index.md) | หน้าหลักของชุดข้อมูล — สรุปตัวเลขและสารบัญประเภท/จังหวัด/เดือน |\n"
        f"| [ภาพรวมชุดข้อมูล]({dataset_href}/overview.md) | ภาพรวม ตัวเลขสำคัญ แนวโน้ม ภูมิภาค ผู้รายงาน และข้อจำกัด |\n"
        f"| [Schema / นิยามข้อมูล]({dataset_href}/schema.md) | นิยามทุกคอลัมน์ รหัสประเภท กฎทำความสะอาด |\n"
        f"| [สถานที่/เส้นทางที่พบบ่อย]({dataset_href}/hotspots.md) | 60 สถานที่/เส้นทางที่ถูกรายงานบ่อยที่สุด |\n"
        f"| [คู่มือ Query]({dataset_href}/queries.md) | ตัวอย่าง DuckDB SQL และ pandas สำหรับดึงข้อมูลเอง |\n",
        "\n" + LIMITATIONS_LINK.format(href=f"{dataset_href}/overview.md") + "\n",
        "## ชุดข้อมูลอื่น\n",
        "- [จุดเสี่ยงจาก Accidents API](datasets/accidents-api/blackspots.md) — ผลวิเคราะห์แยกจากชุดรายงานเหตุการณ์ (ห้ามนำตัวเลขมาบวกกัน)\n",
    ]
    write_text(WIKI / "index.md", "\n".join(text))


def write_dataset_index(stats: dict) -> None:
    """หน้าหลักของชุดข้อมูลรายงานเหตุการณ์ 2569."""
    meta = stats["meta"]
    total = meta["records"]
    top_types = sorted(stats["by_type"], key=lambda t: -t["records"])
    text = [
        frontmatter(page_type="dataset_index", pillar="datasets", generated=True, updated=TODAY,
                    dataset=DATASET_SLUG, records=total),
        "# ชุดข้อมูลรายงานเหตุการณ์จราจร iTIC ปี 2569 (Incident reports 2026)\n",
        "> **สรุปสั้น:** ชุดข้อมูลรายงานเหตุการณ์จราจร iTIC ปี 2569 (ม.ค.–พ.ย.) "
        f"— {fmt(meta['raw_rows'])} แถวดิบ → **{fmt(total)}** รายงานไม่ซ้ำ, "
        f"{meta['n_types']} ประเภท, {meta['n_provinces']} จังหวัด, {meta['n_contributors']} ผู้รายงาน\n",
        "## เริ่มอ่านตรงนี้\n",
        "| หน้า | เนื้อหา |\n| --- | --- |\n"
        "| [ภาพรวมชุดข้อมูล](overview.md) | ภาพรวม ตัวเลขสำคัญ แนวโน้ม ภูมิภาค ผู้รายงาน และข้อจำกัด |\n"
        "| [Schema / นิยามข้อมูล](schema.md) | นิยามทุกคอลัมน์ รหัสประเภท กฎทำความสะอาด |\n"
        "| [สถานที่/เส้นทางที่พบบ่อย](hotspots.md) | 60 สถานที่/เส้นทางที่ถูกรายงานบ่อยที่สุด |\n"
        "| [คู่มือ Query](queries.md) | ตัวอย่าง DuckDB SQL และ pandas สำหรับดึงข้อมูลเอง |\n",
        "\n" + LIMITATIONS_LINK.format(href="overview.md") + "\n",
        "## ประเภทเหตุการณ์ (Incident types)\n",
        md_table(["รหัส", "ประเภท", "จำนวน", "สัดส่วน"],
                 [[t["code"], type_link(t["code"], label=f"{t['th']} ({t['en']})"), fmt(t["records"]), pct(t["records"], total)] for t in top_types]),
        "\n→ [หน้าสรุปทุกประเภท](types/index.md)\n",
        "## จังหวัด (Provinces)\n",
        f"มีหน้าแยกครบทั้ง {meta['n_provinces']} จังหวัด + กลุ่มไม่ทราบพื้นที่ — ดูตารางทั้งหมดที่ [จังหวัดทั้งหมด](provinces/index.md)\n",
        "10 จังหวัดแรก: " + ", ".join(
            province_link(p["en"], label=f"{p['th']} ({fmt(p['records'])})") for p in stats["by_province"][:10]
        ) + "\n",
        "\n## เดือน (Months)\n",
        " | ".join(month_link(m["month"]) for m in stats["by_month"]) + "\n",
        "\n→ [หน้าสรุปทุกเดือน](months/index.md)\n",
        "\n## ชุดข้อมูลอื่น\n",
        "- [จุดเสี่ยงจาก Accidents API](../accidents-api/blackspots.md) — คนละชุดข้อมูลกับรายงานเหตุการณ์ ห้ามนำตัวเลขมาบวกกัน\n",
        "\n## หน้าอื่นที่เกี่ยวข้อง\n",
        "- [ชุดข้อมูลและผลวิเคราะห์ทั้งหมด](../index.md)\n- [หน้าแรกของวิกิ](../../index.md)\n",
    ]
    write_text(DATASET_DIR / "index.md", "\n".join(text))


def write_log(stats: dict) -> None:
    log = WIKI / "log.md"
    meta = stats["meta"]
    sig = f"{TODAY} | sha256:{meta['source_sha256'][:12]} | records:{meta['records']}"
    if log.exists():
        existing = log.read_text(encoding="utf-8")
    else:
        existing = ("---\npage_type: log\ngenerated: false\n---\n\n# Build & maintenance log\n\n"
                    "บันทึกการสร้าง/แก้ไขวิกิ (ใหม่สุดอยู่ท้ายสุด) — generated pages ห้ามแก้มือ ให้แก้ `scripts/build_wiki.py` แล้วรันใหม่\n\n")
    if sig in existing:
        return
    page_count = len(list(WIKI.rglob("*.md"))) + (1 if not log.exists() else 0)
    entry = (f"## {TODAY} — build wiki\n"
             f"- build signature: {sig}\n"
             f"- input: `{meta['input_path']}` (sha256 `{meta['source_sha256'][:16]}…`, {fmt(meta['source_bytes'])} bytes)\n"
             f"- raw rows: {fmt(meta['raw_rows'])} → records after dedupe: {fmt(meta['records'])} (exact dup {fmt(meta['exact_duplicate_rows'])}, conflicting eids {fmt(meta['conflicting_eids'])})\n"
             f"- coverage: {meta['first_start']} → {meta['last_start']}; {meta['n_types']} types, {meta['n_provinces']} provinces (+{fmt(stats['quality']['unknown_province_records'])} unknown), {meta['n_contributors']} contributors\n"
             f"- generated: {page_count} wiki pages (dataset pages under wiki/datasets/{DATASET_SLUG}/) + derived/incidents_clean.parquet, derived/stats.json, derived/incidents_clean.csv.gz, derived/geocodes.parquet\n\n")
    write_text(log, existing + entry)


def write_derived_readme(stats: dict) -> None:
    meta = stats["meta"]
    gc = meta["geocodes"]
    text = f"""# derived/ — ข้อมูลที่ทำความสะอาดแล้ว

สร้างโดย `scripts/build_wiki.py` (ห้ามแก้มือ) — build วันที่ {TODAY}

| ไฟล์ | รายละเอียด |
| --- | --- |
| `incidents_clean.parquet` | ตารางหลัก {fmt(meta['records'])} แถว (1 แถว/1 `eid`) พร้อมคอลัมน์คำนวณ (`province_th`, `region_th`, `month`, `hour`, `hotspot`, `duration_min`, `passability`, ...) |
| `incidents_clean.csv.gz` | สำเนา CSV แบบ gzip (UTF-8) ของตารางเดียวกัน |
| `stats.json` | ค่าสรุปทั้งหมด: `meta`, `quality`, `by_type`, `by_province`, `by_region`, `by_month`, `by_hour`, `by_weekday`, `top_hotspots`, `top_days`, `by_contributor` |
| `geocodes.parquet` | ตาราง geocode อ้างอิง จังหวัด/อำเภอ/ตำบล ({fmt(gc['provinces'])}/{fmt(gc['districts'])}/{fmt(gc['subdistricts'])} รหัส) คอลัมน์ `level`, `code`, `name_th`, `name_en`, `parent_code`, `province_code`, `province_name`, `district_code` |
| `geocodes.csv.gz` | สำเนา CSV แบบ gzip ของตาราง geocode |

ต้นทาง: `{meta['input_path']}` (sha256 `{meta['source_sha256']}`)

นิยามคอลัมน์: ดู `wiki/datasets/incidents-2026/schema.md` — ตัวอย่างการ query: `wiki/datasets/incidents-2026/queries.md`
"""
    write_text(DERIVED / "README.md", text)


def write_llms_txt(stats: dict) -> None:
    meta = stats["meta"]
    ds = f"wiki/datasets/{DATASET_SLUG}"
    text = f"""# iTIC Wiki

> วิกิสำหรับ LLM/มนุษย์ ของมูลนิธิศูนย์ข้อมูลจราจรอัจฉริยะไทย (iTIC) ครอบคลุมข้อมูลการเดินทาง ความปลอดภัยทางถนน เครื่องมือ/มาตรฐาน และกรณีศึกษา. โครงสร้าง 4 เสาหลัก: เกี่ยวกับ iTIC, เครื่องมือและมาตรฐาน, กรณีศึกษา, ชุดข้อมูล. ชุดข้อมูลรายงานเหตุการณ์ iTIC ปี 2026 (ม.ค.–พ.ย.): {meta['raw_rows']:,} แถวดิบ → {meta['records']:,} รายงานไม่ซ้ำ (eid), {meta['n_types']} ประเภท, {meta['n_provinces']} จังหวัด, {meta['n_contributors']} ผู้รายงาน; ข้อมูลเป็นรายงานเหตุการณ์ ไม่ใช่สถิติความถี่ที่สุ่มตัวอย่าง; stop ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที. ข้อจำกัดฉบับเต็มอยู่ที่ {ds}/overview.md เท่านั้น.

## เริ่มต้น
- [iTIC Wiki (index)](wiki/index.md): หน้าแรกและทางเข้า 4 เสาหลัก
- [เกี่ยวกับ iTIC](wiki/about/index.md): มูลนิธิ วิธีใช้วิกิ คำศัพท์
- [เครื่องมือและมาตรฐาน](wiki/knowledge/index.md): DRRS, ThaiRAP, Digital Twin & SUMO, API, RAIS, Lively, แหล่งข้อมูล
- [กรณีศึกษา](wiki/topics/index.md): โครงการและกรณีศึกษา (กทม., ทล.4 กม. 151+500, น้ำท่วม ก.ย.–ต.ค. 2569, Flood scan จาก GPS, TEDSS วิเคราะห์สภาพจราจร 4 จังหวัด)
- [ชุดข้อมูล](wiki/datasets/index.md): ชุดข้อมูลทั้งหมด (รายงานเหตุการณ์ 2569, Accidents API)

## ชุดข้อมูลรายงานเหตุการณ์ 2569 (Incident reports 2026)
- [Dataset index]({ds}/index.md): สารบัญชุดข้อมูล
- [Overview]({ds}/overview.md): ภาพรวม ตัวเลขสำคัญ แนวโน้ม คุณภาพข้อมูล และข้อจำกัดฉบับเต็ม
- [Schema]({ds}/schema.md): ฟิลด์ทั้งหมด รหัสประเภท กฎทำความสะอาด
- [Hotspots]({ds}/hotspots.md): สถานที่/เส้นทางที่ถูกรายงานบ่อยที่สุด
- [Query cookbook]({ds}/queries.md): DuckDB SQL + pandas กับ derived/incidents_clean.parquet

## Incident types
{chr(10).join(f"- [{t['th']} ({t['en']})]({ds}/types/{t['slug']}.md): {t['records']:,} records" for t in sorted(stats['by_type'], key=lambda x: -x['records']))}
- [All types]({ds}/types/index.md)

## Provinces & months
- [All provinces]({ds}/provinces/index.md)
- [All months]({ds}/months/index.md)

## Machine-readable data
- `derived/incidents_clean.parquet` — main table ({meta['records']:,} rows, one per eid)
- `derived/incidents_clean.csv.gz` — gzip CSV copy
- `derived/stats.json` — all aggregates used to build the wiki
- `derived/geocodes.parquet` — geocode reference table ({meta['geocodes']['rows']:,} rows: {meta['geocodes']['provinces']:,} provinces, {meta['geocodes']['districts']:,} districts, {meta['geocodes']['subdistricts']:,} subdistricts; columns: level, code, name_th, name_en, parent_code, province_code, province_name, district_code)
- `derived/geocodes.csv.gz` — gzip CSV copy of the geocode table
- `ui/data.js` — UI payload (pages, link graph, dashboard aggregates + province GeoJSON for the map); open `ui/index.html` for reader / knowledge graph / dashboard
"""
    write_text(ROOT / "llms.txt", text)


def write_agents_md(stats: dict) -> None:
    meta = stats["meta"]
    text = f"""# AGENTS.md — กติกาสำหรับ AI agent ที่ดูแล iTIC Wiki

วิกินี้เป็น **LLM Wiki** ของมูลนิธิ iTIC (รูปแบบ raw → derived → wiki): ข้อมูลดิบอยู่ที่ `data/`, ข้อมูลทำความสะอาดอยู่ที่ `derived/`, หน้าความรู้อยู่ที่ `wiki/`
**หน้าเขียนมือ** (about, knowledge, topics, datasets/index.md, datasets/accidents-api, notes) แก้ได้โดยตรง — **หน้าชุดข้อมูลรายงานเหตุการณ์ (generated) และ ui/data.js ห้ามแก้มือ** ให้แก้ `scripts/build_wiki.py` แล้วรันใหม่

## โครงสร้าง
- `data/incidents/event2026.csv` — raw source (symlink; ห้ามแก้/ย้าย) build ล่าสุด: {meta['generated_on']}, {meta['records']:,} records
- `scripts/build_wiki.py` — ETL + generator (pandas, geopandas, pyarrow) เขียนหน้าชุดข้อมูล + `ui/data.js` + `README.md`, `llms.txt`, `AGENTS.md`
- `scripts/data/thailand_provinces.geojson` — ขอบเขตจังหวัด simplified (apisit/thailand.json)
- `scripts/data/geocodes/` — ตาราง geocode อ้างอิง: `provinces.csv` (77 จังหวัด) + `areas.csv` (อำเภอ/ตำบล) — ไม่มี PII, commit ได้; build ตรวจ prefix รหัส + ความตรงกับ `PROVINCE_META` ทุกครั้ง
- `derived/` — parquet หลัก, csv.gz, stats.json, geocodes (parquet/csv.gz), README.md (ไม่ commit)
- `wiki/` — 4 เสาหลัก:
  - `index.md` (generated) — หน้าแรก iTIC Wiki
  - `about/` — iTIC คืออะไร, วิธีใช้ (`guide.md`), คำศัพท์ (`glossary.md`), องค์กร (`organization.md`) — เขียนมือ, `pillar: about`
  - `knowledge/` — เครื่องมือและมาตรฐาน: `drrs.md` (ทฤษฎีและวิธีใช้), `thairap.md`, `digital-twin-sumo.md`, `data-sources.md`, `accidents-api.md`, `rais.md`, `lively.md` — เขียนมือ, `pillar: knowledge`; แต่ละหน้ามีสรุป 3 บรรทัดก่อนรายละเอียด/สูตร
  - `topics/` — กรณีศึกษา: `bma-blackspots.md`, `highway-4-km151.md`, `flood-sep-oct-2026.md`, `flood-scan-gps.md`, `traffic-scan-tedss.md` — เขียนมือ, `pillar: topics`
  - `datasets/` — `index.md` (เขียนมือ), `incidents-2026/` (generated: `index.md`, `overview.md`, `schema.md`, `hotspots.md`, `queries.md`, `types/`, `provinces/`, `months/`), `accidents-api/blackspots.md` (เขียนมือ) — `pillar: datasets`
  - `sources.md`, `log.md` (generated/append), `notes/` (เขียนมือ ไม่ถูกเขียนทับ)
- `ui/` — static web UI: reader + Obsidian-style knowledge graph + dashboard (แผนที่จังหวัด/กราฟ ECharts) — `index.html`, `styles.css`, `app.js`, `vendor/` (d3, marked, echarts; hand-written/static; แก้ได้) และ `ui/data.js` (generated — pages + link graph + summary + `charts` จาก `build_dashboard_payload()`; ห้ามแก้มือ ให้รัน `scripts/build_wiki.py`)
- `llms.txt` — จุดเข้าแบบ llmstxt.org; `README.md` — คู่มือมนุษย์

## กติกา
1. **อย่าแก้ raw data** — ถ้ามีไฟล์ CSV ใหม่ ให้วางใต้ `data/incidents/` แล้วรัน `python scripts/build_wiki.py --input <path>`; ต้องอัปเดต metadata ประเภทจังหวัดในสคริปต์ถ้ามีจังหวัด/ประเภทใหม่
2. **หน้าทุกหน้าใน wiki/ มี YAML frontmatter** (`page_type`, `pillar`, `generated`, ...) ใช้กรอง/parse ได้; หน้าเขียนมือใช้ `generated: false` + `pillar` ตามโฟลเดอร์
3. ห้าม hardcode ตัวเลขในหน้าวิกิ (โดยเฉพาะหน้าที่ generated) ให้คำนวณจาก `df`/`stats` เสมอ (หน้าเป็น deterministic จากข้อมูล + `TODAY`); หน้าเขียนมืออ้างอิงตัวเลขที่คำนวณไว้ในหน้า datasets ได้
4. ข้อความหลักเป็นภาษาไทย ศัพท์เทคนิค/ชื่อฟิลด์เป็นอังกฤษ; ทุกหน้าต้องมีลิงก์กลับ `index.md` หรือหน้าหมวด (`about/index.md`, `knowledge/index.md`, `topics/index.md`, `datasets/index.md`, `datasets/incidents-2026/index.md` ฯลฯ)
5. ตัวเลขทุกรายการในชุดรายงานเหตุการณ์ = **จำนวนรายงาน (records)** หลัง dedupe ด้วย `eid` ไม่ใช่จำนวนเหตุการณ์ไม่ซ้ำเชิงกายภาพ — ระบุข้อจำกัดนี้เมื่อสรุป
6. **`stop` ส่วนใหญ่ = `start` + 60 นาที (ค่าเริ่มต้นระบบ)** — ห้ามใช้ `duration_min` เป็นระยะเวลาจริง
7. ห้ามนำตัวเลขจากชุดข้อมูลคนละชุดกัน (event2026, Accidents API, HAIMS/ThaiRAP, BMA ฯลฯ) มาบวกหรือเทียบตรง ๆ
8. ทุกครั้งที่ build ให้เพิ่มบันทึกใน `wiki/log.md` (สคริปต์ทำให้อัตโนมัติ); แก้หน้าเขียนมือแล้วให้เพิ่มบันทึกเอง
9. **ห้าม commit ข้อมูลดิบหรือ `derived/` ขึ้น public repo** — `data/incidents/*.csv` และ `derived/` มีอีเมลผู้รายงาน (PII) และไฟล์ใหญ่ `.gitignore` ตัดไว้แล้ว; อย่าลบ `mask_contributor()` ใน `write_overview()` เพราะหน้านี้ถูกฝังลง `ui/data.js` ที่เผยแพร่สาธารณะ
10. หน้าเครื่องมือ/มาตรฐานใน `knowledge/` ต้องมีสรุปภาษาเรียบง่าย 3 บรรทัดก่อนรายละเอียดหรือสูตร; หน้าทุกหน้าต้องมี `reviewer` และลิงก์แจ้งแก้ไข; ข้อจำกัดชุดข้อมูลฉบับเต็มเก็บที่ `wiki/datasets/incidents-2026/overview.md` ที่เดียว

## วิธี build และข้อมูลเชิงเครื่อง
```bash
pip install pandas numpy geopandas pyarrow
python scripts/build_wiki.py                       # ใช้ค่าเริ่มต้น data/incidents/event2026.csv
python scripts/build_wiki.py --input path/to.csv   # ระบุไฟล์เอง
```
- สคริปต์เขียนทับหน้า generated (`wiki/index.md`, `wiki/datasets/incidents-2026/**`, `wiki/sources.md`), `derived/`, `ui/data.js`, `README.md`, `llms.txt`, `AGENTS.md` และเพิ่มบันทึกใน `wiki/log.md`; **ไม่แตะ** หน้าเขียนมือและไฟล์ static `ui/index.html`, `ui/app.js`, `ui/styles.css`
- `derived/incidents_clean.parquet` — ตารางหลัก 1 แถว/1 `eid` พร้อมคอลัมน์คำนวณ; `derived/incidents_clean.csv.gz` — สำเนา CSV gzip; `derived/stats.json` — ค่าสรุปทั้งหมด; `derived/geocodes.parquet` + `.csv.gz` — ตารางรหัส geocode จังหวัด/อำเภอ/ตำบล (ตารางอ้างอิงจาก `scripts/data/geocodes/`)
- ตัวเลขเฉพาะเจาะจงให้ query parquet (DuckDB/pandas) ตามตัวอย่างใน `wiki/datasets/incidents-2026/queries.md` แทนการบวกมือ
- UI อยู่ที่ `ui/index.html`, `ui/app.js`, `ui/styles.css` (static แก้มือได้) และอ่าน `ui/data.js` (generated; ห้ามแก้มือ)

## กติกาการ commit และการเผยแพร่
- **ห้าม commit** `data/incidents/*.csv` หรือ `derived/` — มีอีเมลผู้รายงาน (PII) และไฟล์ใหญ่ `.gitignore` ตัดไว้แล้ว
- ตรวจ `git status` ก่อน commit; หน้าเขียนมือต้องมี `generated: false`, `pillar`, `reviewer` และส่วน "ผู้ตรวจทาน/แจ้งแก้ไข" ท้ายหน้า
- หน้าทุกหน้าต้องมีชื่อผู้ตรวจทานและลิงก์แจ้งแก้ไข (GitHub Issues) — generated pages ได้จาก `frontmatter()`/`review_footer()` อัตโนมัติ
- ข้อจำกัดฉบับเต็มอยู่ที่ `wiki/datasets/incidents-2026/overview.md` เท่านั้น หน้าอื่นให้ลิงก์มาที่หน้านี้แทนการคัดลอกซ้ำ
- รายละเอียดภายใน/โค้ดที่ยังไม่เผยแพร่ให้เก็บใน `private/` (อยู่ใน `.gitignore`) ห้ามใส่ใน `wiki/` หรือ `wiki/notes/`

## Workflow: ตอบคำถาม
1. เปิด `wiki/index.md` → เริ่มจากคำถาม หรือเลือกหมวด: `about/` (iTIC/วิธีใช้/ศัพท์), `knowledge/` (เครื่องมือและมาตรฐาน: DRRS/ThaiRAP/SUMO/API), `topics/` (กรณีศึกษา), `datasets/` (ชุดข้อมูล)
2. ตัวเลขชุดรายงานเหตุการณ์: อ่านหน้าภายใต้ `wiki/datasets/incidents-2026/` (overview, schema, types/<slug>.md, provinces/<slug>.md, months/YYYY-MM.md)
3. ตัวเลขเฉพาะเจาะจง: query `derived/incidents_clean.parquet` (DuckDB/pandas — ดู `wiki/datasets/incidents-2026/queries.md`) แทนการบวกมือ
4. ระบุข้อจำกัดเสมอ: จำนวนรายงาน vs เหตุการณ์จริง, `stop` ค่าเริ่มต้น 60 นาที, ช่วงข้อมูล ม.ค.–พ.ย. 2026, อคติผู้รายงาน (RVP/DOH Admin ฯลฯ)

## Workflow: เพิ่ม/แก้ความรู้
- **หน้าชุดข้อมูล (generated):** แก้ข้อความ/สูตรใน `scripts/build_wiki.py` (ฟังก์ชัน `write_*`) → รันสคริปต์ → ตรวจ `wiki/index.md` และ `wiki/datasets/incidents-2026/index.md`
- **หน้าเขียนมือ:** แก้ Markdown ใน `wiki/about/`, `wiki/knowledge/`, `wiki/topics/`, `wiki/datasets/index.md`, `wiki/datasets/accidents-api/`, `wiki/notes/` ได้โดยตรง (คง frontmatter `generated: false`, `pillar`) แล้วบันทึกใน `wiki/log.md`; หลังแก้ให้รัน build เพื่ออัปเดต `ui/data.js`
- UI อยู่ที่ `ui/` (`index.html`, `app.js`, `styles.css` เป็น static แก้มือได้; `ui/data.js` เป็น generated จาก `write_ui_data()` — ห้ามแก้มือ)
- ข้อสังเกตที่มนุษย์/AI เขียนเองใส่ใน `wiki/notes/` (ไม่ถูกเขียนทับ) และลิงก์จาก `wiki/log.md`
- ห้ามลบหรือเขียนทับ `data/`

## ข้อเท็จจริงสำคัญของชุดข้อมูลปัจจุบัน
- raw {meta['raw_rows']:,} แถว → {meta['records']:,} eid; แถวซ้ำเป๊ะ {meta['exact_duplicate_rows']:,}; eid ขัดแย้ง {meta['conflicting_eids']}
- ช่วงข้อมูล {meta['first_start'][:10]} ถึง {meta['last_start'][:10]}; {meta['n_days']} วัน; {meta['n_types']} ประเภท; {meta['n_provinces']} จังหวัด (+ unknown {stats['quality']['unknown_province_records']:,}); {meta['n_contributors']} ผู้รายงาน
- stop เป็นค่าเริ่มต้น 60 นาที {stats['quality']['default_stop_records']:,} รายการ ({stats['quality']['default_stop_share']*100:.1f}%); รายงานอัปเดต {stats['quality']['update_records']:,} รายการ ({stats['quality']['update_share']*100:.1f}%)
- พิกัดนอกประเทศ/0,0: {stats['quality']['invalid_geo_records']:,} รายการ; จังหวัดไม่ทราบ: {stats['quality']['unknown_province_records']:,} รายการ

## ไฟล์ที่เกี่ยวข้อง
- [llms.txt](llms.txt), [README.md](README.md), [wiki/index.md](wiki/index.md), [wiki/datasets/incidents-2026/schema.md](wiki/datasets/incidents-2026/schema.md), [wiki/datasets/incidents-2026/queries.md](wiki/datasets/incidents-2026/queries.md)
"""
    write_text(ROOT / "AGENTS.md", text)


def write_readme(stats: dict) -> None:
    meta = stats["meta"]
    q = stats["quality"]
    text = f"""# iTIC Wiki (LLM Wiki)

วิกิสำหรับมนุษย์และ LLM ของมูลนิธิศูนย์ข้อมูลจราจรอัจฉริยะไทย (iTIC) — รวมความรู้เรื่องข้อมูลการเดินทาง ความปลอดภัยทางถนน เครื่องมือ/มาตรฐาน และโครงการ **ไม่จำกัดอยู่เพียงชุดข้อมูลเหตุการณ์**
(raw → derived → wiki) หน้าชุดข้อมูลรายงานเหตุการณ์สร้างอัตโนมัติจาก `scripts/build_wiki.py` ส่วนหน้า about/knowledge/topics เขียนมือ

## โครงสร้าง 4 เสาหลัก
- **เกี่ยวกับ iTIC** — [wiki/about/index.md](wiki/about/index.md): มูลนิธิ วิธีใช้วิกิ คำศัพท์
- **เครื่องมือและมาตรฐาน** — [wiki/knowledge/index.md](wiki/knowledge/index.md): DRRS (ทฤษฎีและวิธีใช้), ThaiRAP/iRAP, Digital Twin & SUMO, Accidents API, RAIS, iTIC Lively
- **กรณีศึกษา** — [wiki/topics/index.md](wiki/topics/index.md): โครงการและกรณีศึกษา (กทม., ทล.4 กม. 151+500, น้ำท่วม ก.ย.–ต.ค. 2569, Flood scan จาก GPS, TEDSS วิเคราะห์สภาพจราจร 4 จังหวัด)
- **ชุดข้อมูล** — [wiki/datasets/index.md](wiki/datasets/index.md): ชุดข้อมูลรายงานเหตุการณ์ 2569 และ Accidents API

## ตัวเลข ณ build ล่าสุดของชุดรายงานเหตุการณ์ ({TODAY})
- ข้อมูลดิบ **{meta['raw_rows']:,}** แถว → **{meta['records']:,}** รายงานไม่ซ้ำ (`eid`) หลังลบแถวซ้ำ ({meta['exact_duplicate_rows']:,} แถว) และรวม `eid` ขัดแย้ง ({meta['conflicting_eids']})
- ครอบคลุม **{meta['first_start'][:10]} ถึง {meta['last_start'][:10]}** ({meta['n_days']} วัน), **{meta['n_types']}** ประเภทเหตุการณ์, **{meta['n_provinces']}** จังหวัด, **{meta['n_contributors']}** ผู้รายงาน
- `stop` เป็นค่าเริ่มต้น 60 นาที {q['default_stop_records']:,} รายการ ({q['default_stop_share']*100:.1f}%) — ไม่ใช่เวลาสิ้นสุดจริง
- รายงานอัปเดต ('คืบหน้า') {q['update_records']:,} รายการ ({q['update_share']*100:.1f}%); พิกัดไม่ถูกต้อง/นอกประเทศ {q['invalid_geo_records']:,} รายการ

## เริ่มต้นอ่าน
- **UI + กราฟความรู้:** เปิด [`ui/index.html`](ui/index.html) ได้ทันทีในเบราว์เซอร์ (ไม่ต้องติดตั้งหรือรันเซิร์ฟเวอร์)
- มนุษย์: [wiki/index.md](wiki/index.md) → เลือกเสา หรือ [wiki/datasets/incidents-2026/overview.md](wiki/datasets/incidents-2026/overview.md)
- LLM: [llms.txt](llms.txt) → [wiki/index.md](wiki/index.md)
- AI agent ที่ดูแลต่อ: [AGENTS.md](AGENTS.md)

## UI (static web app)
`ui/index.html` เป็น static web app (ไม่ต้อง build/ไม่ต้องต่อเน็ต) ประกอบด้วย
- **โหมดเอกสาร (ค่าเริ่มต้น):** อ่านวิกิทั้งหมดแบบ Markdown, sidebar สำรวจหน้า, ค้นหาทั่วทั้งวิกิ (Ctrl+K), ท้ายหน้าบอกผู้ตรวจทานและลิงก์แจ้งแก้ไข — กราฟและแผง context ด้านขวาซ่อนไว้เป็นค่าเริ่มต้น
- **โหมดแดชบอร์ด (ECharts + แผนที่):** เปิดได้ที่ `#/dashboard` — KPI การ์ด, แนวโน้มรายเดือนแบบ stacked bar, สัดส่วนประเภท (donut), **แผนที่จังหวัดไทยแบบ choropleth**, จังหวัดสูงสุด Top 12, รายงานรายวัน + เฉลี่ย 7 วัน, heatmap วัน×ชั่วโมง, hotspot Top 12, การ์ดคุณภาพข้อมูล/ข้อจำกัด — รองรับธีมมืด/สว่างและหน้าจอแคบ
- **โหมดกราฟความรู้ (Obsidian-style):** เปิดได้ที่ `#/graph` — force-directed graph ของทุกหน้า, ซูม/แพน/ลากโหนด, กรองตามหมวด (ดัชนี/เกี่ยวกับ iTIC/เครื่องมือและมาตรฐาน/กรณีศึกษา/ชุดข้อมูล/ประเภท/จังหวัด/เดือน)
- ข้อมูลที่ UI ใช้ (หน้า + ลิงก์ + สถิติ + ข้อมูลแดชบอร์ด/แผนที่) สร้างอัตโนมัติที่ `ui/data.js` โดย `scripts/build_wiki.py` (`build_dashboard_payload`) — ทุกตัวเลขในแดชบอร์ดเป็นจำนวนรายงานหลัง dedupe ด้วย `eid` ไม่ใช่จำนวนเหตุการณ์จริง และ `stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที (ข้อจำกัดฉบับเต็ม: [wiki/datasets/incidents-2026/overview.md](wiki/datasets/incidents-2026/overview.md))
- เปิดผ่าน local server ก็ได้: `python -m http.server 8080` แล้วไปที่ `http://localhost:8080/ui/`
- **Deploy (static):** push ขึ้น GitHub repo สาธารณะ (`.gitignore` ตัดข้อมูลดิบ `data/incidents/*.csv` และ `derived/` ที่มี PII/ไฟล์ใหญ่แล้ว — อีเมลผู้รายงานในหน้ารายงานถูก mask ก่อน publish) แล้วต่อ **Cloudflare Pages** (หรือ Netlify): Build command เว้นว่าง, Build output directory = `ui` — `ui/_headers` ตั้ง cache ให้แล้ว; ใช้ hash routing จึงไม่ต้องมี rewrite rule

## โครงสร้างโปรเจกต์
```text
data/incidents/event2026.csv          # raw (symlink) — ห้ามแก้
scripts/build_wiki.py                 # ETL + dataset pages + ui/data.js
scripts/data/thailand_provinces.geojson
scripts/data/geocodes/                    # provinces.csv (77 จังหวัด) + areas.csv (อำเภอ/ตำบล) — ตารางอ้างอิง ไม่มี PII
ui/
  index.html styles.css app.js        # static UI (reader + Obsidian-like graph + dashboard)
  vendor/                             # d3.min.js, marked.min.js, echarts.min.js (bundled)
  data.js                             # generated: pages + link graph + summary + charts (dashboard/map)
derived/
  incidents_clean.parquet             # ตารางหลัก {meta['records']:,} แถว
  incidents_clean.csv.gz
  stats.json                          # ค่าสรุปทั้งหมด
  geocodes.parquet  geocodes.csv.gz   # ตารางรหัส geocode จังหวัด/อำเภอ/ตำบล
  README.md
wiki/
  index.md                            # หน้าแรก iTIC Wiki (generated)
  about/                              # เขียนมือ: index, guide, glossary, organization
  knowledge/                          # เครื่องมือและมาตรฐาน (เขียนมือ): index, drrs, thairap, digital-twin-sumo, data-sources, accidents-api, rais, lively
  topics/                             # กรณีศึกษา (เขียนมือ): index, bma-blackspots, highway-4-km151, flood-sep-oct-2026, flood-scan-gps, traffic-scan-tedss
  datasets/
    index.md                          # เขียนมือ
    incidents-2026/                   # generated: index, overview, schema, hotspots, queries, types/, provinces/, months/
    accidents-api/blackspots.md       # เขียนมือ
  sources.md  log.md  notes/
llms.txt  AGENTS.md  README.md
```

## สร้างใหม่
```bash
pip install pandas numpy geopandas pyarrow
python scripts/build_wiki.py
# หรือระบุไฟล์อื่น
python scripts/build_wiki.py --input data/incidents/event2026.csv
```
สคริปต์จะเขียนทับหน้า generated (`wiki/index.md`, `wiki/datasets/incidents-2026/**`, `wiki/sources.md`), `derived/`, `ui/data.js`, `README.md`, `llms.txt`, `AGENTS.md` และเพิ่มบันทึกใน `wiki/log.md` — **ไม่แตะ** หน้าเขียนมือ (`wiki/about/`, `wiki/knowledge/`, `wiki/topics/`, `wiki/datasets/index.md`, `wiki/datasets/accidents-api/`, `wiki/notes/`) และไฟล์ static `ui/index.html`, `ui/app.js`, `ui/styles.css`

## ข้อจำกัดสำคัญ (อ่านก่อนใช้ตัวเลข)
ข้อจำกัดฉบับเต็มอยู่ที่ [wiki/datasets/incidents-2026/overview.md](wiki/datasets/incidents-2026/overview.md) เท่านั้น — หน้าอื่นลิงก์มาที่นี่
1. **จำนวนรายงาน ≠ จำนวนเหตุการณ์จริง** — หนึ่งเหตุการณ์มีหลายรายการได้ (รายงานใหม่ + 'คืบหน้า') และข้อมูลไม่ได้สุ่มตัวอย่าง
2. **`stop` ส่วนใหญ่เป็นค่าเริ่มต้น 60 นาที** — ใช้ `start` วิเคราะห์เวลาและอย่าตีความ `duration_min` เป็นระยะเวลาจริง
3. ข้อมูลครอบคลุม ม.ค.–พ.ย. 2026 เท่ากับ 11 เดือน (ไม่ครบปี)
4. จังหวัดมาจาก spatial join กับขอบเขตจังหวัดแบบ simplified; {q['unknown_province_records']:,} รายการระบุจังหวัดไม่ได้
5. รหัสประเภท/ชื่อประเภทและ hotspot อนุมานจากข้อความในหัวเรื่องอัตโนมัติ รหัส 1–15 เทียบกับ `scripts/data/event_code.csv` ได้
6. ตัวเลขจากชุดข้อมูลคนละชุด (เช่น event2026 กับ Accidents API หรือ HAIMS) ห้ามนำมาบวกกัน

## ข้อมูลเชิงเครื่อง การ build และการ commit
- ไฟล์วิเคราะห์: `derived/incidents_clean.parquet` (1 แถว/1 `eid`), `derived/incidents_clean.csv.gz`, `derived/stats.json`, `derived/geocodes.parquet` + `.csv.gz` (ตารางรหัส จังหวัด/อำเภอ/ตำบล จาก `scripts/data/geocodes/`) — ทั้งหมดไม่ commit
- ตัวเลขเฉพาะเจาะจง: query parquet ด้วย DuckDB/pandas ตาม [wiki/datasets/incidents-2026/queries.md](wiki/datasets/incidents-2026/queries.md) แทนการบวกมือ
- สร้างใหม่: `python scripts/build_wiki.py` หรือ `python scripts/build_wiki.py --input path/to.csv` (เขียนทับหน้า generated, `derived/`, `ui/data.js`, `README.md`, `llms.txt`, `AGENTS.md` และเพิ่ม `wiki/log.md`)
- **ห้าม commit** `data/incidents/*.csv` หรือ `derived/` — มีอีเมลผู้รายงาน (PII) และไฟล์ใหญ่ `.gitignore` ตัดไว้แล้ว; ข้อมูลภายในที่ยังไม่เผยแพร่เก็บใน `private/` (ignored)
- หน้าเขียนมือ (`about/`, `knowledge/`, `topics/`, `datasets/index.md`, `datasets/accidents-api/`) แก้ได้โดยตรง ต้องมี `generated: false`, `pillar`, `reviewer` และส่วนผู้ตรวจทาน/แจ้งแก้ไขท้ายหน้า; ห้าม hardcode ตัวเลขในหน้าวิกิ
- หน้าเครื่องมือ/มาตรฐานต้องมีสรุปภาษาเรียบง่าย 3 บรรทัดก่อนรายละเอียด/สูตร
- กติกา AI agent: [AGENTS.md](AGENTS.md)
"""
    write_text(ROOT / "README.md", text)


# --------------------------------------------------------------------------
# UI data (ui/data.js) — markdown pages + link graph for the static web UI
# --------------------------------------------------------------------------
UI_CORE_LABELS = {
    "index.md": "iTIC Wiki",
    "about/index.md": "เกี่ยวกับ iTIC Wiki",
    "about/guide.md": "วิธีใช้วิกิและการถามคำถาม",
    "about/glossary.md": "คำศัพท์และตัวย่อ",
    "about/organization.md": "มูลนิธิ iTIC",
    "knowledge/index.md": "เครื่องมือและมาตรฐาน",
    "knowledge/drrs.md": "DRRS — ทฤษฎีและวิธีใช้",
    "knowledge/thairap.md": "ThaiRAP — Star Rating และผลประเมินของกรมทางหลวง",
    "knowledge/digital-twin-sumo.md": "Digital Twin และ SUMO",
    "knowledge/data-sources.md": "ชุดข้อมูลเปิด ฟีด และมาตรฐาน",
    "knowledge/accidents-api.md": "iTIC Accidents API",
    "knowledge/rais.md": "RAIS — ระบบบริหารความปลอดภัยทางถนน",
    "knowledge/lively.md": "iTIC Lively — ความเร็วและปริมาณรถจาก probe",
    "topics/index.md": "กรณีศึกษา",
    "topics/bma-blackspots.md": "การแก้จุดเสี่ยงของกรุงเทพมหานคร",
    "topics/highway-4-km151.md": "กรณีศึกษา ทล.4 กม. 151+500",
    "topics/flood-sep-oct-2026.md": "กรณีศึกษาน้ำท่วม ก.ย.–ต.ค. 2569",
    "topics/flood-scan-gps.md": "Flood scan — ตรวจจับน้ำท่วมบนถนนจากข้อมูล GPS",
    "topics/traffic-scan-tedss.md": "Traffic Intelligence Portal (TEDSS) — วิเคราะห์สภาพจราจรและคอขวด 4 จังหวัด",
    "datasets/index.md": "ชุดข้อมูลและผลวิเคราะห์",
    "datasets/incidents-2026/index.md": "ชุดข้อมูลรายงานเหตุการณ์ 2569",
    "datasets/incidents-2026/overview.md": "ภาพรวม",
    "datasets/incidents-2026/schema.md": "Schema / นิยาม",
    "datasets/incidents-2026/hotspots.md": "Hotspots",
    "datasets/incidents-2026/queries.md": "คู่มือ Query",
    "datasets/incidents-2026/types/index.md": "ประเภททั้งหมด",
    "datasets/incidents-2026/provinces/index.md": "จังหวัดทั้งหมด",
    "datasets/incidents-2026/months/index.md": "เดือนทั้งหมด",
    "datasets/accidents-api/blackspots.md": "จุดเสี่ยงจาก Accidents API",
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


MONTH_AXIS_TH = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
                 "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]


def build_dashboard_payload(df: pd.DataFrame, stats: dict) -> dict:
    """Aggregates for the dashboard view (charts + province map)."""
    meta = stats["meta"]
    quality = stats["quality"]
    total = int(len(df))

    types = [
        {"code": int(t["code"]), "slug": t["slug"], "th": t["th"], "en": t["en"],
         "records": int(t["records"]), "share": float(t["share"])}
        for t in sorted(stats["by_type"], key=lambda x: (-x["records"], x["code"]))
    ]

    # Monthly trend, stacked by top-6 types + "อื่น ๆ"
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

    # Weekday (0=จันทร์) x hour heatmap
    wh = (df.groupby(["weekday_num", "hour"]).size().unstack(fill_value=0)
            .reindex(index=range(7), columns=range(24), fill_value=0))
    weekday_hour = {
        "days": list(WEEKDAY_TH),
        "hours": list(range(24)),
        "values": [[int(v) for v in row] for row in wh.values.tolist()],
        "max": int(wh.values.max()) if wh.size else 0,
    }

    # Daily series + centered 7-day rolling mean
    daily_counts = df.groupby("start_date").size()
    full_days = pd.date_range(start=str(df["start_date"].min()),
                              end=str(df["start_date"].max()), freq="D").strftime("%Y-%m-%d")
    daily_series = daily_counts.reindex(full_days, fill_value=0).astype(int)
    roll7 = daily_series.rolling(7, center=True, min_periods=1).mean()
    daily_out = [{"d": d, "n": int(daily_series[d]), "r": round(float(roll7[d]), 1)} for d in full_days]

    hotspots_out = [
        {"name": f'{h["hotspot"]} ({PROVINCE_META[h["top_province"]][0] if h["top_province"] in PROVINCE_META else UNKNOWN_TH})', "records": int(h["records"]),
         "typeCode": int(h["top_type_code"]) if h.get("top_type_code") is not None else None,
         "typeTh": TYPE_META[int(h["top_type_code"])]["th"] if h.get("top_type_code") is not None else ""}
        for h in stats["top_hotspots"][:15]
    ]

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
        "hotspotEmpty": int(quality["hotspot_empty_records"]),
    }

    passability = [{"label": k, "records": int(v)}
                   for k, v in quality["flood_passability"].items()]

    return {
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
        "unknownProvince": unknown_province,
        "geojson": {"type": "FeatureCollection", "features": map_features},
    }


def append_generated_footers() -> None:
    """เพิ่มชื่อผู้ตรวจทาน/ช่องทางแจ้งแก้ไขท้ายหน้าสร้างอัตโนมัติ (ยกเว้น sources/log)."""
    targets = [WIKI / "index.md", *sorted(DATASET_DIR.rglob("*.md"))]
    for path in targets:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if "ผู้ตรวจทาน:" in text:
            continue
        write_text(path, text.rstrip("\n") + "\n" + review_footer())


def write_ui_data(stats: dict, df: pd.DataFrame) -> None:
    import posixpath
    from urllib.parse import unquote

    wiki_files = sorted(p for p in WIKI.rglob("*.md")
                        if not p.relative_to(WIKI).as_posix().startswith("notes/")
                        and p.relative_to(WIKI).as_posix() not in ("sources.md", "log.md"))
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
        if pid == "index.md":
            category = "index"
        elif pid.startswith("about/"):
            category = "about"
        elif pid.startswith("knowledge/"):
            category = "knowledge"
        elif pid.startswith("topics/"):
            category = "topic"
        elif pid.startswith(f"datasets/{DATASET_SLUG}/types/"):
            category = "type"
        elif pid.startswith(f"datasets/{DATASET_SLUG}/provinces/"):
            category = "province"
        elif pid.startswith(f"datasets/{DATASET_SLUG}/months/"):
            category = "month"
        elif pid.startswith("datasets/"):
            category = "dataset"
        else:
            category = "core"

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
        else:
            label = heading or pid

        if category == "type":
            subtitle = f"รหัส {fm.get('code', '')} · {fm.get('title_en', '')}".strip(" ·")
        elif category == "province":
            subtitle = f"{fm.get('province_en', '')} · {fm.get('region_th', '')}".strip(" ·")
        elif category == "month":
            subtitle = str(fm.get("month", ""))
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

        meta = {k: fm.get(k) for k in ("page_type", "pillar", "status", "code", "slug", "title_th", "title_en",
                                       "province_th", "province_en", "region_th", "month",
                                       "month_th", "records", "updated", "generated", "source", "reviewer")
                if k in fm}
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
            "firstStart": meta["first_start"],
            "lastStart": meta["last_start"],
            "defaultStopShare": quality["default_stop_share"],
            "updateShare": quality["update_share"],
        },
        "graph": {"nodes": graph_nodes, "links": graph_links},
        "pages": pages,
        "charts": build_dashboard_payload(df, stats),
    }
    js = "window.WIKI_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    js = js.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    write_text(ROOT / "ui" / "data.js", js)


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="Build iTIC traffic LLM wiki from incident CSV")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="path to event CSV")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    input_path: Path = args.input.resolve()
    if not input_path.exists():
        print(f"ไม่พบไฟล์ input: {input_path}", file=sys.stderr)
        return 1

    # ensure metadata covers all geojson provinces
    df, raw_meta = prepare(input_path)
    stats = build_stats(df, raw_meta, input_path)

    # geocode reference (จังหวัด/อำเภอ/ตำบล) — validate + derived outputs
    geocodes = load_geocodes()
    stats["meta"]["geocodes"] = {
        "source": "scripts/data/geocodes/{provinces,areas}.csv",
        "provinces": int((geocodes["level"] == "province").sum()),
        "districts": int((geocodes["level"] == "district").sum()),
        "subdistricts": int((geocodes["level"] == "subdistrict").sum()),
        "rows": int(len(geocodes)),
    }

    # derived outputs
    DERIVED.mkdir(parents=True, exist_ok=True)
    out_cols = [
        "eid", "title", "title_en", "description", "description_en",
        "latitude", "longitude", "type", "type_th", "type_en", "type_slug",
        "start", "stop", "contributor",
        "province_th", "province_en", "region_th", "province_slug",
        "duration_min", "duration_known_min", "stop_is_default", "passability", "is_update",
        "start_date", "month", "hour", "weekday_num", "weekday_th",
        "title_place", "hotspot", "hotspot_site", "incident_id", "geo_valid",
    ]
    out_df = df[out_cols].copy()
    out_df.to_parquet(DERIVED / "incidents_clean.parquet", index=False)
    out_df.to_csv(DERIVED / "incidents_clean.csv.gz", index=False, encoding="utf-8", compression="gzip")
    geocodes.to_parquet(DERIVED / "geocodes.parquet", index=False)
    geocodes.to_csv(DERIVED / "geocodes.csv.gz", index=False, encoding="utf-8", compression="gzip")
    write_text(DERIVED / "stats.json", json.dumps(stats, ensure_ascii=False, indent=2))

    # wiki outputs
    WIKI.mkdir(parents=True, exist_ok=True)
    (WIKI / "notes").mkdir(exist_ok=True)
    notes_readme = WIKI / "notes" / "README.md"
    if not notes_readme.exists():
        write_text(notes_readme, "# notes/\n\nโฟลเดอร์นี้สำหรับบันทึกที่มนุษย์/AI เขียนเอง (ไม่ถูกเขียนทับโดย `scripts/build_wiki.py`)\n")

    write_type_pages(df, stats)
    write_province_pages(df, stats)
    write_month_pages(df, stats)
    write_hotspots_page(stats)
    write_overview(df, stats)
    write_schema_page(stats, geocodes)
    write_queries_page(stats)
    write_sources_page(stats, input_path)
    write_index(stats)
    write_dataset_index(stats)
    write_derived_readme(stats)
    write_llms_txt(stats)
    write_agents_md(stats)
    write_readme(stats)
    write_log(stats)
    append_generated_footers()
    write_ui_data(stats, df)

    if not args.quiet:
        print(f"OK: {raw_meta['raw_rows']:,} raw rows -> {raw_meta['records']:,} records")
        print(f"derived: {DERIVED}")
        print(f"wiki   : {WIKI} ({len(list(WIKI.rglob('*.md')))} md files)")
        print(f"ui     : {ROOT / 'ui' / 'index.html'} (data: ui/data.js)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
