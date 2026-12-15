"""Build the power x country panels (monthly and weekly) for Russia and China.

Outcome A (both powers): articles by the power's state outlets that involve each
European country, from the filtered GDELT 1.0 event files
(code/06_gdelt_build.py). An article is a distinct source URL; it involves a
country when one of its events has that country as Actor1 or Actor2 country.
Also: all articles by the power's outlets that month (the denominator), and the
conflict share (QuadClass 3 or 4) and mean tone of the country's events.

Outcome B (Russia only): EUvsDisinfo cases discussing the country
(derived/country_month_cases_api.csv from the API pull, January 2015 to June 2025;
the Hugging Face counts are kept in euvs_cases_hf as a check).

Treatments: confrontation events (derived/confrontation_events.csv, main list)
and elections (every coded/elections_*.csv, round-1 dates).

Dating: GDELT's SQLDATE is the event date. Rows whose event date falls outside
the month of the daily files they came from are dropped (they refer to past
events). Weekly counts use the event date as the best available proxy.

Usage: python -I 08_build_panels.py <data_dir>
Writes <data_dir>/derived/panel_month.csv and panel_week.csv.
"""
import re
import sys
from pathlib import Path

import pandas as pd

OUTLETS = {
    "Russia": ("rt.com", "sputniknews.com", "sputnikglobe.com", "tass.com", "tass.ru"),
    "China": ("xinhuanet.com", "news.cn", "globaltimes.cn", "people.cn", "people.com.cn",
              "chinadaily.com.cn", "cgtn.com", "ecns.cn", "china.org.cn"),
}
ISO3 = {
    "AUT": "Austria", "BEL": "Belgium", "BGR": "Bulgaria", "HRV": "Croatia", "CYP": "Cyprus",
    "CZE": "Czech Republic", "DNK": "Denmark", "EST": "Estonia", "FIN": "Finland",
    "FRA": "France", "DEU": "Germany", "GRC": "Greece", "HUN": "Hungary", "IRL": "Ireland",
    "ITA": "Italy", "LVA": "Latvia", "LTU": "Lithuania", "LUX": "Luxembourg", "MLT": "Malta",
    "NLD": "Netherlands", "POL": "Poland", "PRT": "Portugal", "ROU": "Romania",
    "SVK": "Slovakia", "SVN": "Slovenia", "ESP": "Spain", "SWE": "Sweden",
    "GBR": "United Kingdom", "NOR": "Norway",
}
START, END = "2015-01", "2026-11"  # December 2026 is partial in the download


def outlet_power(domains):
    out = pd.Series(pd.NA, index=domains.index, dtype="object")
    for power, regs in OUTLETS.items():
        rx = r"(?:^|\.)(?:" + "|".join(re.escape(r) for r in regs) + r")$"
        out[domains.str.contains(rx, regex=True)] = power
    return out


def read_gdelt(gdir):
    """Return (country rows, outlet totals) for the two powers' outlets."""
    cty, tot = [], []
    for f in sorted(gdir.glob("*.parquet")):
        if not (START <= f.stem <= END):
            continue
        d = pd.read_parquet(f, columns=["date", "a1", "a2", "quad", "tone", "domain", "url", "kind"])
        d = d[d.kind != "dyad"]
        d["power"] = outlet_power(d.domain)
        d = d.dropna(subset=["power"])
        d["day"] = pd.to_datetime(d.date, format="%Y%m%d", errors="coerce")
        # SQLDATE is the event date, not the publication date; keep events dated in
        # the month of the daily files they were published in (the file's month).
        d = d[d.day.dt.to_period("M").astype(str) == f.stem]
        tot.append(d[["power", "day", "url"]].drop_duplicates(["power", "url"]))
        long = pd.concat([d.assign(iso=d.a1), d.assign(iso=d.a2)])
        long = long[long.iso.isin(ISO3)].drop_duplicates(["power", "iso", "url", "quad", "tone"])
        cty.append(long[["power", "iso", "day", "url", "quad", "tone"]])
        print(f.stem, len(d), "outlet rows,", long.url.nunique(), "country-linked articles", flush=True)
    return pd.concat(cty, ignore_index=True), pd.concat(tot, ignore_index=True)


