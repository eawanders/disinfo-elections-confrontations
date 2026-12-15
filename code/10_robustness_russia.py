"""Robustness checks for the main Russian model, plus one exploratory split.

Checks agreed before results (8 and 10 December 2026): strict event set, no
waves, no borderline acts, before/after the invasion, share outcome, OLS on
log(1 + cases), a 6-before/3-after window, a stacked design, and the Russian
outlet series for 2015 to 2021.
Exploratory split (fixed 10 December 2026, after the main result, from the
damage-control account): events containing an expulsion or attribution
(EXP or ATT) against all other events.

Usage: python -I 10_robustness_russia.py <data_dir>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
from scipy.stats import norm

BINS = {"ref": range(-12, -6), "mid": range(-6, -3), "runup": range(-3, 0), "m0": [0],
        "post13": range(1, 4), "post46": range(4, 7)}
BINS_SHORT = {"ref": range(-6, -3), "runup": range(-3, 0), "m0": [0], "post13": range(1, 4)}
SHOW = ["runup", "m0", "post13"]


def add_bins(p, cols, bins):
    p = p.sort_values(["country", "month"]).copy()
    g = p.groupby("country")
    for c in cols:
        for name, ks in bins.items():
            p[f"{c}__{name}"] = sum(g[c].shift(k).fillna(0) for k in ks)
    return p


def rel(fit, cols, bins, log_link=True):
    b, V = fit.coef(), fit._vcov
    idx = {n: i for i, n in enumerate(fit._coefnames)}
    out = {}
    for c in cols:
        for name in [n for n in bins if n != "ref" and n in SHOW]:
            a = np.zeros(len(b)); a[idx[f"{c}__{name}"]] += 1; a[idx[f"{c}__ref"]] -= 1
            e, se = a @ b.values, np.sqrt(a @ V @ a)
            f = (lambda x: 100 * np.expm1(x)) if log_link else (lambda x: x)
            out[(c, name)] = f"{f(e):+.1f} [{f(e - 1.96 * se):+.1f}, {f(e + 1.96 * se):+.1f}]" + \
                ("*" if 2 * (1 - norm.cdf(abs(e / se))) < 0.05 else "")
    return out


def run(label, s, cols, y="euvs_cases", method="pois", bins=BINS):
    terms = " + ".join(f"{c}__{n}" for c in cols for n in bins)
    fml = f"{y} ~ {terms} | country + month"
    vc = {"CRV1": "country"}
    fit = pf.fepois(fml, data=s, vcov=vc) if method == "pois" else pf.feols(fml, data=s, vcov=vc)
    r = rel(fit, cols, bins, log_link=(method == "pois"))
    rows = []
    for c in cols:
        rows.append({"check": label, "event": c, **{n: r.get((c, n), "") for n in SHOW}})
    return rows


def stacked(p, ev_col, y="euvs_cases", pre=12, post=6):
    """Stacked event study: each event's window with clean controls (no event of
    this type within the window). Poisson, FE country x stack and month x stack."""
    months = sorted(p.month.unique())
    pos = {m: i for i, m in enumerate(months)}
    p = p.assign(t=p.month.map(pos))
    has = p[p[ev_col] > 0][["country", "t"]]
    stacks = []
    for sid, (c, t0) in enumerate(has.itertuples(index=False)):
        lo, hi = t0 - pre, t0 + post
        if lo < 0 or hi > p.t.max():
            continue
        win = p[(p.t >= lo) & (p.t <= hi)]
        dirty = set(has[(has.t >= lo) & (has.t <= hi)].country)
        sub = win[(win.country == c) | ~win.country.isin(dirty)].copy()
        if sub.country.nunique() < 2:
            continue
        sub["stack"] = sid; sub["k"] = np.where(sub.country == c, sub.t - t0, -99)
        stacks.append(sub)
    st = pd.concat(stacks)
    st["cs"] = st.country + "_" + st["stack"].astype(str); st["ms"] = st.month + "_" + st["stack"].astype(str)
    for name, ks in BINS.items():
        st[f"ev__{name}"] = st.k.isin(list(ks)).astype(int)
    fit = pf.fepois(f"{y} ~ " + " + ".join(f"ev__{n}" for n in BINS) + " | cs + ms",
                    data=st, vcov={"CRV1": "country"})
    r = rel(fit, ["ev"], BINS)
    return {"check": f"stacked ({st['stack'].nunique()} events)", "event": ev_col,
            **{n: r.get(("ev", n), "") for n in SHOW}}


def main():
    data = Path(sys.argv[1])
    p = pd.read_csv(data / "derived/panel_month.csv")
    p = p[p.power == "Russia"].copy()
    ev = pd.read_csv(data / "derived/confrontation_events.csv")
    ev = ev[(ev.power == "Russia") & (ev.list == "main")].assign(month=lambda d: d.date.str[:7])
    variants = {
        "conf_nowave": ev[ev.any_wave == 0],
        "conf_noborder": ev[ev.any_borderline == 0],
        "conf_noreg": ev[ev.all_regulator == 0],
        "conf_accuse": ev[ev.codes.str.contains("EXP|ATT")],
        "conf_other": ev[~ev.codes.str.contains("EXP|ATT")],
    }
    for name, d in variants.items():
        c = d.groupby(["country", "month"]).size().rename(name).reset_index()
        p = p.merge(c, on=["country", "month"], how="left")
        p[name] = p[name].fillna(0)
    print({k: len(v) for k, v in variants.items()})
    cols_all = ["n_conf", "n_conf_strict", "conf_nowave", "conf_noborder", "conf_noreg",
                "conf_accuse", "conf_other", "n_elec"]
    p = add_bins(p, cols_all, BINS)
    s = p[p.month <= "2025-06"].copy()
    s["euvs_share_pct"] = 100 * s.euvs_share
    s["log_cases"] = np.log1p(s.euvs_cases)

    rows = []
    rows += run("main", s, ["n_conf", "n_elec"])
    rows += run("strict events", s, ["n_conf_strict", "n_elec"])
    rows += run("no waves", s, ["conf_nowave", "n_elec"])
    rows += run("no borderline", s, ["conf_noborder", "n_elec"])
    rows += run("no regulator-only", s, ["conf_noreg", "n_elec"])
    rows += run("before invasion (to 2022-01)", s[s.month <= "2022-01"], ["n_conf", "n_elec"])
    rows += run("after invasion (2022-02 on)", s[s.month >= "2022-02"], ["n_conf", "n_elec"])
    rows += run("share outcome, OLS (pp)", s, ["n_conf", "n_elec"], y="euvs_share_pct", method="ols")
    rows += run("OLS log(1+cases) (x100 = ~%)", s.assign(log_cases=100 * s.log_cases), ["n_conf", "n_elec"],
                y="log_cases", method="ols")
    short = add_bins(p, ["n_conf", "n_elec"], BINS_SHORT)
    short = short[short.month <= "2025-06"]
    rows += run("window -6..+3 (ref -6..-4)", short, ["n_conf", "n_elec"], bins=BINS_SHORT)
    o = s[s.month <= "2021-12"]
    rows += run("Russian outlets, articles 2015-2021", o, ["n_conf", "n_elec"], y="articles")
    rows.append(stacked(s, "n_conf"))
    rows.append(stacked(s, "n_elec"))
    rows += run("EXPLORATORY: accusation vs other", s, ["conf_accuse", "conf_other", "n_elec"])

    out = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    print("\n% change relative to the reference bin (OLS share rows: percentage points); * p<0.05")
    print(out.to_string(index=False))
    out.to_csv(data / "derived/robustness_russia.csv", index=False)


if __name__ == "__main__":
    main()
