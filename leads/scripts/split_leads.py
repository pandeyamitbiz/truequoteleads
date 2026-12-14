#!/usr/bin/env python3
"""Split a gmaps-scraper CSV into UK-compliant outreach lists.

Rules encoded here (PECR / UK GDPR, see COMPLIANCE.md):
  * Cold EMAIL only to limited companies (Ltd / Limited / LLP / PLC). Sole traders
    and partnerships are "individual subscribers" and need prior consent.
  * Personal-mailbox domains (gmail, hotmail ...) are never treated as corporate.
  * Phone numbers are never called from this list: every one is marked
    tps_checked=no until screened against the TPS/CTPS register.

Entity status is inferred from the business name, which is a heuristic: a Ltd
company often trades under a name without "Ltd". Set COMPANIES_HOUSE_API_KEY to
confirm candidates against the Companies House register (free key); anything
not confirmed stays out of the email list.

Outputs (next to the input file):
  email_candidates.csv   limited company + corporate address -> may go to Sellbird
  review_unknown.csv     legal form unknown -> NO cold email; research by hand
  call_list_tps_pending.csv  phones to screen against TPS/CTPS before any call
"""
import base64
import csv
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

LTD_RE = re.compile(r"\b(ltd|limited|llp|plc|l\.t\.d)\b\.?", re.I)
PERSONAL_DOMAINS = {
    "gmail.com", "googlemail.com", "hotmail.com", "hotmail.co.uk", "outlook.com",
    "live.com", "live.co.uk", "yahoo.com", "yahoo.co.uk", "icloud.com", "me.com",
    "aol.com", "btinternet.com", "sky.com", "talktalk.net", "virginmedia.com",
}
OK_TYPES = {"ltd", "llp", "plc", "private-limited-guarant-nsc",
            "private-limited-guarant-nsc-limited-exemption", "private-unlimited"}


def first_corporate_email(cell: str) -> str:
    for raw in re.split(r"[,;\s|]+", cell or ""):
        raw = raw.strip().strip("[]\"'")
        if "@" not in raw:
            continue
        if raw.split("@")[-1].lower() not in PERSONAL_DOMAINS:
            return raw.lower()
    return ""


def companies_house_active(name: str, key: str) -> str:
    """Return the company number if an ACTIVE limited company matches, else ''."""
    q = urllib.parse.urlencode({"q": name, "items_per_page": 3})
    req = urllib.request.Request(
        f"https://api.company-information.service.gov.uk/search/companies?{q}",
        headers={"Authorization": "Basic " + base64.b64encode(f"{key}:".encode()).decode()},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            items = json.load(r).get("items", [])
    except Exception as exc:  # network blocked, rate limit, bad key: fail closed
        print(f"  companies house lookup failed ({exc}); leaving unconfirmed", file=sys.stderr)
        return ""
    norm = lambda s: re.sub(r"[^a-z0-9]", "", LTD_RE.sub("", s.lower()))
    for it in items:
        if (it.get("company_status") == "active" and it.get("company_type") in OK_TYPES
                and norm(it.get("title", "")) == norm(name)):
            return it.get("company_number", "")
    return ""


def main(path: str) -> None:
    src = Path(path)
    out = src.parent
    ch_key = os.environ.get("COMPANIES_HOUSE_API_KEY", "")
    emails, unknown, calls, seen = [], [], [], set()

    with src.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            key = row.get("place_id") or row.get("cid") or row.get("link")
            if key in seen:
                continue
            seen.add(key)
            name = (row.get("title") or "").strip()
            base = {
                "company": name, "category": row.get("category", ""),
                "address": row.get("address", ""), "website": row.get("website", ""),
                "rating": row.get("review_rating", ""), "reviews": row.get("review_count", ""),
                "maps_link": row.get("link", ""),
            }
            email = first_corporate_email(row.get("emails", ""))
            is_ltd = bool(LTD_RE.search(name))
            number = ""
            if is_ltd and ch_key and email:
                number = companies_house_active(name, ch_key)
                time.sleep(0.6)  # CH limit: 600 requests / 5 min
            if is_ltd and email and (number or not ch_key):
                emails.append({**base, "email": email, "companies_house_no": number,
                               "ch_verified": "yes" if number else "NO - verify before sending",
                               "email_source": "company website via gmaps-scraper"})
            else:
                why = ("no corporate email found" if is_ltd else
                       "no Ltd/Limited/LLP/PLC in name: possible sole trader, NO cold email")
                unknown.append({**base, "email_found": email, "reason": why})
            if row.get("phone"):
                calls.append({**base, "phone": row["phone"], "legal_form_guess": "ltd" if is_ltd else "unknown",
                              "tps_checked": "no", "ctps_checked": "no", "ok_to_call": "NO - screen first"})

    for fname, rows in (("email_candidates.csv", emails), ("review_unknown.csv", unknown),
                        ("call_list_tps_pending.csv", calls)):
        if not rows:
            (out / fname).write_text("")
            continue
        with (out / fname).open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print(f"{len(seen)} unique businesses -> {len(emails)} email candidates (Ltd), "
          f"{len(unknown)} held for review, {len(calls)} phones pending TPS/CTPS")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
