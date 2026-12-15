"""Reconstruct the Stewart et al. (2024) sample from the raw cases and re-run their model.

Usage: uv run --with pandas --with pyarrow --with pyfixest --with statsmodels python -I \
    code/05_stewart_reconstruction.py <hf_parquet> <elections_csv>

Their dataset is not public. The reconstruction follows the paper: Europe plus former Soviet
states, 2015-2021, the first-listed country as the target, country-months with at least one case,
and a flag for a national election in that calendar year.

PROVISIONAL: election years for the 19 countries outside the essay's sample (EXTRA_ELECTION_YEARS)
were entered from memory on 8 Dec 2026 and are not yet checked against a source.
"""
import ast
import sys
import warnings

import numpy as np
import pandas as pd
import pyfixest as pf
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")
EU29 = ["Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czech Republic", "Denmark", "Estonia",
        "Finland", "France", "Germany", "Greece", "Hungary", "Ireland", "Italy", "Latvia", "Lithuania",
        "Luxembourg", "Malta", "The Netherlands", "Poland", "Portugal", "Romania", "Slovakia",
        "Slovenia", "Spain", "Sweden", "UK", "Norway"]
EXTRA_ELECTION_YEARS = {
    "Ukraine": [2019], "Belarus": [2015, 2016, 2019, 2020], "Moldova": [2016, 2019, 2020, 2021],
    "Georgia": [2016, 2018, 2020], "Armenia": [2017, 2018, 2021], "Azerbaijan": [2015, 2018, 2020],
    "Kazakhstan": [2015, 2016, 2019, 2021], "Kyrgyzstan": [2015, 2017, 2020, 2021],
    "Tajikistan": [2015, 2020], "Turkmenistan": [2017, 2018], "Uzbekistan": [2015, 2016, 2019, 2021],
    "Switzerland": [2015, 2019], "Iceland": [2016, 2017, 2020, 2021], "Serbia": [2016, 2017, 2020],
    "Bosnia and Herzegovina": [2018], "Montenegro": [2016, 2018, 2020],
    "North Macedonia": [2016, 2019, 2020], "Albania": [2017, 2021], "Kosovo": [2017, 2019, 2021],
    "Turkey": [2015, 2018],
}
FSU_NON_EU = ["Ukraine", "Belarus", "Moldova", "Georgia", "Armenia", "Azerbaijan", "Kazakhstan",
              "Kyrgyzstan", "Tajikistan", "Turkmenistan", "Uzbekistan"]
CL = {"CRV1": "country"}


def lst(x):
    if isinstance(x, str):
        try:
            x = ast.literal_eval(x)
        except (ValueError, SyntaxError):
            x = [x]
    return [str(v).strip() for v in (x if x is not None else []) if str(v).strip()]


def line(label, b, se, p, n):
    print(f"  {label:58s} N {n:5d}  coef {b:6.3f}  se {se:5.3f}  p {p:5.3f}  => {100 * (np.exp(b) - 1):6.1f}%")


def nb(d, label):
    m = smf.negativebinomial("cases ~ elec_year", data=d).fit(
        disp=0, cov_type="cluster", cov_kwds={"groups": d["country"].astype("category").cat.codes})
    line(label, m.params["elec_year"], m.bse["elec_year"], m.pvalues["elec_year"], len(d))


def pois(d, label, fe=""):
    t = pf.fepois(f"cases ~ elec_year{fe}", data=d, vcov=CL)
    r = t.tidy().loc["elec_year"]
    line(label, r["Estimate"], r["Std. Error"], r["Pr(>|t|)"], t._N)


def main(parquet, elections):
    df = pd.read_parquet(parquet, columns=["publication_date", "countries"])
    df["d"] = pd.to_datetime(df["publication_date"])
    df = df[(df["d"] >= "2015-01-01") & (df["d"] <= "2021-12-31")]
    df["country"] = df["countries"].map(lst).map(lambda r: r[0] if r else None)
    sample = EU29 + list(EXTRA_ELECTION_YEARS)
    df = df[df["country"].isin(sample)]
    df["month"] = df["d"].dt.to_period("M").astype(str)

    months = [str(m) for m in pd.period_range("2015-01", "2021-12", freq="M")]
    full = (df.groupby(["country", "month"]).size()
            .reindex(pd.MultiIndex.from_product([sample, months], names=["country", "month"]), fill_value=0)
            .rename("cases").reset_index())
    full["year"] = full["month"].str[:4].astype(int)

    ev = pd.read_csv(elections)
    ev["country"] = ev["country"].replace({"United Kingdom": "UK", "Netherlands": "The Netherlands"})
    ev["year"] = pd.to_datetime(ev["date_round1"].fillna(ev["date_round2"])).dt.year
    ey = {(c, y) for c, y in zip(ev["country"], ev["year"])}
    ey |= {(c, y) for c, ys in EXTRA_ELECTION_YEARS.items() for y in ys}
    full["elec_year"] = [int((c, y) in ey) for c, y in zip(full["country"], full["year"])]
    full["group"] = np.where(full["country"].isin(EU29), "EU-27, UK, Norway",
                             np.where(full["country"].isin(FSU_NON_EU), "Former Soviet (non-EU)", "Other Europe"))
    pos = full[full["cases"] > 0]

    print("Reconstructed sample vs Stewart et al. Table 1")
    print(f"  countries with any case: {pos['country'].nunique()} (theirs: 47)")
    print(f"  positive country-months: {len(pos)} (theirs: 1281; 1190 in the model)")
    print(f"  mean {pos['cases'].mean():.2f} (5.29) | sd {pos['cases'].std():.2f} (9.89) | max {pos['cases'].max()} (88)")
    print(f"  election-year share: {pos['elec_year'].mean():.2f} (0.19)")
    print("  positive months by group:", pos["group"].value_counts().to_dict())
    print("  cases by group:", pos.groupby("group")["cases"].sum().to_dict())

    print("\n1. Their model: negative binomial, positive months, election-year flag only  [theirs: coef 0.402, se 0.135]")
    nb(pos, "All reconstructed countries")
    for g in ["EU-27, UK, Norway", "Former Soviet (non-EU)", "Other Europe"]:
        nb(pos[pos["group"] == g], g)
    nb(pos[pos["country"] != "Ukraine"], "All, without Ukraine")

    print("\n2. Same sample, with the corrections (Poisson)")
    pois(pos, "Positive months, no fixed effects")
    pois(full, "Add zero months")
    pois(full, "Add country fixed effects", " | country")
    pois(full, "Add country and calendar-month fixed effects", " | country + month")
    for g in ["EU-27, UK, Norway", "Former Soviet (non-EU)"]:
        pois(full[full["group"] == g], f"  {g}: country + month fixed effects", " | country + month")

    print("\n3. Which countries drive the pooled result? Mean cases in positive months, election year vs not")
    t = pos.groupby(["country", "elec_year"])["cases"].mean().unstack().dropna()
    t["ratio"] = t[1] / t[0]
    t["cases_total"] = pos.groupby("country")["cases"].sum()
    print(t.sort_values("cases_total", ascending=False).head(12).round(2).to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
