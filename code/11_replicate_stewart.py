"""Replicate Stewart, Jackson, Ishiyama and Marshall (2024) on our panel, then change
one design choice at a time until we reach our own design.

Their design (East European Politics 40(3), pp. 439-441):
- Outcome: EUvsDisinfo cases per country-month, 2015-2021.
- Election = national election in that calendar year.
- Negative binomial, no fixed effects, SE clustered by country.
- Descriptive table shows a minimum of 1 case, so months with zero cases appear dropped.
Differences we cannot remove: they use 47 countries (Europe and former Soviet states)
and the first target country of each case; we use 29 countries and all tagged countries.
We have no unrest control yet, so every step omits it.

Ladder:
  S1 their design: NB, election year, zero months dropped, 2015-2021
  S2 keep zero months
  S3 add country fixed effects (Poisson)
  S4 add calendar-month fixed effects (Poisson)
  S5 S4, election year split into months before the vote and from the vote on
  S6 S4 over 2015 to June 2025

Usage: python -I 11_replicate_stewart.py <data_dir>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
import statsmodels.api as sm


def pct(b, se):
    return f"{100 * np.expm1(b):+6.1f}% [{100 * np.expm1(b - 1.96 * se):+6.1f}, {100 * np.expm1(b + 1.96 * se):+6.1f}]"


def main():
    data = Path(sys.argv[1])
    p = pd.read_csv(data / "derived/panel_month.csv")
    p = p[p.power == "Russia"].copy()
    p["year"] = p.month.str[:4].astype(int)
    p["mnum"] = p.month.str[5:7].astype(int)

    # Election year, and the month of the first vote that year
    vote = p[p.n_elec > 0].groupby(["country", "year"]).mnum.min().rename("vote_m")
    p = p.join(vote, on=["country", "year"])
    p["elec_year"] = p.vote_m.notna().astype(int)
    p["elec_year_pre"] = ((p.elec_year == 1) & (p.mnum < p.vote_m)).astype(int)
    p["elec_year_post"] = ((p.elec_year == 1) & (p.mnum >= p.vote_m)).astype(int)

    a = p[(p.year >= 2015) & (p.year <= 2021)].copy()
    full = p[p.month <= "2025-06"].copy()
    rows = []

    def nb(d, label):
        X = sm.add_constant(d[["elec_year"]].astype(float))
        m = sm.NegativeBinomial(d.euvs_cases, X).fit(
            disp=0, cov_type="cluster", cov_kwds={"groups": pd.factorize(d.country)[0]}, maxiter=200)
        rows.append((label, "elec_year", len(d), m.params["elec_year"], m.bse["elec_year"], m.pvalues["elec_year"]))

    def po(d, label, rhs, fe):
        f = f"euvs_cases ~ {' + '.join(rhs)}" + (f" | {fe}" if fe else "")
        m = pf.fepois(f, data=d, vcov={"CRV1": "country"})
        for t in rhs:
            rows.append((label, t, m._N, m.coef()[t], m.se()[t], m.pvalue()[t]))

    nb(a[a.euvs_cases >= 1], "S1 their design (NB, zeros dropped, no FE, 2015-21)")
    nb(a, "S2 keep zero months (NB, no FE)")
    po(a, "S3 + country FE (Poisson)", ["elec_year"], "country")
    po(a, "S4 + country and month FE", ["elec_year"], "country + month")
    po(a, "S5 S4, election year split at the vote", ["elec_year_pre", "elec_year_post"], "country + month")
    po(full, "S6 S4 over 2015 to June 2025", ["elec_year"], "country + month")
    po(full, "S7 S5 over 2015 to June 2025", ["elec_year_pre", "elec_year_post"], "country + month")

    print("2015-21: country-months", len(a), "| with >=1 case", int((a.euvs_cases >= 1).sum()),
          "| election-year share", round(a.elec_year.mean(), 2))
    print("Their paper: election year coefficient 0.402 (SE 0.135), about +49%\n")
    out = pd.DataFrame(rows, columns=["step", "term", "n", "b", "se", "p"])
    for r in out.itertuples():
        print(f"{r.step:52s} {r.term:15s} n={r.n:5d} b={r.b:+.3f} (se {r.se:.3f}) {pct(r.b, r.se)} p={r.p:.3f}")
    out.to_csv(data / "derived/replication_stewart.csv", index=False)


if __name__ == "__main__":
    main()
