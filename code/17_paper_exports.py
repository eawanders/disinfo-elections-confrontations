"""Exports for the essay's figures and tables. No new analysis: every model here is
one already reported (step 9 main count model; step 14 pre-registered H1 model).

Writes to <data_dir>/derived/:
- paper_monthly.csv        cases, hostile cases, confrontations and elections per month
- paper_event_time.csv     count model by month relative to the event (step 9 figure)
- paper_bins.csv           binned estimates for both models, both event types
- paper_descriptives.csv   sample sizes

Usage: python -I 17_paper_exports.py <data_dir> <mcp_run_dir>
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
from scipy import stats

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("m14", HERE / "14_prereg_tests.py")
m14 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m14)
m09, BINS = m14.m09, m14.BINS
EVENTS = (("conf", "Confrontation"), ("elec", "Election"))


def main():
    data, run = Path(sys.argv[1]), Path(sys.argv[2])
    out = data / "derived"
    cases = m14.cases_mcp(run)
    p = m14.treatments(m14.country_month(cases), data)
    q = p[p.month <= m14.END]

    # 1. Monthly series (all 29 countries together)
    allc = cases[(cases.month >= m14.START) & (cases.month <= m14.END)]
    monthly = q.groupby("month").agg(case_country_pairs=("cases", "sum"), hostile_pairs=("nA", "sum"),
                                     confrontations=("n_conf", "sum"), elections=("n_elec", "sum"))
    monthly["cases_database"] = allc.groupby("month").size().reindex(monthly.index).fillna(0).astype(int)
    monthly.reset_index().to_csv(out / "paper_monthly.csv", index=False)

    # 2. Count model (step 9: panel_month.csv, to June 2025)
    s = pd.read_csv(data / "derived/panel_month.csv")
    s = m09.design(s[s.power == "Russia"], ["conf", "elec"])
    s = s[s.month <= m09.LAST]
    rows = []
    terms = [f"{ev}_{b}" for ev, _ in EVENTS for b in BINS]
    fit = pf.fepois(f"euvs_cases ~ {' + '.join(terms)} | country + month", data=s, vcov={"CRV1": "country"})
    for ev, label in EVENTS:
        r = m09.relative(fit, [f"{ev}_{b}" for b in BINS if b != "ref"], f"{ev}_ref")
        for _, x in r.iterrows():
            rows.append({"model": "counts", "event": label, "bin": x.term.split("_")[1], "estimate": x.pct,
                         "lo95": x.lo, "hi95": x.hi, "p": x.p, "unit": "% change", "n": fit._N})

    ks = range(-12, 7)
    kt = [f"{ev}_k{k}".replace("-", "m") for ev, _ in EVENTS for k in ks]
    fit2 = pf.fepois(f"euvs_cases ~ {' + '.join(kt)} | country + month", data=s, vcov={"CRV1": "country"})
    b, V = fit2.coef(), fit2._vcov
    idx = {n: i for i, n in enumerate(fit2._coefnames)}
    et = []
    for ev, label in EVENTS:
        names = [f"{ev}_k{k}".replace("-", "m") for k in ks]
        refs = [n for n, k in zip(names, ks) if k <= -7]
        for n, k in zip(names, ks):
            a = np.zeros(len(b)); a[idx[n]] += 1
            for r in refs:
                a[idx[r]] -= 1 / len(refs)
            e, se = a @ b.values, np.sqrt(a @ V @ a)
            et.append({"event": label, "k": k, "estimate": 100 * np.expm1(e),
                       "lo95": 100 * np.expm1(e - 1.96 * se), "hi95": 100 * np.expm1(e + 1.96 * se)})
    pd.DataFrame(et).to_csv(out / "paper_event_time.csv", index=False)

    # 3. Pre-registered H1 model (step 14), every bin
    for outcome in ("shareA", "shareB"):
        f = m14.h1_fit(p, outcome, verbose=False)
        for ev, label in EVENTS:
            for bn in BINS:
                if bn == "ref":
                    continue
                e, se = m14.contrast(f, f"{ev}_{bn}", f"{ev}_ref")
                rows.append({"model": outcome, "event": label, "bin": bn, "estimate": 100 * e,
                             "lo95": 100 * (e - 1.96 * se), "hi95": 100 * (e + 1.96 * se),
                             "p": 2 * (1 - stats.norm.cdf(abs(e / se))), "unit": "pp", "n": f._N})
    pd.DataFrame(rows).to_csv(out / "paper_bins.csv", index=False)

    # 4. Descriptives
    old, new = q[q.month < m14.CUT], q[q.month >= m14.CUT]
    d = [("Countries", q.country.nunique(), old.country.nunique(), new.country.nunique()),
         ("Country-months", len(q), len(old), len(new)),
         ("Country-months with at least one case", int((q.cases > 0).sum()), int((old.cases > 0).sum()),
          int((new.cases > 0).sum())),
         ("Cases in the database", len(allc), int((allc.month < m14.CUT).sum()), int((allc.month >= m14.CUT).sum())),
         ("Case-country pairs", int(q.cases.sum()), int(old.cases.sum()), int(new.cases.sum())),
         ("Pairs tagged Russophobia or Anti-Russian", int(q.nA.sum()), int(old.nA.sum()), int(new.nA.sum())),
         ("Confrontation events", int(q.n_conf.sum()), int(old.n_conf.sum()), int(new.n_conf.sum())),
         ("Elections", int(q.n_elec.sum()), int(old.n_elec.sum()), int(new.n_elec.sum()))]
    pd.DataFrame(d, columns=["row", "all", "to_june_2025", "from_july_2025"]).to_csv(
        out / "paper_descriptives.csv", index=False)
    print(pd.DataFrame(d, columns=["row", "all", "to_june_2025", "from_july_2025"]).to_string(index=False))


if __name__ == "__main__":
    main()
