"""Unrest control from ACLED aggregated data (robustness check, not the main model).

Source: ACLED aggregated data, Europe file, downloaded by Edward from acleddata.com
(myACLED account). Rows are week x country x admin1 x event type, with an event count.
Unrest = events of type Protests or Riots. A week is assigned to the month of its
start date (ACLED weeks start on Saturday).

ACLED covers most EU states, the UK and Norway from 2020 and eastern Europe from 2018,
so the sample starts at each country's first ACLED month and ends June 2025.
Absent country-weeks in the aggregated file count as zero events.

Models (same as 09_event_study_euvs.py, on the ACLED sample):
  M1 main binned model, no unrest control
  M2 M1 + log(1 + unrest) this month and last month
  M3 election-year model (replication step S4) + the same unrest terms

Usage: python -I 12_acled_unrest.py <data_dir>
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("main09", HERE / "09_event_study_euvs.py")
m09 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m09)

NAMES = {"Czechia": "Czech Republic", "UK": "United Kingdom"}
LAST = "2025-06"


def read_acled(folder):
    files = sorted(list(folder.glob("*.csv")) + list(folder.glob("*.xlsx")))
    if not files:
        sys.exit(f"no ACLED file in {folder}")
    parts = [pd.read_excel(f) if f.suffix == ".xlsx" else pd.read_csv(f) for f in files]
    a = pd.concat(parts, ignore_index=True)
    a.columns = [c.strip().lower() for c in a.columns]
    need = {"week", "country", "event_type", "events"}
    if not need <= set(a.columns):
        sys.exit(f"columns missing: {need - set(a.columns)}; found {list(a.columns)}")
    print("files:", [f.name for f in files], "| rows:", len(a))
    print("event types:", sorted(a.event_type.unique()))
    a["country"] = a.country.replace(NAMES)
    a["month"] = pd.to_datetime(a.week).dt.strftime("%Y-%m")
    start = a.groupby("country").month.min().str[:4] + "-01"
    u = (a[a.event_type.isin(["Protests", "Riots"])]
         .groupby(["country", "month"]).events.sum().rename("unrest").reset_index())
    return u, start


def main():
    data = Path(sys.argv[1])
    u, start = read_acled(data / "raw/acled")
    p = pd.read_csv(data / "derived/panel_month.csv")
    p = p[p.power == "Russia"]
    missing = sorted(set(p.country) - set(start.index))
    print("panel countries without ACLED coverage:", missing or "none")
    p = m09.design(p, ["conf", "elec"])
    p = p.merge(u, on=["country", "month"], how="left")
    p["unrest"] = p.unrest.fillna(0)
    p = p.sort_values(["country", "month"])
    p["lu0"] = np.log1p(p.unrest)
    p["lu1"] = p.groupby("country").lu0.shift(1)
    p["first"] = p.country.map(start)
    s = p[(p.month >= p["first"]) & (p.month <= LAST) & p.lu1.notna()].copy()
    print(f"sample: {len(s)} country-months, {s.month.min()} to {s.month.max()}, "
          f"{int(s.n_conf.sum())} confrontations, {int(s.n_elec.sum())} elections, "
          f"median unrest events per month {s.unrest.median():.0f}")
    print("corr(confrontation this month, unrest this month):",
          round(s[["n_conf", "lu0"]].corr().iloc[0, 1], 3))

    terms = [f"{ev}_{b}" for ev in ("conf", "elec") for b in m09.BINS]
    rows = []
    for label, extra in (("M1 no control", []), ("M2 + unrest t, t-1", ["lu0", "lu1"])):
        fit = pf.fepois(f"euvs_cases ~ {' + '.join(terms + extra)} | country + month",
                        data=s, vcov={"CRV1": "country"})
        for ev in ("conf", "elec"):
            r = m09.relative(fit, [f"{ev}_{b}" for b in m09.BINS if b != "ref"], f"{ev}_ref")
            r.insert(0, "model", label)
            rows.append(r)
        for t in extra:
            rows.append(pd.DataFrame([{"model": label, "term": t, "pct": 100 * np.expm1(fit.coef()[t]),
                                       "lo": 100 * np.expm1(fit.coef()[t] - 1.96 * fit.se()[t]),
                                       "hi": 100 * np.expm1(fit.coef()[t] + 1.96 * fit.se()[t]),
                                       "p": fit.pvalue()[t]}]))

    # Election-year model with unrest (Stewart et al. comparison)
    s["year"] = s.month.str[:4]
    s["elec_year"] = (s.groupby(["country", "year"]).n_elec.transform("sum") > 0).astype(int)
    for label, rhs in (("M3 election year", ["elec_year"]), ("M3 election year + unrest", ["elec_year", "lu0", "lu1"])):
        fit = pf.fepois(f"euvs_cases ~ {' + '.join(rhs)} | country + month", data=s, vcov={"CRV1": "country"})
        for t in rhs:
            b, se = fit.coef()[t], fit.se()[t]
            rows.append(pd.DataFrame([{"model": label, "term": t, "pct": 100 * np.expm1(b),
                                       "lo": 100 * np.expm1(b - 1.96 * se), "hi": 100 * np.expm1(b + 1.96 * se),
                                       "p": fit.pvalue()[t]}]))

    out = pd.concat(rows, ignore_index=True)
    print("\n% change (bins relative to months -12..-7; unrest terms per 1 log-unit)")
    print(out.round({"pct": 1, "lo": 1, "hi": 1, "p": 3}).to_string(index=False))
    out.to_csv(data / "derived/robustness_acled.csv", index=False)


if __name__ == "__main__":
    main()
