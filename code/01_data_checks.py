"""Step 1 data checks for the EUvsDisinfo cases copy.

Usage: uv run --with pandas --with pyarrow python -I code/01_data_checks.py <parquet> <out_dir>

Answers three questions before any modelling:
1. What do the `countries` and `article_language` fields hold, and how complete are they?
2. Does total logging volume swing over time (monitoring effort)?
3. How many cases name each of the 29 sample countries per month (power)?
"""
import ast
import sys
from collections import Counter

import pandas as pd

SAMPLE = [
    "Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czech Republic", "Denmark",
    "Estonia", "Finland", "France", "Germany", "Greece", "Hungary", "Ireland", "Italy",
    "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal",
    "Romania", "Slovakia", "Slovenia", "Spain", "Sweden", "UK", "Norway",
]
# Tag spellings in the source that map to a sample country (filled after inspecting the tags).
ALIASES = {"Czechia": "Czech Republic", "United Kingdom": "UK", "The Netherlands": "Netherlands"}


def as_list(x):
    if x is None:
        return []
    if isinstance(x, str):
        try:
            x = ast.literal_eval(x)
        except (ValueError, SyntaxError):
            return [x]
    return [str(v).strip() for v in x if str(v).strip()]


def main(path, out_dir):
    df = pd.read_parquet(path)
    print("rows", len(df), "| columns", list(df.columns))
    df["date"] = pd.to_datetime(df["publication_date"], errors="coerce")
    print("date range", df["date"].min(), df["date"].max(), "| missing dates", df["date"].isna().sum())
    print("duplicate links", df["link"].duplicated().sum())

    for col in ["countries", "article_language", "outlet", "tags"]:
        df[col] = df[col].map(as_list)
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.to_period("M")

    print("\n== cases per year, and share with non-empty language / countries")
    yr = df.groupby("year").agg(
        cases=("link", "size"),
        has_lang=("article_language", lambda s: (s.map(len) > 0).mean()),
        has_country=("countries", lambda s: (s.map(len) > 0).mean()),
        mean_n_countries=("countries", lambda s: s.map(len).mean()),
    )
    print(yr.round(2).to_string())

    print("\n== top 40 country tags")
    ctag = Counter(c for row in df["countries"] for c in row)
    print(ctag.most_common(40))
    print("tags not matched to sample but containing sample-like names:",
          [c for c in ctag if any(k in c for k in ("Czech", "Kingdom", "Britain", "Nether", "Slovak"))])

    print("\n== top 30 languages")
    print(Counter(c for row in df["article_language"] for c in row).most_common(30))

    print("\n== election-related tags")
    ttag = Counter(t for row in df["tags"] for t in row)
    print([(t, n) for t, n in ttag.most_common() if any(k in t.lower() for k in ("elect", "vot", "referend", "campaign"))])

    # Country-month panel: one row per case-country pair, restricted to the sample.
    # "Baltic states" counts for Estonia, Latvia and Lithuania (agreed 8 Dec 2026).
    baltic = df["countries"].map(lambda r: "Baltic states" in r)
    print("\ncases tagged 'Baltic states':", int(baltic.sum()))
    df.loc[baltic, "countries"] = df.loc[baltic, "countries"].map(lambda r: r + ["Estonia", "Latvia", "Lithuania"])
    ex = df[["link", "month", "year", "countries"]].explode("countries").dropna(subset=["countries"])
    ex["country"] = ex["countries"].replace(ALIASES)
    ex = ex[ex["country"].isin(SAMPLE)].drop_duplicates(["link", "country"])
    months = pd.period_range("2015-01", "2025-06", freq="M")
    panel = (
        ex.groupby(["country", "month"]).size()
        .reindex(pd.MultiIndex.from_product([SAMPLE, months], names=["country", "month"]), fill_value=0)
        .rename("cases").reset_index()
    )
    total = df.groupby("month").size().reindex(months, fill_value=0).rename("all_cases")
    panel = panel.merge(total, left_on="month", right_index=True)
    panel["share"] = panel["cases"] / panel["all_cases"].where(panel["all_cases"] > 0)

    print("\n== sample: share of all cases naming at least one sample country:",
          round(ex["link"].nunique() / len(df), 3))
    print("share of all cases naming Ukraine:", round(df["countries"].map(lambda r: "Ukraine" in r).mean(), 3))

    print("\n== per-country totals and monthly distribution, 2015-01 to 2025-06")
    summ = panel.groupby("country")["cases"].agg(
        total="sum", mean="mean", median="median", share_zero=lambda s: (s == 0).mean(), max="max"
    ).sort_values("total", ascending=False)
    print(summ.round(2).to_string())
    print("\npanel: country-months", len(panel), "| zero share", round((panel["cases"] == 0).mean(), 3),
          "| mean", round(panel["cases"].mean(), 2))

    print("\n== sample-country cases by year (monitoring effort check)")
    py = panel.assign(year=panel["month"].dt.year).groupby("year").agg(sample_cases=("cases", "sum"))
    py["all_cases"] = df.groupby("year").size()
    print(py.to_string())

    panel["month"] = panel["month"].astype(str)
    panel.to_csv(f"{out_dir}/country_month_cases.csv", index=False)
    print(f"\nwrote {out_dir}/country_month_cases.csv")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
