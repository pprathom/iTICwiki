#!/usr/bin/env python3
"""Fetch ranked blackspots (log in, aggregates only) into wiki/knowledge/blackspots.md"""
import getpass
import html
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

BASE = "https://api.iticfoundation.org/accidents"
OUT = Path(__file__).resolve().parent.parent / "wiki" / "knowledge" / "blackspots.md"


TOKEN = None


def call(path, form=None):
    headers = {"User-Agent": "iTICwiki/1.0", "Accept": "application/json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = urllib.parse.urlencode(form).encode() if form else None
    req = urllib.request.Request(BASE + path, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{path}: HTTP {e.code} {e.reason}")
    if not body.get("success") or not body.get("data"):
        raise SystemExit(f"{path}: {body.get('message') or 'no data'}")
    return body["data"]


def get(path):
    return call(path)


def login():
    """Credentials come from the environment or a prompt; never stored in files."""
    global TOKEN
    user = os.environ.get("ITIC_API_USER") or input("iTIC API username: ")
    password = os.environ.get("ITIC_API_PASS") or getpass.getpass("iTIC API password: ")
    TOKEN = call("/auth/login", {"user": user, "pass": password})["access_token"]


def cell(v):  # API text is untrusted
    s = re.sub(r"\s+", " ", "" if v is None else str(v)).strip()
    s = html.escape(s, quote=False)
    return re.sub(r"([\\\[\]|`*_])", r"\\\1", s)


def main(limit=50):
    login()
    clusters = get("/cluster/get_list")
    c = next((x for x in clusters if x.get("is_default")), clusters[0])
    rows = get(f"/blackspot/get_list?id={int(c['id'])}&order_type_id=1&limit={limit}")
    lines = ["---", 'page_type: "knowledge"', "generated: true", f'updated: "{date.today()}"', "---", "",
             "# จุดเสี่ยงจาก Accidents API", "",
             f"ชุดวิเคราะห์: {cell(c.get('name'))} (ข้อมูล {cell(c.get('start_date'))} ถึง {cell(c.get('end_date'))}) เรียงตามจำนวนอุบัติเหตุ", "",
             "| อันดับ | ถนน | จุดสังเกต | อำเภอ | อุบัติเหตุ | เสียชีวิต | บาดเจ็บ |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        lines.append("| " + " | ".join(cell(r.get(k)) for k in
                     ("rank", "road_name", "sub_name", "district", "total", "death", "injured")) + " |")
    lines += ["", f"ที่มา: iTIC Accidents API ดึงเมื่อ {date.today()}", "",
              "- [ความรู้และแหล่งข้อมูลทั้งหมด](index.md)", "- [คู่มือ API](accidents-api.md)", ""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"OK: {len(rows)} blackspots -> {OUT}")


if __name__ == "__main__":
    main()
