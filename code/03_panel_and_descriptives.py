"""Build the country-month panel with election timing, and draw the raw descriptive figures.

Usage: uv run --with pandas --with pyarrow --with matplotlib python -I \
    code/03_panel_and_descriptives.py <hf_parquet> <elections_csv> <derived_dir> <figures_dir>

No model is estimated here. Figures show raw means only.
"""
import ast
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

SAMPLE = [
    "Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czech Republic", "Denmark",
    "Estonia", "Finland", "France", "Germany", "Greece", "Hungary", "Ireland", "Italy",
    "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal",
    "Romania", "Slovakia", "Slovenia", "Spain", "Sweden", "UK", "Norway",
]
ALIASES = {"The Netherlands": "Netherlands", "United Kingdom": "UK"}
BALTICS = ["Estonia", "Latvia", "Lithuania"]
ELECTION_TAGS = {"Elections", "Manipulated elections/referendum", "election meddling",
                 "Referendum", "European elections"}
INVASION = pd.Period("2022-02", freq="M")
LEAD, LAG = 12, 6
MONTHS = pd.period_range("2015-01", "2025-06", freq="M")


def as_list(x):
    if x is None:
        return []
    if isinstance(x, str):
        try:
            x = ast.literal_eval(x)
        except (ValueError, SyntaxError):
            return [x]
    return [str(v).strip() for v in x if str(v).strip()]


def build_cases(path):
    df = pd.read_parquet(path, columns=["link", "publication_date", "countries", "tags"])
    df["month"] = pd.to_datetime(df["publication_date"]).dt.to_period("M")
    df["countries"] = df["countries"].map(as_list).map(
        lambda r: r + BALTICS if "Baltic states" in r else r)
    df["election_tag"] = df["tags"].map(as_list).map(lambda t: bool(ELECTION_TAGS & set(t)))
    ex = df.explode("countries").dropna(subset=["countries"])
    ex["country"] = ex["countries"].replace(ALIASES)
    ex = ex[ex["country"].isin(SAMPLE)].drop_duplicates(["link", "country"])
    idx = pd.MultiIndex.from_product([SAMPLE, MONTHS], names=["country", "month"])
    panel = pd.DataFrame({
        "cases": ex.groupby(["country", "month"]).size(),
        "cases_no_election_tag": ex[~ex["election_tag"]].groupby(["country", "month"]).size(),
    }).reindex(idx, fill_value=0).fillna(0).astype(int).reset_index()
    total = df.groupby("month").size().reindex(MONTHS, fill_value=0).rename("all_cases")
    panel = panel.merge(total, left_on="month", right_index=True)
    panel["share"] = panel["cases"] / panel["all_cases"]
    return panel, total


def build_events(path):
    e = pd.read_csv(path)
    e["country"] = e["country"].replace(ALIASES)
    e["date"] = pd.to_datetime(e["date_round1"].fillna(e["date_round2"]))
    e["emonth"] = e["date"].dt.to_period("M")
    e["main"] = (e["type"] == "parliamentary") | (e["president_powerful"] == 1)
    e["notice_days"] = (e["date"] - pd.to_datetime(e["date_called"])).dt.days
    return e[e["main"]].reset_index(drop=True)


def attach_events(panel, ev):
    """Each country-month takes its nearest main election; rel = months from that election."""
    rows = []
    for c, g in panel.groupby("country"):
        evc = ev[ev["country"] == c]
        for m in g["month"]:
            best = None
            for _, r in evc.iterrows():
                rel = (m - r["emonth"]).n
                if best is None or abs(rel) < abs(best[0]):
                    best = (rel, r)
            if best is None:
                rows.append((c, m, None, None, None, None, None))
            else:
                rel, r = best
                rows.append((c, m, rel, r["date"].date().isoformat(), r["type"], int(r["early"]),
                             r["notice_days"]))
    t = pd.DataFrame(rows, columns=["country", "month", "rel", "event_date", "event_type",
                                    "event_early", "event_notice_days"])
    out = panel.merge(t, on=["country", "month"])
    out["in_window"] = out["rel"].between(-LEAD, LAG)
    out["post_invasion"] = out["month"] >= INVASION
    return out


def event_profile(p, value):
    w = p[p["in_window"]]
    return w.groupby("rel")[value].mean()


