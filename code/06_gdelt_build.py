"""Build a filtered copy of the GDELT 1.0 daily event files, 2015-01-01 onward.

Keeps two kinds of row from each daily file:
  1. dyad rows: one actor is a power (RUS, CHN, TUR, IND, USA) and the other
     is one of the 29 European sample countries;
  2. outlet rows: the source URL is on a state or state-aligned outlet domain
     (any actors), so the outlet's attention to each country can be counted.
Also records the total row count of each daily file, to normalise later.

Usage: python -I 06_gdelt_build.py <out_dir> [start YYYY-MM-DD] [end YYYY-MM-DD]
Writes <out_dir>/YYYY-MM.parquet (one per month) and <out_dir>/daily_totals.csv.
Months already written are skipped, so the script can be re-run to resume.
Source: https://data.gdeltproject.org/events/ (English-language sources only).
"""
import csv
import datetime as dt
import io
import re
import sys
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

POWERS = {"RUS", "CHN", "TUR", "IND", "USA"}
EUROPE = {
    "AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA", "DEU",
    "GRC", "HUN", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT", "NLD", "POL", "PRT",
    "ROU", "SVK", "SVN", "ESP", "SWE", "GBR", "NOR",
}
# Registered domains; any subdomain also matches (news.xinhuanet.com, de.rt.com).
OUTLETS = (
    # Russia
    "rt.com", "sputniknews.com", "sputnikglobe.com", "tass.com", "tass.ru",
    # China
    "xinhuanet.com", "news.cn", "globaltimes.cn", "people.cn",
    "people.com.cn", "chinadaily.com.cn", "cgtn.com", "ecns.cn", "china.org.cn",
    # Turkey
    "aa.com.tr", "dailysabah.com", "trtworld.com", "hurriyetdailynews.com",
    # India (no state outlet of the same kind; large national dailies)
    "indiatimes.com", "thehindu.com", "hindustantimes.com",
    # United States (no state outlet aimed at home readers; VOA plus two dailies)
    "voanews.com", "nytimes.com", "foxnews.com",
)
OUTLET_RE = re.compile(r"(?:^|\.)(?:" + "|".join(re.escape(o) for o in OUTLETS) + r")$")
COLS = ["date", "a1", "a2", "event_code", "quad", "goldstein", "mentions",
        "tone", "geo", "domain", "url", "kind"]
DOMAIN = re.compile(r"^https?://(?:www\.)?([^/]+)")


def one_day(day):
    url = f"https://data.gdeltproject.org/events/{day:%Y%m%d}.export.CSV.zip"
    for attempt in range(4):
        try:
            raw = urllib.request.urlopen(url, timeout=180).read()
            break
        except Exception as e:  # network errors: wait and retry
            if "404" in str(e):
                return day, None, []
            time.sleep(10 * (attempt + 1))
    else:
        return day, None, []
    z = zipfile.ZipFile(io.BytesIO(raw))
    txt = io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8", errors="replace")
    n, keep = 0, []
    for r in csv.reader(txt, delimiter="\t", quoting=csv.QUOTE_NONE):
        n += 1
        if len(r) < 58:
            continue
        a1, a2 = r[7], r[17]
        m = DOMAIN.match(r[57])
        dom = m.group(1).lower() if m else ""
        dyad = (a1 in POWERS and a2 in EUROPE) or (a2 in POWERS and a1 in EUROPE)
        outlet = bool(OUTLET_RE.search(dom))
        if dyad or outlet:
            kind = "both" if dyad and outlet else ("dyad" if dyad else "outlet")
            keep.append((r[1], a1, a2, r[26], r[29], r[30], r[31], r[34], r[51],
                         dom, r[57], kind))
    return day, n, keep


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    start = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date(2015, 1, 1)
    end = dt.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else dt.date.today() - dt.timedelta(days=2)
    totals = out / "daily_totals.csv"
    if not totals.exists():
        totals.write_text("date,rows\n")
    month = start.replace(day=1)
    while month <= end:
        nxt = (month + dt.timedelta(days=32)).replace(day=1)
        target = out / f"{month:%Y-%m}.parquet"
        if not target.exists():
            days = [month + dt.timedelta(days=i) for i in range((nxt - month).days)]
            days = [d for d in days if start <= d <= end]
            with ThreadPoolExecutor(4) as pool:
                res = list(pool.map(one_day, days))
            rows = [k for _, _, keep in res for k in keep]
            df = pd.DataFrame(rows, columns=COLS)
            for c in ("goldstein", "tone", "mentions", "quad"):
                df[c] = pd.to_numeric(df[c], errors="coerce")
            df.to_parquet(target, index=False)
            with totals.open("a") as f:
                for d, n, _ in res:
                    f.write(f"{d},{'' if n is None else n}\n")
            missing = sum(1 for _, n, _ in res if n is None)
            print(f"{month:%Y-%m} rows kept {len(df)} missing days {missing}", flush=True)
        month = nxt


if __name__ == "__main__":
    main()
