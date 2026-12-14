"""
Download every IT Portfolio data feed from itdashboard.gov and archive it.

OMB announced in April 2026 that it's sunsetting the IT Dashboard and hasn't given a
date, so the first job is to get a dated copy of everything.

The Data Feeds page (https://itdashboard.gov/data-feeds) is a Drupal form. There's no
bulk download URL; you get the CSV back as the response to a form POST. So the script
loads the page once to get a session cookie and the form's hidden form_build_id, then
posts the form once per feed with agency = "000" (Government-wide).

Writes, for a pull on date YYYYMMDD:
  data/raw/itdb_<feed>_<YYYYMMDD>.csv         the file exactly as the site sent it
  data/raw/MANIFEST_<YYYYMMDD>.csv            rows, columns, bytes and SHA-256 per file
  data/raw/itdashboard_snapshot_<YYYYMMDD>.zip   everything above, to keep outside GitHub

Usage:
  python scripts/pull_itdashboard.py              # all 12 feeds
  python scripts/pull_itdashboard.py projects     # just the feeds you name
"""

import csv
import datetime as dt
import hashlib
import io
import re
import sys
import time
import zipfile
from pathlib import Path

import requests

FORM_URL = "https://itdashboard.gov/data-feeds"

# Every option in the "IT Portfolio" data-source dropdown as of 2026-12-14.
FEEDS = [
    "it_portfolio",                       # one row per investment
    "it_portfolio_cost_pools",
    "it_portfolio_it_towers",
    "it_portfolio_cost_pools_it_towers",  # the biggest one, about 110 MB
    "it_portfolio_funding_sources",
    "budget_account_summary",
    "cio_evaluation_history",             # every CIO risk rating, 2017 on
    "contracts_report",
    "projects",                           # planned vs actual cost and dates per project
    "op_analysis",
    "performance",
    "performance_actual",
]

# Portfolio rule: every pull script lists the columns it drops before writing to disk.
# These feeds are federal agencies only, so there's nothing to drop here.
DROP_COLUMNS: list[str] = []

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
HEADERS = {"User-Agent": "federal-it-risk-ratings (public data archive script)"}


def get_form_build_id(session: requests.Session) -> str:
    html = session.get(FORM_URL, headers=HEADERS, timeout=60).text
    m = re.search(r'name="form_build_id" value="([^"]+)"', html)
    if not m:
        raise RuntimeError("Couldn't find form_build_id. The page layout may have changed.")
    return m.group(1)


def pull_feed(session: requests.Session, build_id: str, feed: str) -> bytes:
    form = {
        "domain": "it_portfolio",
        "it_portfolio": feed,
        "agency[]": "000",          # Government-wide
        "agency_dummy": "000",
        "form_build_id": build_id,
        "form_id": "data_feeds_form",
        "op": "CSV",
    }
    r = session.post(FORM_URL, data=form, headers=HEADERS, timeout=600)
    r.raise_for_status()
    if "attachment" not in (r.headers.get("content-disposition") or ""):
        raise RuntimeError(f"{feed}: got a web page back instead of a file.")
    return r.content


def describe(raw: bytes) -> tuple[int, int]:
    """Row and column count, parsed properly (comments contain line breaks)."""
    csv.field_size_limit(sys.maxsize)
    reader = csv.reader(io.StringIO(raw.decode("utf-8", errors="replace")))
    header = next(reader)
    return sum(1 for _ in reader), len(header)


def main(feeds: list[str]) -> None:
    stamp = dt.date.today().strftime("%Y%m%d")
    RAW.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    build_id = get_form_build_id(session)
    manifest, files = [], []

    for feed in feeds:
        t0 = time.time()
        raw = pull_feed(session, build_id, feed)
        path = RAW / f"itdb_{feed}_{stamp}.csv"
        path.write_bytes(raw)
        files.append(path)
        rows, cols = describe(raw)
        manifest.append({
            "file": path.name, "feed": feed, "rows": rows, "columns": cols,
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "source": f"{FORM_URL} (agency=000 Government-wide, CSV)", "pulled_utc": stamp,
        })
        print(f"{feed:36s} {rows:>9,} rows {len(raw)/1e6:7.1f} MB {time.time()-t0:5.1f}s")

    man_path = RAW / f"MANIFEST_{stamp}.csv"
    with open(man_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest[0]))
        w.writeheader()
        w.writerows(manifest)

    zip_path = RAW / f"itdashboard_snapshot_{stamp}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files + [man_path]:
            z.write(p, arcname=f"itdashboard_{stamp}/{p.name}")
    print(f"\nWrote {len(files)} files and {zip_path.name} to {RAW}")


if __name__ == "__main__":
    asked = sys.argv[1:] or FEEDS
    bad = sorted(set(asked) - set(FEEDS))
    if bad:
        sys.exit(f"Unknown feed(s): {bad}. Options: {FEEDS}")
    main(asked)
