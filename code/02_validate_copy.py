"""Validate the Hugging Face copy of EUvsDisinfo against an independent scrape.

Usage: uv run --with pandas --with pyarrow python -I code/02_validate_copy.py <hf_parquet> <mendeley_csv>

The second scrape is Barbaro and Skumanich (2023), 14,497 cases to 22 November 2022.
Cases are matched on the URL slug; then date and country tags are compared.
"""
import sys

import pandas as pd


def slug(s):
    return s.str.rstrip("/").str.split("/").str[-1].str.lower()


def main(hf_path, md_path):
    hf = pd.read_parquet(hf_path, columns=["link", "publication_date", "countries", "title"])
    md = pd.read_csv(md_path)
    hf["slug"] = slug(hf["link"])
    md["slug"] = slug(md["Links"])
    hf["date"] = pd.to_datetime(hf["publication_date"]).dt.normalize()
    md["date"] = pd.to_datetime(md["Date"], format="%d.%m.%Y", errors="coerce")
    print("hf rows", len(hf), "| mendeley rows", len(md), "| mendeley bad dates", md["date"].isna().sum())
    print("duplicate slugs: hf", hf["slug"].duplicated().sum(), "| mendeley", md["slug"].duplicated().sum())

    cutoff = md["date"].max()
    hf_pre = hf[hf["date"] <= cutoff]
    print("\ncutoff", cutoff.date(), "| hf cases to cutoff", len(hf_pre), "| mendeley", len(md))

    m = hf_pre.merge(md.drop_duplicates("slug"), on="slug", how="outer", suffixes=("_hf", "_md"), indicator=True)
    print(m["_merge"].value_counts().to_dict())
    both = m[m["_merge"] == "both"].copy()
    print("\nmatched cases:", len(both))
    print("date equal:", round((both["date_hf"] == both["date_md"]).mean(), 4),
          "| max abs day gap:", (both["date_hf"] - both["date_md"]).abs().max())

    def cset_hf(x):
        return frozenset(str(v).strip() for v in x if str(v).strip())

    def cset_md(x):
        return frozenset(v.strip() for v in str(x).split(",") if v.strip() and v.strip() != "nan")

    both["c_hf"] = both["countries"].map(cset_hf)
    both["c_md"] = both["Country"].map(cset_md)
    print("country sets equal:", round((both["c_hf"] == both["c_md"]).mean(), 4))
    diff = both[both["c_hf"] != both["c_md"]]
    print("examples of country differences:")
    for _, r in diff.head(5).iterrows():
        print("  ", r["slug"][:60], "| hf", sorted(r["c_hf"]), "| md", sorted(r["c_md"]))

    for side, name in (("left_only", "in hf only"), ("right_only", "in mendeley only")):
        sub = m[m["_merge"] == side]
        d = sub["date_hf"] if side == "left_only" else sub["date_md"]
        print(f"\n{name}: {len(sub)} | by year:", d.dt.year.value_counts().sort_index().to_dict())

    # Monthly totals: correlation between the two sources up to the cutoff.
    a = hf_pre.groupby(hf_pre["date"].dt.to_period("M")).size()
    b = md.groupby(md["date"].dt.to_period("M")).size()
    j = pd.concat([a, b], axis=1, keys=["hf", "md"]).fillna(0)
    print("\nmonthly totals: correlation", round(j["hf"].corr(j["md"]), 4),
          "| mean abs gap", round((j["hf"] - j["md"]).abs().mean(), 2), "| months", len(j))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