def main(parquet, elections, derived, figs):
    panel, total = build_cases(parquet)
    ev = build_events(elections)
    p = attach_events(panel, ev)
    # Country-relative outcome: cases divided by the country's own mean in the same period.
    p["period"] = p["post_invasion"].map({False: "2015-01 to 2022-01", True: "2022-02 to 2025-06"})
    p["rel_cases"] = p["cases"] / p.groupby(["country", "period"])["cases"].transform("mean")
    top14 = p.groupby("country")["cases"].sum().sort_values(ascending=False).head(14).index
    p["top14"] = p["country"].isin(top14)
    out = p.copy()
    out["month"] = out["month"].astype(str)
    out.to_csv(f"{derived}/panel.csv", index=False)

    evw = ev[(ev["emonth"] >= MONTHS[0]) & (ev["emonth"] <= MONTHS[-1])]
    print("main events in window:", len(evw), "| early:", int(evw["early"].sum()),
          "| notice_days known:", int(evw["notice_days"].notna().sum()),
          "| notice <= 60 days:", int((evw["notice_days"] <= 60).sum()))
    print("country-months:", len(p), "| inside an event window:", int(p["in_window"].sum()))

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    # Figure 1: logging volume over time.
    fig, ax = plt.subplots(figsize=(8, 3.6))
    x = total.index.to_timestamp()
    ax.plot(x, total.values, color="0.6", lw=1.2, label="All cases")
    s = p.groupby("month")["cases"].sum()
    ax.plot(s.index.to_timestamp(), s.values, color="black", lw=1.4, ls="--",
            label="Case-country pairs, 29 sample countries")
    ax.axvline(INVASION.to_timestamp(), color="black", lw=0.8, ls=":")
    ax.text(INVASION.to_timestamp(), ax.get_ylim()[1] * 0.95, " Feb 2022", va="top")
    ax.set_ylabel("Cases logged per month")
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(f"{figs}/fig1_cases_over_time.png", dpi=160); plt.close(fig)

    # Figure 2: totals by country.
    tot = p.groupby("country")["cases"].sum().sort_values()
    fig, ax = plt.subplots(figsize=(6, 7))
    ax.barh(tot.index, tot.values, color=["black" if c in top14 else "0.7" for c in tot.index])
    ax.set_xlabel("Cases naming the country, Jan 2015 to Jun 2025 (black = top 14)")
    fig.tight_layout(); fig.savefig(f"{figs}/fig2_cases_by_country.png", dpi=160); plt.close(fig)

    # Figure 3: raw event-time profiles.
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for ax, value, label in ((axes[0], "cases", "Mean cases per country-month"),
                             (axes[1], "rel_cases", "Cases relative to country mean (1 = average)")):
        for sub, style, name in ((p, dict(color="black", marker="o", ls="-"), "All 29"),
                                 (p[p["top14"]], dict(color="0.5", marker="s", ls="--"), "Top 14")):
            prof = event_profile(sub, value)
            ax.plot(prof.index, prof.values, ms=4, lw=1.3, label=name, **style)
        ax.axvline(0, color="black", lw=0.8, ls=":")
        ax.set_xlabel("Months from election"); ax.set_ylabel(label); ax.legend(frameon=False)
    axes[1].axhline(1, color="0.8", lw=0.8)
    fig.tight_layout(); fig.savefig(f"{figs}/fig3_event_time_raw.png", dpi=160); plt.close(fig)

    # Figure 4: before and after the invasion, country-relative outcome.
    fig, ax = plt.subplots(figsize=(6, 3.8))
    for per, style in (("2015-01 to 2022-01", dict(color="black", marker="o", ls="-")),
                       ("2022-02 to 2025-06", dict(color="0.5", marker="^", ls="--"))):
        prof = event_profile(p[p["period"] == per], "rel_cases")
        ax.plot(prof.index, prof.values, ms=4, lw=1.3, label=per, **style)
    ax.axvline(0, color="black", lw=0.8, ls=":"); ax.axhline(1, color="0.8", lw=0.8)
    ax.set_xlabel("Months from election"); ax.set_ylabel("Cases relative to country mean")
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(f"{figs}/fig4_event_time_by_period.png", dpi=160); plt.close(fig)

    print("\nraw event-time means (all 29): cases | relative | n country-months")
    w = p[p["in_window"]]
    tab = w.groupby("rel").agg(cases=("cases", "mean"), rel_cases=("rel_cases", "mean"),
                               share=("share", "mean"), n=("cases", "size"))
    tab["share"] = tab["share"] * 100
    print(tab.round(3).to_string())
    print("\noutside any window: mean cases", round(p[~p["in_window"]]["cases"].mean(), 3),
          "| relative", round(p[~p["in_window"]]["rel_cases"].mean(), 3))
    print("\nrelative cases by period, pooled months -3..0 vs -12..-7:")
    for per, g in w.groupby("period"):
        print(" ", per, "| -3..0:", round(g[g["rel"].between(-3, 0)]["rel_cases"].mean(), 3),
              "| -12..-7:", round(g[g["rel"].between(-12, -7)]["rel_cases"].mean(), 3),
              "| +1..+6:", round(g[g["rel"].between(1, 6)]["rel_cases"].mean(), 3))


if __name__ == "__main__":
    main(*sys.argv[1:5])
