"""Country-month case counts for January 2015 to June 2025 from the full API pull.

The API holds every case in the Hugging Face copy (19,120 of 19,143 matched, with the
same months, tags and countries) plus 158 more, 103 of them dated 2024 or 2025. From
15 December 2026 the API pull is the single source of cases. This script writes only
the period already analysed (to June 2025); later months stay unread until the
pre-registered tests run (code/14_prereg_tests.py).

Usage: python -I 16_cases_from_api.py <data_dir> <mcp_run_dir>
Writes <data_dir>/derived/country_month_cases_api.csv (same columns as country_month_cases.csv)
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("m14", HERE / "14_prereg_tests.py")
m14 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m14)
LAST = "2025-06"


def main():
    data, run = Path(sys.argv[1]), Path(sys.argv[2])
    c = m14.cases_mcp(run)
    c = c[(c.month >= m14.START) & (c.month <= LAST)]
    p = m14.country_month(c)
    p = p[p.month <= LAST][["country", "month", "cases"]]
    p["cases"] = p.cases.astype(int)
    p = p.merge(c.groupby("month").size().rename("all_cases").reset_index(), on="month", how="left")
    p["all_cases"] = p.all_cases.fillna(0).astype(int)
    p["share"] = (p.cases / p.all_cases.where(p.all_cases > 0)).fillna(0)
    p.to_csv(data / "derived/country_month_cases_api.csv", index=False)
    print(f"{len(p)} country-months, {int(p.cases.sum())} case-country pairs, {len(c)} cases, to {LAST}")


if __name__ == "__main__":
    main()
