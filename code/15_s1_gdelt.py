"""Pre-registered secondary test S1: hostility in Russian state outlets (GDELT).

Russian state outlets (RT, Sputnik, TASS), January 2015 to December 2021. Among the
outlets' coded events that involve the country and do NOT have Russia as an actor:
  - the share of conflict events (QuadClass 3 or 4);
  - the mean Goldstein score (lower = more conflictual).
Design as H1: WLS weighted by the number of events, cells with no events dropped,
country and month fixed effects, confrontation and election bins, SE clustered by
country. Parameter: confrontation bin 0 minus the reference bin. Secondary test:
clustered p-values, with randomisation-inference p-values (as H1) alongside.

Rows are filtered as in code/08_build_panels.py (outlet rows, event dated in the
month of its file). An event counts once per country, article and event code.

--placebo moves every confrontation to a random month of the same year before the
model is fitted. It checks that the code runs without showing the real estimate.
Only the placebo was run before the registration was submitted.

Usage: python -I 15_s1_gdelt.py <data_dir> [--placebo] [--draws N]
Writes <data_dir>/derived/prereg_s1[_placebo].csv
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
from scipy import stats

HERE = Path(__file__).parent


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m08 = load("m08", "08_build_panels.py")
m14 = load("m14", "14_prereg_tests.py")
BINS, design, contrast = m14.BINS, m14.m09.design, m14.contrast
START, LAST, GRID_LAST = "2015-01", "2021-12", "2022-12"  # grid runs 12 months on, for the lead bins
OUTS = ("conflict_share", "goldstein_mean")


def panel(gdir):
    parts = []
    for f in sorted(gdir.glob("*.parquet")):
        if not (START <= f.stem <= LAST):
            continue
        d = pd.read_parquet(f, columns=["date", "a1", "a2", "event_code", "quad", "goldstein", "domain", "url", "kind"])
        d = d[d.kind != "dyad"]
        d = d[m08.outlet_power(d.domain) == "Russia"]
        day = pd.to_datetime(d.date, format="%Y%m%d", errors="coerce")
        d = d[day.dt.to_period("M").astype(str) == f.stem]
        d = d[(d.a1 != "RUS") & (d.a2 != "RUS")]
        long = pd.concat([d.assign(iso=d.a1), d.assign(iso=d.a2)])
        long = long[long.iso.isin(m08.ISO3)].drop_duplicates(["iso", "url", "event_code", "a1", "a2"])
        parts.append(long.assign(month=f.stem)[["iso", "month", "quad", "goldstein"]])
    e = pd.concat(parts, ignore_index=True)
    g = e.assign(country=e.iso.map(m08.ISO3), conflict=e.quad >= 3).groupby(["country", "month"]).agg(
        events=("quad", "size"), conflict_share=("conflict", "mean"), goldstein_mean=("goldstein", "mean"))
    grid = pd.MultiIndex.from_product([sorted(m08.ISO3.values()), pd.period_range(START, GRID_LAST, freq="M").astype(str)],
                                      names=["country", "month"])
    p = pd.DataFrame(index=grid).join(g).reset_index()
    p["events"] = p.events.fillna(0).astype(int)
    return p


def fit(q, out):
    s = design(q, ["conf", "elec"])
    s = s[(s.month <= LAST) & (s.events > 0)]
    terms = [f"{ev}_{b}" for ev in ("conf", "elec") for b in BINS]
    terms = [t for t in terms if s[t].abs().sum() > 0]
    return pf.feols(f"{out} ~ {' + '.join(terms)} | country + month", data=s, weights="events",
                    vcov={"CRV1": "country"})


def main():
    data = Path(sys.argv[1])
    placebo = "--placebo" in sys.argv
    draws = int(sys.argv[sys.argv.index("--draws") + 1]) if "--draws" in sys.argv else 1000
    p = panel(data / "raw/gdelt_events")
    cols = list(p.columns)
    print(f"panel: {int(((p.month <= LAST) & (p.events > 0)).sum())} country-months with events, "
          f"{int(p[p.month <= LAST].events.sum())} events")
    if placebo:
        print("PLACEBO: confrontation months are random; results are meaningless.")
        q = m14.treatments(p, data, None, np.random.default_rng(1), "within_year")
    else:
        q = m14.treatments(p, data)
    rows, obs = [], []
    for out in OUTS:
        f = fit(q, out)
        est, se = contrast(f, "conf_m0", "conf_ref")
        obs.append(est)
        scale = 100 if out == "conflict_share" else 1
        rows.append({"outcome": out, "term": "conf m0 - ref", "estimate": scale * est,
                     "lo95": scale * (est - 1.96 * se), "hi95": scale * (est + 1.96 * se),
                     "unit": "pp" if out == "conflict_share" else "Goldstein points",
                     "p": 2 * (1 - stats.norm.cdf(abs(est / se)))})
    rng = np.random.default_rng(2026)
    hits, n = np.zeros(len(OUTS)), 0
    for _ in range(draws):
        r = m14.treatments(p[cols], data, None, rng, "within_year")
        try:
            ests = [contrast(fit(r, out), "conf_m0", "conf_ref")[0] for out in OUTS]
        except Exception:
            continue
        hits += np.abs(ests) >= np.abs(obs); n += 1
    for r_, h in zip(rows, hits):
        r_["p_ri"] = (1 + h) / (1 + n); r_["ri_draws"] = n
    out = pd.DataFrame(rows)
    path = data / f"derived/prereg_s1{'_placebo' if placebo else ''}.csv"
    out.to_csv(path, index=False)
    print(out.round(3).to_string(index=False)); print("written:", path)


if __name__ == "__main__":
    main()
