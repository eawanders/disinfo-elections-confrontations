"""Pre-registered tests. See preregistration/preregistration.md.

H1 (confirmatory, hostility) and H2 (registered descriptive check, out of sample).
Written before any H1 outcome or any case after 15 July 2025 was examined.
Run only on synthetic cases (--synthetic) before the registration was submitted.

Cases: the full pull from the EUvsDisinfo API (data/raw/euvsdisinfo_mcp/<run>/cases.jsonl):
date (Unix), countries, keywords. Country labels follow code/01_data_checks.py.
Treatments: derived/confrontation_events.csv (main list, Russia) and every
coded/elections_*.csv (lower house, or powerful president; round 1 dates).

H1: WLS, hostile share ~ confrontation and election bins | country + month, weights =
    cases, cells with cases > 0, January 2015 to November 2026. Parameter: confrontation
    bin 0 minus reference. Two-sided randomisation inference (each confrontation moves
    to a random month of the same year, same country); Holm across H1a and H1b.
H2: Poisson, cases ~ bins split by event period | country + month. H2a: new-election
    bin -3..-1 minus reference. H2b: new-confrontation bin 0 minus reference. One-sided
    randomisation inference (new events move within July 2025 to November 2026).
Secondary (section 5.7): strict confrontation list; no-wave list; set A as a count
    (Poisson) with log(1 + cases) as a control.

Usage:
  python -I 14_prereg_tests.py <data_dir> <mcp_run_dir> [--draws N]
  python -I 14_prereg_tests.py <data_dir> --synthetic [--draws N]   # fake cases, real treatments
Writes <data_dir>/derived/prereg_results[_synthetic].csv
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf
from scipy import stats

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("m09", HERE / "09_event_study_euvs.py")
m09 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m09)
BINS = m09.BINS

COUNTRIES = ["Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czech Republic", "Denmark",
             "Estonia", "Finland", "France", "Germany", "Greece", "Hungary", "Ireland", "Italy",
             "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal",
             "Romania", "Slovakia", "Slovenia", "Spain", "Sweden", "United Kingdom", "Norway"]
NAMES = {"UK": "United Kingdom", "Czechia": "Czech Republic", "The Netherlands": "Netherlands"}
BALTICS = ["Estonia", "Latvia", "Lithuania"]  # "Baltic states" counts for all three (agreed 8 Dec 2026)
SET_A = {"Russophobia", "Anti-Russian"}
SET_B = SET_A | {"Nazi/Fascist", "Puppets", "Warmongering", "Dictatorship", "State oppression",
                 "Repression", "Censorship", "Corruption", "Provocation", "Destabilising Russia",
                 "Encircling Russia", "Information war", "Hybrid war"}
START, CUT, END = "2015-01", "2025-07", "2026-11"
GRID_END = "2027-11"  # the grid runs 12 months past END so that later (scheduled) elections enter the lead bins
BOUND = 0.198  # log points (+22%): election-year effect in our reconstruction of Stewart et al. (replication_stewart.csv, S1)


# ---------- cases ----------

def names(v):
    """A list of strings from a list of strings or of {name|title|label: ...} objects."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return []
    out = []
    for x in list(v):
        if isinstance(x, dict):
            x = x.get("name") or x.get("title") or x.get("label")
        if x:
            out.append(str(x).strip())
    return out


def cases_hf(data):
    f = next((data / "raw/euvsdisinfo_hf").glob("*.parquet"))
    d = pd.read_parquet(f, columns=["publication_date", "countries", "tags"])
    return pd.DataFrame({"month": pd.to_datetime(d.publication_date).dt.strftime("%Y-%m"),
                         "countries": d.countries.map(names), "tags": d.tags.map(names)})


def cases_mcp(run):
    rows = [json.loads(l) for l in open(run / "cases.jsonl")]
    return pd.DataFrame({
        "month": [pd.Timestamp(int(r["date"]), unit="s", tz="UTC").strftime("%Y-%m") for r in rows],
        "countries": [names(r.get("countries")) for r in rows],
        "tags": [names(r.get("keywords")) for r in rows]})


def cases_synthetic(seed=7):
    rng = np.random.default_rng(seed)
    months = pd.period_range(START, END, freq="M").astype(str)
    vocab = sorted(SET_B) + [f"other{i}" for i in range(40)]
    n = 30000
    return pd.DataFrame({
        "month": rng.choice(months, n),
        "countries": [list(rng.choice(COUNTRIES + ["EU", "Russia", "Ukraine"] * 5, rng.integers(1, 4), replace=False))
                      for _ in range(n)],
        "tags": [list(rng.choice(vocab, rng.integers(1, 6), replace=False)) for _ in range(n)]})


