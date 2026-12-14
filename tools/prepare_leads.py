#!/usr/bin/env python3
"""Turn a gosom scraper CSV into a review sheet, then into a Sellbird import.

Step 1, review:
    python3 tools/prepare_leads.py review output/results-XXXX.csv
  writes output/leads-review.csv: one row per open UK business, deduplicated,
  with a likely_ltd guess from the name and empty columns for you to fill:
  ltd_confirmed (yes/no, check Companies House), company_number, tps_checked.

Step 2, sellbird:
    python3 tools/prepare_leads.py sellbird output/leads-review.csv
  writes output/sellbird-import.csv with only rows where ltd_confirmed is
  "yes" and there is an email. Sole traders and partnerships are left out,
  because PECR needs their consent before a marketing email.

Standard library only.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

UK_POSTCODE = re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b", re.I)
LTD_WORDS = re.compile(r"\b(ltd|limited|plc|llp)\b\.?", re.I)
EMAIL = re.compile(r"^[^@\s,;<>]+@[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.[a-z]{2,63}$", re.I)

REVIEW_COLUMNS = [
    "business", "category", "city", "postcode", "website", "phone", "email",
    "other_emails", "rating", "reviews", "maps_link",
    "likely_ltd", "ltd_confirmed", "company_number", "tps_checked", "notes",
]


def _address(row: dict) -> dict:
    raw = row.get("complete_address") or ""
    try:
        data = json.loads(raw) if raw else {}
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def _is_uk(row: dict, addr: dict) -> bool:
    country = (addr.get("country") or "").upper()
    if country in {"GB", "UK", "UNITED KINGDOM"}:
        return True
    return bool(UK_POSTCODE.search(row.get("address") or ""))


def _emails(row: dict) -> list[str]:
    seen, out = set(), []
    for part in re.split(r"[,\s;]+", row.get("emails") or ""):
        e = part.strip().strip("[]\"'").lower()
        if e and EMAIL.match(e) and e not in seen:
            seen.add(e)
            out.append(e)
    return out


def review(src: Path, dst: Path) -> None:
    rows, seen = [], set()
    skipped = {"not_uk": 0, "closed": 0, "duplicate": 0}
    with src.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            key = row.get("place_id") or row.get("cid") or row.get("link")
            if key in seen:
                skipped["duplicate"] += 1
                continue
            seen.add(key)
            status = (row.get("status") or "").lower()
            if "closed" in status:
                skipped["closed"] += 1
                continue
            addr = _address(row)
            if not _is_uk(row, addr):
                skipped["not_uk"] += 1
                continue
            emails = _emails(row)
            pc = addr.get("postal_code") or ""
            if not pc:
                m = UK_POSTCODE.search(row.get("address") or "")
                pc = m.group(0).upper() if m else ""
            name = row.get("title") or ""
            rows.append({
                "business": name,
                "category": row.get("category") or "",
                "city": addr.get("city") or "",
                "postcode": pc,
                "website": row.get("website") or "",
                "phone": row.get("phone") or "",
                "email": emails[0] if emails else "",
                "other_emails": ", ".join(emails[1:]),
                "rating": row.get("review_rating") or "",
                "reviews": row.get("review_count") or "",
                "maps_link": row.get("link") or "",
                "likely_ltd": "yes" if LTD_WORDS.search(name) else "check",
                "ltd_confirmed": "",
                "company_number": "",
                "tps_checked": "",
                "notes": "",
            })
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REVIEW_COLUMNS)
        w.writeheader()
        w.writerows(rows)
    with_email = sum(1 for r in rows if r["email"])
    likely = sum(1 for r in rows if r["likely_ltd"] == "yes")
    print(f"{len(rows)} UK businesses -> {dst}")
    print(f"  with an email: {with_email}; name says Ltd/Limited/LLP/PLC: {likely}")
    print(f"  skipped: {skipped}")
    print("Next: confirm ltd_confirmed=yes on Companies House, then run the 'sellbird' step.")


def to_sellbird(src: Path, dst: Path) -> None:
    out, left_out = [], 0
    with src.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if (row.get("ltd_confirmed") or "").strip().lower() != "yes" or not row.get("email"):
                left_out += 1
                continue
            out.append({
                "email": row["email"],
                "company": row.get("business") or "",
                "phone": row.get("phone") or "",
            })
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["email", "company", "phone"])
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} confirmed limited companies with an email -> {dst}")
    print(f"  left out (not confirmed Ltd, or no email): {left_out}")


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in {"review", "sellbird"}:
        print(__doc__)
        return 2
    src = Path(argv[2])
    if argv[1] == "review":
        review(src, Path("output/leads-review.csv"))
    else:
        to_sellbird(src, Path("output/sellbird-import.csv"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