def aggregate(cty, tot, unit):
    key = "month" if unit == "M" else "week"
    for d in (cty, tot):
        d[key] = d.day.dt.to_period("M").astype(str) if unit == "M" else \
            (d.day - pd.to_timedelta(d.day.dt.day_of_week, unit="D")).dt.date.astype(str)
    tot_ = tot.drop_duplicates(["power", "url"]).groupby(["power", key]).url.nunique().rename("articles_total")
    first = cty.sort_values("day").drop_duplicates(["power", "iso", "url"])
    art = first.groupby(["power", "iso", key]).url.nunique().rename("articles")
    ev = cty.groupby(["power", "iso", key]).agg(
        events=("url", "size"),
        conflict_share=("quad", lambda q: (q >= 3).mean()),
        tone_mean=("tone", "mean"))
    periods = sorted(tot_.index.get_level_values(key).unique())
    grid = pd.MultiIndex.from_product([list(OUTLETS), list(ISO3), periods], names=["power", "iso", key])
    p = pd.DataFrame(index=grid).join(art).join(ev).reset_index()
    p = p.merge(tot_.reset_index(), on=["power", key], how="left")
    p[["articles", "events"]] = p[["articles", "events"]].fillna(0).astype(int)
    p["country"] = p.iso.map(ISO3)
    p["share"] = p.articles / p.articles_total
    return p


def add_treatments(p, data, key):
    ev = pd.read_csv(data / "derived/confrontation_events.csv")
    ev = ev[ev.list == "main"]
    el = pd.concat([pd.read_csv(f) for f in sorted((data / "coded").glob("elections_*.csv"))])
    el = el.drop_duplicates(["country", "type", "date_round1"])
    el = el[(el.type == "parliamentary") | (el.president_powerful == 1)]
    el = el.assign(date=el.date_round1)
    for name, src in (("conf", ev), ("elec", el)):
        d = pd.to_datetime(src.date)
        src = src.assign(**{key: d.dt.to_period("M").astype(str) if key == "month" else
                            (d - pd.to_timedelta(d.dt.day_of_week, unit="D")).dt.date.astype(str)})
        cols = ["country", key] + (["power"] if "power" in src else [])
        c = src.groupby(cols).size().rename(f"n_{name}").reset_index()
        p = p.merge(c, on=cols, how="left")
        p[f"n_{name}"] = p[f"n_{name}"].fillna(0).astype(int)
    if key == "month":
        strict = ev[(ev.any_wave == 0) & (ev.parliament_only == 0) & (ev.first_act_month_only == 0)
                    & (ev.all_search_only == 0)]
        c = strict.assign(month=pd.to_datetime(strict.date).dt.to_period("M").astype(str)) \
            .groupby(["power", "country", "month"]).size().rename("n_conf_strict").reset_index()
        p = p.merge(c, on=["power", "country", "month"], how="left")
        p["n_conf_strict"] = p.n_conf_strict.fillna(0).astype(int)
    return p


def main():
    data = Path(sys.argv[1])
    cty, tot = read_gdelt(data / "raw/gdelt_events")
    daily = pd.read_csv(data / "raw/gdelt_events/daily_totals.csv").drop_duplicates("date", keep="last")
    daily["month"] = daily.date.str[:7]
    missing = daily[daily.rows.isna()].groupby("month").size().rename("gdelt_missing_days")

    m = aggregate(cty, tot, "M")
    m = add_treatments(m, data, "month").merge(missing.reset_index(), on="month", how="left")
    m["gdelt_missing_days"] = m.gdelt_missing_days.fillna(0).astype(int)
    # Cases: the API pull is the source (code/16); the Hugging Face counts are kept as a check.
    eu = pd.read_csv(data / "derived/country_month_cases_api.csv")
    eu = eu.rename(columns={"cases": "euvs_cases", "all_cases": "euvs_all", "share": "euvs_share"})
    m = m.merge(eu.assign(power="Russia"), on=["power", "country", "month"], how="left")
    hf = pd.read_csv(data / "derived/country_month_cases.csv").replace({"country": {"UK": "United Kingdom"}})
    hf = hf.rename(columns={"cases": "euvs_cases_hf"})[["country", "month", "euvs_cases_hf"]]
    m = m.merge(hf.assign(power="Russia"), on=["power", "country", "month"], how="left")
    m.to_csv(data / "derived/panel_month.csv", index=False)

    w = aggregate(cty, tot, "W")
    w = add_treatments(w, data, "week")
    w.to_csv(data / "derived/panel_week.csv", index=False)

    print("\nmonthly panel", m.shape, "weekly panel", w.shape)
    print("unmatched EUvsDisinfo countries:", sorted(set(eu.country) - set(ISO3.values())))
    print(m.groupby("power")[["articles", "n_conf", "n_conf_strict", "n_elec"]].sum().to_string())


if __name__ == "__main__":
    main()