def country_month(cases):
    c = cases[(cases.month >= START) & (cases.month <= END)].reset_index(drop=True)
    c["cid"] = c.index
    c["hA"] = c.tags.map(lambda t: bool(SET_A & set(t)))
    c["hB"] = c.tags.map(lambda t: bool(SET_B & set(t)))
    c["countries"] = c.countries.map(lambda r: r + BALTICS if "Baltic states" in r else r)
    c = c.drop(columns="tags").explode("countries").rename(columns={"countries": "country"})
    c["country"] = c.country.replace(NAMES)
    c = c[c.country.isin(COUNTRIES)].drop_duplicates(["cid", "country"])  # once per country
    g = c.groupby(["country", "month"]).agg(cases=("hA", "size"), nA=("hA", "sum"), nB=("hB", "sum"))
    grid = pd.MultiIndex.from_product([COUNTRIES, pd.period_range(START, GRID_END, freq="M").astype(str)],
                                      names=["country", "month"])
    p = pd.DataFrame(index=grid).join(g).fillna(0).reset_index()
    p["shareA"] = np.where(p.cases > 0, p.nA / p.cases.where(p.cases > 0), np.nan)
    p["shareB"] = np.where(p.cases > 0, p.nB / p.cases.where(p.cases > 0), np.nan)
    return p  # months after END hold no cases; every model drops them after the bins are built


# ---------- treatments ----------

def treatments(p, data, conf_filter=None, rng=None, scheme=None):
    """Monthly event counts per country: all events (n_conf, n_elec), and split into
    old (before 1 July 2025), new (1 July 2025 to 30 November 2026) and fut (later,
    scheduled elections only; they enter the lead bins as controls).

    Randomisation inference (rng given):
    - scheme "new_window" (H2): each new event moves to a random month of the new
      window in the same country. Other events stay fixed.
    - scheme "within_year" (H1, S1): each confrontation up to END moves to a random
      month of the same calendar year in the same country. Elections stay fixed."""
    ev = pd.read_csv(data / "derived/confrontation_events.csv")
    ev = ev[(ev.list == "main") & (ev.power == "Russia")]
    if conf_filter is not None:
        ev = ev[conf_filter(ev)]
    el = pd.concat([pd.read_csv(f) for f in sorted((data / "coded").glob("elections_*.csv"))])
    el = el[(el.type == "parliamentary") | (el.president_powerful == 1)]
    el = el.drop_duplicates(["country", "type", "date_round1"]).assign(date=lambda d: d.date_round1)
    p = p.copy()
    for name, src in (("conf", ev), ("elec", el)):
        m = pd.to_datetime(src.date).dt.to_period("M").astype(str)
        src = src.assign(month=m, per=np.where(m < CUT, "old", np.where(m <= END, "new", "fut")))
        src = src[src.month <= GRID_END].reset_index(drop=True)
        if rng is not None and scheme == "new_window":
            window = pd.period_range(CUT, END, freq="M").astype(str)
            new = src.per == "new"
            src.loc[new, "month"] = rng.choice(window, int(new.sum()))
        if rng is not None and scheme == "within_year" and name == "conf":
            ok = src.per != "fut"
            y = src.month.str[:4]
            last = np.where(y == END[:4], int(END[5:]), 12)
            mm = rng.integers(1, last + 1)
            src.loc[ok, "month"] = (y + "-" + pd.Series(mm).astype(str).str.zfill(2))[ok]
        for tag, sel in (("", slice(None)), ("_old", src.per == "old"), ("_new", src.per == "new"),
                         ("_fut", src.per == "fut")):
            c = src[sel].groupby(["country", "month"]).size().rename(f"n_{name}{tag}")
            p = p.merge(c.reset_index(), on=["country", "month"], how="left")
            p[f"n_{name}{tag}"] = p[f"n_{name}{tag}"].fillna(0).astype(int)
    return p


CASECOLS = ["country", "month", "cases", "nA", "nB", "shareA", "shareB"]


# ---------- estimation helpers ----------

def contrast(fit, term, ref):
    b, V = fit.coef(), fit._vcov
    idx = {n: i for i, n in enumerate(fit._coefnames)}
    if term not in idx or ref not in idx:
        return np.nan, np.nan
    a = np.zeros(len(b)); a[idx[term]] += 1; a[idx[ref]] -= 1
    return float(a @ b.values), float(np.sqrt(a @ V @ a))


def usable(p, terms):
    """Drop regressors that are all zero in the estimation sample (e.g. post bins of
    events at the end of the window)."""
    keep = [t for t in terms if p[t].abs().sum() > 0]
    dropped = sorted(set(terms) - set(keep))
    if dropped:
        print("  regressors with no variation, not estimated:", dropped)
    return keep


