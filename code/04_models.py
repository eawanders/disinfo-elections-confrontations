"""Replication of Stewart et al. (2024), the main event study, and the language analysis.

Usage: uv run --with pandas --with pyarrow --with pyfixest --with statsmodels --with matplotlib \
    python -I code/04_models.py <panel_csv> <hf_parquet> <elections_csv> <figures_dir>

Main specification (fixed on 8 Dec 2026 before estimation): Poisson, country and calendar-month
fixed effects, monthly, 12 months before to 6 after, baseline = months 12 to 7 before,
standard errors clustered by country.
"""
import ast
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyfixest as pf
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")
CL = {"CRV1": "country"}
BINS = ["mid", "runup", "m0", "post", "far"]  # reference: months -12..-7
LANG_COUNTRY = {
    "Polish": "Poland", "German": "Germany", "French": "France", "Italian": "Italy",
    "Spanish": "Spain", "Hungarian": "Hungary", "Lithuanian": "Lithuania",
    "Bulgarian": "Bulgaria", "Greek": "Greece", "Czech": "Czech Republic",
}


def add_bins(p):
    r = p["rel"]
    inw = p["in_window"]
    p["mid"] = (inw & r.between(-6, -4)).astype(int)
    p["runup"] = (inw & r.between(-3, -1)).astype(int)
    p["m0"] = (inw & (r == 0)).astype(int)
    p["post"] = (inw & r.between(1, 6)).astype(int)
    p["far"] = (~inw).astype(int)
    return p


def show(fit, keep, label):
    t = fit.tidy().loc[lambda d: d.index.isin(keep)]
    print(f"\n{label}  (N = {fit._N})")
    for name, row in t.iterrows():
        est, se, pv = row["Estimate"], row["Std. Error"], row["Pr(>|t|)"]
        print(f"  {name:22s} coef {est:7.3f}  se {se:6.3f}  p {pv:5.3f}  "
              f"=> {100 * (np.exp(est) - 1):6.1f}%  [{100 * (np.exp(est - 1.96 * se) - 1):6.1f}, "
              f"{100 * (np.exp(est + 1.96 * se) - 1):6.1f}]")


def replication(p):
    print("=" * 78, "\nA. REPLICATION OF STEWART ET AL. (2015-2021, election-year flag)")
    d = p[p["year"] <= 2021].copy()
    pos = d[d["cases"] > 0]
    print(f"country-months 2015-2021: {len(d)} | with at least one case: {len(pos)} "
          f"| mean cases if positive: {pos['cases'].mean():.2f}")
    nb = smf.negativebinomial("cases ~ elec_year", data=pos).fit(
        disp=0, cov_type="cluster", cov_kwds={"groups": pos["country"].astype("category").cat.codes})
    b, se = nb.params["elec_year"], nb.bse["elec_year"]
    print(f"\nA1. Their method: negative binomial, positive months only, no fixed effects (N = {len(pos)})")
    print(f"  elec_year              coef {b:7.3f}  se {se:6.3f}  p {nb.pvalues['elec_year']:5.3f}  "
          f"=> {100 * (np.exp(b) - 1):6.1f}%   [Stewart et al.: coef 0.402, se 0.135]")
    show(pf.fepois("cases ~ elec_year", data=pos, vcov=CL), ["elec_year"],
         "A2. Poisson, positive months only, no fixed effects")
    show(pf.fepois("cases ~ elec_year", data=d, vcov=CL), ["elec_year"],
         "A3. Add the zero months")
    show(pf.fepois("cases ~ elec_year | country", data=d, vcov=CL), ["elec_year"],
         "A4. Add country fixed effects")
    show(pf.fepois("cases ~ elec_year | country + month", data=d, vcov=CL), ["elec_year"],
         "A5. Add calendar-month fixed effects")
    show(pf.fepois("cases ~ elec_year | country + month", data=p, vcov=CL), ["elec_year"],
         "A6. Same as A5, full period 2015-2025")


