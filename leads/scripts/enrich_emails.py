#!/usr/bin/env python3
"""Fill the `emails` column of a gmaps CSV for Ltd/Limited/LLP/PLC-named businesses only.
Fetches the listed website plus up to 3 same-site contact/about links (10s timeout, 1 MiB cap)
and collects addresses on that site's own domain or published as mailto: links.
Usage: enrich_emails.py raw.csv   (rewrites the file in place)"""
import csv, re, sys, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

LTD = re.compile(r"\b(ltd|limited|llp|plc)\b", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
BAD_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".css", ".js")
HDR = {"User-Agent": "Mozilla/5.0 (compatible; TrueQuoteResearch)"}


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=10) as r:
            if "html" not in r.headers.get("Content-Type", "html"):
                return ""
            return r.read(1 << 20).decode("utf-8", "ignore")
    except Exception:
        return ""


def emails_from(html):
    html = html.replace("&#64;", "@").replace("[at]", "@").replace("(at)", "@")
    return {e.lower().rstrip(".") for e in EMAIL.findall(html) if not e.lower().endswith(BAD_EXT)}


def find(site):
    host = urllib.parse.urlparse(site).netloc.lower().removeprefix("www.")
    html = get(site)
    found = emails_from(html)
    if not found:
        links = re.findall(r'href=["\']([^"\']+)["\']', html, re.I)
        pages = [urllib.parse.urljoin(site, l) for l in links if re.search(r"contact|about", l, re.I)]
        for p in [p for p in dict.fromkeys(pages) if urllib.parse.urlparse(p).netloc.lower().removeprefix("www.") == host][:3]:
            found = emails_from(get(p))
            if found:
                break
    keep = sorted(e for e in found if e.split("@")[1].removeprefix("www.").endswith(host.split(":")[0]) or e.split("@")[1] == host)
    return keep or sorted(found)[:1]


def main(path):
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    cols = list(rows[0])
    todo = [r for r in rows if r.get("website") and LTD.search(r["title"]) and not r["emails"].strip("[] ")]
    with ThreadPoolExecutor(6) as ex:
        for r, e in zip(todo, ex.map(lambda r: find(r["website"]), todo)):
            r["emails"] = ",".join(e)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(rows)
    print(f"enriched {len(todo)} Ltd-named sites, {sum(1 for r in todo if r['emails'])} with an email")

main(sys.argv[1])