def row(test, term, est, se, kind, p, note=""):
    if kind == "pois":
        eff = (100 * np.expm1(est), 100 * np.expm1(est - 1.96 * se), 100 * np.expm1(est + 1.96 * se))
        unit = "% change"
    else:
        eff = (100 * est, 100 * (est - 1.96 * se), 100 * (est + 1.96 * se))
        unit = "pp"
    return {"test": test, "term": term, "estimate": eff[0], "lo95": eff[1], "hi95": eff[2],
            "unit": unit, "p": p, "note": note}


# ---------- tests ----------

H1_OUT = ("shareA", "shareB")


def h1_fit(q, out, verbose=True):
    s = m09.design(q, ["conf", "elec"])
    s = s[(s.month <= END) & (s.cases > 0)]
    all_terms = [f"{ev}_{b}" for ev in ("conf", "elec") for b in BINS]
    terms = usable(s, all_terms) if verbose else [t for t in all_terms if s[t].abs().sum() > 0]
    return pf.feols(f"{out} ~ {' + '.join(terms)} | country + month", data=s,
                    weights="cases", vcov={"CRV1": "country"})


def h1_ri(p, data, conf_filter, observed, draws, seed=2026):
    """Two-sided randomisation-inference p-values for the H1 contrasts."""
    rng = np.random.default_rng(seed)
    hits = np.zeros(len(H1_OUT)); n = 0
    for _ in range(draws):
        q = treatments(p[CASECOLS], data, conf_filter, rng, "within_year")
        try:
            ests = [contrast(h1_fit(q, out, verbose=False), "conf_m0", "conf_ref")[0] for out in H1_OUT]
        except Exception:
            continue
        if any(np.isnan(ests)):
            continue
        hits += np.abs(ests) >= np.abs(observed); n += 1
    return (1 + hits) / (1 + n), n


def holm(ps):
    order = sorted(ps, key=ps.get)
    adj, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(order) - i) * ps[k]))
        adj[k] = run
    return adj


def h1(p, label, rows, data=None, conf_filter=None, draws=0):
    obs, main_rows = [], {}
    for out in H1_OUT:
        fit = h1_fit(p, out, verbose=(out == "shareA"))
        est, se = contrast(fit, "conf_m0", "conf_ref")
        obs.append(est)
        r = row(f"{label} {out}", "conf m0 - ref", est, se, "wls", 2 * (1 - stats.norm.cdf(abs(est / se))),
                "p = clustered (secondary); confirmatory p is p_ri, Holm in p_holm" if draws else "")
        rows.append(r); main_rows[out] = r
        for t, ref, lab in (("conf_post13", "conf_ref", "conf post13 - ref"),
                            ("elec_runup", "elec_ref", "elec runup - ref"), ("elec_m0", "elec_ref", "elec m0 - ref")):
            e2, s2 = contrast(fit, t, ref)
            rows.append(row(f"{label} {out} (secondary)", lab, e2, s2, "wls",
                            2 * (1 - stats.norm.cdf(abs(e2 / s2)))))
    if draws:
        pri, n = h1_ri(p, data, conf_filter, obs, draws)
        ps = dict(zip(H1_OUT, pri))
    else:
        ps = {out: main_rows[out]["p"] for out in H1_OUT}
    adj = holm(ps)
    for out in H1_OUT:
        if draws:
            main_rows[out]["p_ri"] = ps[out]; main_rows[out]["ri_draws"] = n
        main_rows[out]["p_holm"] = adj[out]


def h1_count(p, rows):
    s = m09.design(p, ["conf", "elec"])
    s = s[s.month <= END]
    s = s.assign(lcases=np.log1p(s.cases))
    terms = usable(s, [f"{ev}_{b}" for ev in ("conf", "elec") for b in BINS])
    fit = pf.fepois(f"nA ~ {' + '.join(terms)} + lcases | country + month", data=s, vcov={"CRV1": "country"})
    est, se = contrast(fit, "conf_m0", "conf_ref")
    rows.append(row("H1 secondary: set A count, Poisson + log(1+cases)", "conf m0 - ref", est, se,
                    "pois", 2 * (1 - stats.norm.cdf(abs(est / se)))))


EVS2 = ["conf_old", "conf_new", "elec_old", "elec_new", "elec_fut"]
H2_TERMS = (("elec_new_runup", "elec_new_ref"), ("conf_new_m0", "conf_new_ref"))


def h2_fit(q, verbose=True):
    s = m09.design(q, EVS2)
    s = s[s.month <= END]
    all_terms = [f"{ev}_{b}" for ev in EVS2 for b in BINS]
    terms = usable(s, all_terms) if verbose else [t for t in all_terms if s[t].abs().sum() > 0]
    return pf.fepois(f"cases ~ {' + '.join(terms)} | country + month", data=s, vcov={"CRV1": "country"})