def main_models(p, figs):
    print("\n" + "=" * 78, "\nB. MAIN EVENT STUDY (reference: months 12 to 7 before the election)")
    f = "cases ~ " + " + ".join(BINS) + " | country + month"
    show(pf.fepois(f, data=p, vcov=CL), BINS, "B1. MAIN: all 29 countries, 2015-2025")
    show(pf.fepois(f, data=p[p["top14"]], vcov=CL), BINS, "B2. Top 14 countries")
    show(pf.fepois(f, data=p[~p["post_invasion"]], vcov=CL), BINS, "B3. Before the invasion (2015-01 to 2022-01)")
    show(pf.fepois(f, data=p[p["post_invasion"]], vcov=CL), BINS, "B4. After the invasion (2022-02 to 2025-06)")
    inter = p.copy()
    for b in ["runup", "m0", "post"]:
        inter[f"{b}_x_after"] = inter[b] * inter["post_invasion"].astype(int)
    fi = "cases ~ " + " + ".join(BINS + ["runup_x_after", "m0_x_after", "post_x_after"]) + " | country + month"
    show(pf.fepois(fi, data=inter, vcov=CL), ["runup", "runup_x_after", "m0", "m0_x_after"],
         "B5. Difference after the invasion (interaction terms)")
    show(pf.fepois(f.replace("cases ~", "cases_no_election_tag ~"), data=p, vcov=CL), BINS,
         "B6. Outcome without election-tagged cases")
    p["election_tag_cases"] = p["cases"] - p["cases_no_election_tag"]
    show(pf.fepois(f.replace("cases ~", "election_tag_cases ~"), data=p, vcov=CL), BINS,
         "B7. Outcome: election-tagged cases only")
    p["share_pct"] = 100 * p["share"]
    ols = pf.feols(f.replace("cases ~", "share_pct ~"), data=p, vcov=CL).tidy()
    print("\nB8. Share outcome (OLS, percentage points of all cases that month)")
    for b in BINS:
        print(f"  {b:22s} coef {ols.loc[b, 'Estimate']:7.3f}  se {ols.loc[b, 'Std. Error']:6.3f}  "
              f"p {ols.loc[b, 'Pr(>|t|)']:5.3f}")
    p["early_runup"] = p["runup"] * p["event_early"].fillna(0).astype(int)
    show(pf.fepois(f.replace("| country", "+ early_runup | country"), data=p, vcov=CL),
         ["runup", "early_runup"], "B9. Early elections: extra run-up effect")

    # Monthly coefficients for the figure, with months -12..-7 as reference.
    m = p.copy()
    names = []
    for k in range(-6, 7):
        n = f"e_m{abs(k)}" if k < 0 else f"e_p{k}"
        m[n] = (m["in_window"] & (m["rel"] == k)).astype(int)
        names.append((k, n))
    fm = "cases ~ " + " + ".join(n for _, n in names) + " + far | country + month"
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for sub, style, lab, off in ((m[~m["post_invasion"]], dict(color="black", marker="o"), "2015-01 to 2022-01", -0.12),
                                 (m[m["post_invasion"]], dict(color="0.55", marker="^"), "2022-02 to 2025-06", 0.12)):
        t = pf.fepois(fm, data=sub, vcov=CL).tidy()
        ks = [k for k, _ in names]
        est = np.array([t.loc[n, "Estimate"] for _, n in names])
        se = np.array([t.loc[n, "Std. Error"] for _, n in names])
        ax.errorbar(np.array(ks) + off, 100 * (np.exp(est) - 1),
                    yerr=[100 * (np.exp(est) - np.exp(est - 1.96 * se)), 100 * (np.exp(est + 1.96 * se) - np.exp(est))],
                    ls="-" if off < 0 else "--", lw=1, ms=4, capsize=2, label=lab, **style)
    ax.axhline(0, color="0.7", lw=0.8); ax.axvline(0, color="black", lw=0.8, ls=":")
    ax.set_xlabel("Months from election"); ax.set_ylabel("% change in cases vs months 12 to 7 before")
    ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(f"{figs}/fig5_event_study_poisson.png", dpi=160); plt.close(fig)

    pre = m.copy()
    pn = []
    for k in range(-12, -6):
        n = f"pre_m{abs(k)}"
        pre[n] = (pre["in_window"] & (pre["rel"] == k)).astype(int)
        pn.append(n)
    fp = "cases ~ " + " + ".join(pn + ["mid", "runup", "m0", "post"]) + " | country + month"
    t = pf.fepois(fp, data=pre, vcov=CL).tidy()
    print("\nB10. Pre-period check (reference: months outside any window); coefficients for months -12..-7:")
    print("  ", "  ".join(f"{n[5:]}: {t.loc[n, 'Estimate']:.2f} (p {t.loc[n, 'Pr(>|t|)']:.2f})" for n in pn))


