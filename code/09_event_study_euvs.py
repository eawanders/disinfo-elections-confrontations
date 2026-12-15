"""Main Russian model: EUvsDisinfo cases around confrontations and elections.

Specification (fixed 8 December 2026, extended to two event types):
- Outcome: EUvsDisinfo cases discussing the country, country-month,
  January 2015 to June 2025.
- Poisson, country and calendar-month fixed effects, SE clustered by country.
- Window 12 months before to 6 after. Reference period: months -12 to -7.
- Events overlap, so the model is a distributed lag (Schmidheiny and Siegloch):
  for each event type and each relative month k, a regressor counts the events
  the country has at month t - k. Confrontations and elections enter together.
- Binned model: -12..-7 (reference), -6..-4, -3..-1, 0, +1..+3, +4..+6.
  Effects are reported relative to the reference bin.

Usage: python -I 09_event_study_euvs.py <data_dir> <fig_dir>
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import pyfixest as pf

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BINS = {"ref": range(-12, -6), "mid": range(-6, -3), "runup": range(-3, 0), "m0": [0],
        "post13": range(1, 4), "post46": range(4, 7)}
LAST = "2025-06"


def lags(p, col, ks):
    """Number of events of type col at month t - k, for each k (within country)."""
    out = {}
    g = p.groupby("country")[col]
    for k in ks:
        out[k] = g.shift(k).fillna(0)  # k > 0: event k months ago; k < 0: event in |k| months
    return out


def design(p, events):
    p = p.sort_values(["country", "month"]).copy()
    for ev in events:
        L = lags(p, f"n_{ev}", range(-12, 7))
        for name, ks in BINS.items():
            p[f"{ev}_{name}"] = sum(L[k] for k in ks)
        for k in range(-12, 7):
            p[f"{ev}_k{k}".replace("-", "m")] = L[k]
    return p


def relative(fit, names, ref):
    """Effects of each name relative to ref, as % change with 95% CI."""
    b, V = fit.coef(), fit._vcov
    idx = {n: i for i, n in enumerate(fit._coefnames)}
    rows = []
    for n in names:
        a = np.zeros(len(b)); a[idx[n]] += 1; a[idx[ref]] -= 1
        est, se = a @ b.values, np.sqrt(a @ V @ a)
        rows.append({"term": n, "pct": 100 * np.expm1(est),
                     "lo": 100 * np.expm1(est - 1.96 * se), "hi": 100 * np.expm1(est + 1.96 * se),
                     "p": 2 * (1 - __import__("scipy").stats.norm.cdf(abs(est / se)))})
    return pd.DataFrame(rows)


def main():
    data, figs = Path(sys.argv[1]), Path(sys.argv[2])
    p = pd.read_csv(data / "derived/panel_month.csv")
    p = p[p.power == "Russia"]
    p = design(p, ["conf", "elec"])
    s = p[p.month <= LAST].copy()
    print("sample:", s.shape[0], "country-months;", int(s.euvs_cases.sum()), "cases;",
          "confrontation events", int(s.n_conf.sum()), "; elections", int(s.n_elec.sum()))

    # Binned model
    terms = [f"{ev}_{b}" for ev in ("conf", "elec") for b in BINS]
    fit = pf.fepois(f"euvs_cases ~ {' + '.join(terms)} | country + month", data=s,
                    vcov={"CRV1": "country"})
    print("\n== Binned model: % change in cases relative to months -12..-7")
    for ev in ("conf", "elec"):
        r = relative(fit, [f"{ev}_{b}" for b in BINS if b != "ref"], f"{ev}_ref")
        print(f"-- {ev}\n" + r.round({"pct": 1, "lo": 1, "hi": 1, "p": 3}).to_string(index=False))

    # Monthly event-time model for the figure, reference = mean of -12..-7
    ks = range(-12, 7)
    kt = [f"{ev}_k{k}".replace("-", "m") for ev in ("conf", "elec") for k in ks]
    fit2 = pf.fepois(f"euvs_cases ~ {' + '.join(kt)} | country + month", data=s, vcov={"CRV1": "country"})
    b, V = fit2.coef(), fit2._vcov
    idx = {n: i for i, n in enumerate(fit2._coefnames)}
    fig, ax = plt.subplots(figsize=(7, 4))
    for ev, label, marker, ls, off in (("conf", "Confrontation", "o", "-", -0.12),
                                       ("elec", "Election", "s", "--", 0.12)):
        names = [f"{ev}_k{k}".replace("-", "m") for k in ks]
        refs = [n for n, k in zip(names, ks) if k <= -7]
        est, lo, hi = [], [], []
        for n in names:
            a = np.zeros(len(b)); a[idx[n]] += 1
            for r in refs:
                a[idx[r]] -= 1 / len(refs)
            e, se = a @ b.values, np.sqrt(a @ V @ a)
            est.append(100 * np.expm1(e)); lo.append(100 * np.expm1(e - 1.96 * se)); hi.append(100 * np.expm1(e + 1.96 * se))
        x = np.array(list(ks)) + off
        ax.errorbar(x, est, yerr=[np.array(est) - lo, np.array(hi) - est], fmt=marker, ls=ls,
                    color="black" if ev == "conf" else "0.5", mfc="white" if ev == "elec" else "black",
                    capsize=2, lw=1, label=label)
    ax.axhline(0, color="0.7", lw=0.8); ax.axvline(-0.5, color="0.7", lw=0.8, ls=":")
    ax.set_xlabel("Months relative to event"); ax.set_ylabel("Change in EUvsDisinfo cases (%)")
    ax.set_title("Pro-Kremlin disinformation about a country, around confrontations and elections", fontsize=9)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(figs / "fig6_euvs_conf_vs_elec.png", dpi=200)
    print("\nfigure:", figs / "fig6_euvs_conf_vs_elec.png")


if __name__ == "__main__":
    main()