def h2_ri(p, data, conf_filter, observed, draws, seed=2026):
    """One-sided randomisation-inference p-values for the H2 contrasts."""
    rng = np.random.default_rng(seed)
    hits = np.zeros(len(H2_TERMS)); n = 0
    for _ in range(draws):
        q = treatments(p[CASECOLS], data, conf_filter, rng, "new_window")
        try:
            fit = h2_fit(q, verbose=False)
        except Exception:
            continue
        ests = [contrast(fit, t, r)[0] for t, r in H2_TERMS]
        if any(np.isnan(ests)):
            continue
        hits += np.array(ests) >= np.array(observed); n += 1
    return (1 + hits) / (1 + n), n


def h2(p, label, rows, data=None, conf_filter=None, draws=0):
    fit = h2_fit(p)
    obs = []
    for (t, r), name, lab, note in zip(H2_TERMS, ("H2a", "H2b"),
                                       ("new elections: runup - ref (one-sided, rise)",
                                        "new confrontations: m0 - ref (one-sided, rise)"),
                                       ("descriptive; consistent with no rise if p_ri >= 0.05 and hi90 < +22%",
                                        "descriptive; consistent with a rise if p_ri < 0.05")):
        est, se = contrast(fit, t, r)
        obs.append(est)
        rows.append(row(f"{label} {name}", lab, est, se, "pois", 1 - stats.norm.cdf(est / se), note))
        rows[-1]["hi90"] = 100 * np.expm1(est + 1.645 * se)
        if name == "H2a":
            rows[-1]["below_bound"] = bool(est + 1.645 * se < BOUND)
    if draws:
        pri, n = h2_ri(p, data, conf_filter, obs, draws)
        for k in (1, 2):
            rows[-k]["p_ri"] = pri[2 - k]
            rows[-k]["ri_draws"] = n
    for ev, b in (("elec_old", "runup"), ("conf_old", "m0"), ("conf_new", "post13")):
        e2, s2 = contrast(fit, f"{ev}_{b}", f"{ev}_ref")
        rows.append(row(f"{label} secondary", f"{ev}: {b} - ref", e2, s2, "pois",
                        2 * (1 - stats.norm.cdf(abs(e2 / s2)))))
    # Exploratory period contrast (not an AI test): (new m0 - new ref) - (old m0 - old ref)
    b, V = fit.coef(), fit._vcov
    idx = {n: i for i, n in enumerate(fit._coefnames)}
    need = {"conf_new_m0": 1, "conf_new_ref": -1, "conf_old_m0": -1, "conf_old_ref": 1}
    if all(n in idx for n in need):
        a = np.zeros(len(b))
        for n, w in need.items():
            a[idx[n]] = w
        est, se = float(a @ b.values), float(np.sqrt(a @ V @ a))
        rows.append({"test": f"{label} EXPLORATORY period contrast",
                     "term": "conf m0 effect: new minus old (ratio of rate ratios, %)",
                     "estimate": 100 * np.expm1(est), "lo95": 100 * np.expm1(est - 1.96 * se),
                     "hi95": 100 * np.expm1(est + 1.96 * se), "unit": "% change",
                     "p": 2 * (1 - stats.norm.cdf(abs(est / se))), "note": "exploratory; clustered SE"})


def main():
    data = Path(sys.argv[1])
    synthetic = "--synthetic" in sys.argv
    if synthetic:
        cases = cases_synthetic()
        print("SYNTHETIC cases: results are meaningless; this run only checks the code.")
    else:
        cases = cases_mcp(Path(sys.argv[2]))  # one source for the whole period (full API pull)
    p = country_month(cases)
    print(f"panel: {int((p.month <= END).sum())} country-months, {int(p.cases.sum())} case-country pairs")

    draws = int(sys.argv[sys.argv.index("--draws") + 1]) if "--draws" in sys.argv else 1000
    rows = []
    base = treatments(p, data)
    h1(base, "H1", rows, data, None, draws)          # confirmatory
    h2(base, "", rows, data, None, draws)            # registered descriptive check
    h1_count(base, rows)
    # Secondary: strict list and no-wave list (clustered p only)
    strict = lambda e: (e.any_wave == 0) & (e.parliament_only == 0) & (e.first_act_month_only == 0) & (e.all_search_only == 0)
    nowave = lambda e: e.any_wave == 0
    for lab, flt in (("strict list", strict), ("no waves", nowave)):
        q = treatments(p, data, flt)
        h1(q, f"H1 secondary ({lab})", rows)
        h2(q, f"secondary ({lab})", rows)

    out = pd.DataFrame(rows)
    path = data / f"derived/prereg_results{'_synthetic' if synthetic else ''}.csv"
    out.to_csv(path, index=False)
    with pd.option_context("display.width", 250, "display.max_colwidth", 70):
        print(out.round(3).to_string(index=False))
    print("written:", path)


if __name__ == "__main__":
    main()