def language(parquet, elections, p):
    print("\n" + "=" * 78, "\nC. LANGUAGE ANALYSIS (2021-01 to 2025-06): cases published in the country's language")
    df = pd.read_parquet(parquet, columns=["link", "publication_date", "article_language", "countries"])
    df["month"] = pd.to_datetime(df["publication_date"]).dt.to_period("M").astype(str)
    df = df[(df["month"] >= "2021-01") & (df["month"] <= "2025-06")]

    def lst(x):
        if isinstance(x, str):
            try:
                x = ast.literal_eval(x)
            except (ValueError, SyntaxError):
                x = [x]
        return [str(v).strip() for v in (x if x is not None else []) if str(v).strip()]

    df["langs"] = df["article_language"].map(lst)
    print(f"cases 2021-2025: {len(df)} | with a language: {(df['langs'].map(len) > 0).mean():.2f}")
    ex = df.explode("langs")
    ex = ex[ex["langs"].isin(LANG_COUNTRY)]
    ex["country"] = ex["langs"].map(LANG_COUNTRY)
    lc = ex.groupby(["country", "month"]).size().rename("lang_cases").reset_index()
    q = p[(p["month"] >= "2021-01") & p["country"].isin(LANG_COUNTRY.values())].merge(
        lc, on=["country", "month"], how="left").fillna({"lang_cases": 0})
    print("language cases by country:", q.groupby("country")["lang_cases"].sum().astype(int).sort_values(ascending=False).to_dict())
    ev = q[q["rel"] == 0].groupby("country").size()
    print("elections in period per country:", ev.to_dict(), "| total", int(ev.sum()))
    print("raw mean language cases per month: run-up -3..-1",
          round(q[q["runup"] == 1]["lang_cases"].mean(), 2), "| month 0", round(q[q["m0"] == 1]["lang_cases"].mean(), 2),
          "| -12..-7", round(q[q["in_window"] & q["rel"].between(-12, -7)]["lang_cases"].mean(), 2),
          "| far", round(q[q["far"] == 1]["lang_cases"].mean(), 2))
    f = "lang_cases ~ " + " + ".join(BINS) + " | country + month"
    show(pf.fepois(f, data=q, vcov=CL), BINS, "C1. Cases in the country's language")
    show(pf.fepois(f.replace("lang_cases ~", "cases ~"), data=q, vcov=CL), BINS,
         "C2. Same sample and period, cases naming the country (for comparison)")
    core = q[~q["country"].isin(["Spain", "France"])]
    show(pf.fepois(f, data=core, vcov=CL), BINS, "C3. C1 without Spanish and French (languages with large non-European audiences)")


def main(panel, parquet, elections, figs):
    p = pd.read_csv(panel)
    p["year"] = p["month"].str[:4].astype(int)
    p = add_bins(p)
    ev = pd.read_csv(elections)
    ev["country"] = ev["country"].replace({"United Kingdom": "UK"})
    ev = ev[(ev["type"] == "parliamentary") | (ev["president_powerful"] == 1)]
    ev["year"] = pd.to_datetime(ev["date_round1"].fillna(ev["date_round2"])).dt.year
    ey = ev[["country", "year"]].drop_duplicates().assign(elec_year=1)
    p = p.merge(ey, on=["country", "year"], how="left").fillna({"elec_year": 0})
    replication(p)
    main_models(p, figs)
    language(parquet, elections, p)


if __name__ == "__main__":
    main(*sys.argv[1:5])
