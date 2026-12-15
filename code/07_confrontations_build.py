"""Merge the hand-coded confrontation lists and collapse acts into events.

Inputs (in <in_dir>): {russia,china,turkey}.csv (first pass), optional
{power}_addendum.csv (second pass) and {power}_corrections.csv.
Outputs:
  <coded_dir>/confrontation_acts.csv   one row per coded act, corrections applied
  <derived_dir>/confrontation_events.csv  acts collapsed into events

Event rule (approved 10 Dec 2026): acts in the same power-country pair within
30 days of an event's first act form one event, dated at the first act.
MIL acts are a separate check list and never enter the main events.
Each event keeps flags so robustness checks can drop waves, parliament-only
events, month-only dates and SEARCH_ONLY sources.

Usage: python -I 07_confrontations_build.py <in_dir> <coded_dir> <derived_dir>
"""
import sys
from pathlib import Path

import pandas as pd

POWERS = ["russia", "china"]  # Turkey dropped from scope, 10 Dec 2026; its first-pass list is kept in the scratch folder only
CODES = {"EXP", "ATT", "BAN", "REC", "LEG", "BLK", "MIL"}
FIXABLE = {"date", "code", "wave", "date_confidence", "source_status", "source_url", "parliament_vote",
           "description", "notes", "n_expelled"}
MERGE_DAYS = 30


def load(in_dir, power):
    parts = [pd.read_csv(in_dir / f"{power}.csv", dtype=str, keep_default_na=False).assign(pass_="first")]
    add = in_dir / f"{power}_addendum.csv"
    if add.exists():
        parts.append(pd.read_csv(add, dtype=str, keep_default_na=False).assign(pass_="second"))
    acts = pd.concat(parts, ignore_index=True)
    acts["date_coded"] = acts.date  # corrections match on the date as first coded
    corr = in_dir / f"{power}_corrections.csv"
    if corr.exists():
        for _, c in pd.read_csv(corr, dtype=str, keep_default_na=False).iterrows():
            hit = (acts.country == c.country) & (acts.date_coded == c.date_in_file)
            if hit.sum() != 1:
                print(f"  {power}: correction not applied, {hit.sum()} matches: {c.country} {c.date_in_file} {c.field}")
                continue
            if c.field == "row" and c.correct_value.startswith("DELETE"):
                print(f"  {power}: deleted {c.country} {c.date_in_file}: {c.reason[:100]}")
                acts = acts[~hit]
                continue
            if c.field not in FIXABLE:
                print(f"  {power}: unknown correction field {c.field!r}, not applied")
                continue
            if c.field == "notes":  # notes corrections add to the notes, never replace them
                acts.loc[hit, "notes"] += f" [NOTE ADDED: {c.correct_value}]"
                continue
            acts.loc[hit, c.field] = c.correct_value
            acts.loc[hit, "notes"] += f" [CORRECTED {c.field}: {c.reason}]"
    return acts


def collapse(acts):
    rows = []
    for (power, country), g in acts.sort_values("when").groupby(["power", "country"]):
        start, members = None, []
        for _, a in g.iterrows():
            if start is not None and (a.when - start).days <= MERGE_DAYS:
                members.append(a)
                continue
            if members:
                rows.append(summarise(power, country, members))
            start, members = a.when, [a]
        if members:
            rows.append(summarise(power, country, members))
    return pd.DataFrame(rows)


def summarise(power, country, m):
    m = pd.DataFrame(m)
    return {
        "power": power, "country": country, "date": m.when.min().date().isoformat(),
        "n_acts": len(m), "codes": "+".join(sorted(set(m.code))),
        "wave": "+".join(sorted({w for w in m.wave if w})),
        "any_wave": int((m.wave != "").any()),
        "parliament_only": int((m.parliament_vote == "1").all()),
        "first_act_month_only": int(m.iloc[0].date_confidence != "exact"),
        "all_search_only": int((m.source_status != "OPENED").all()),
        "all_regulator": int((m.regulator == 1).all()),
        "any_borderline": int((m.borderline == 1).any()),
        "description": " | ".join(m.description.str.slice(0, 120)),
    }


def main():
    in_dir, coded, derived = (Path(p) for p in sys.argv[1:4])
    acts = pd.concat([load(in_dir, p) for p in POWERS], ignore_index=True)
    # Second acts split out of merged rows after the audit (hand-coded, 10 Dec 2026)
    splits = pd.read_csv(coded / "confrontation_splits.csv", dtype=str, keep_default_na=False)
    acts = pd.concat([acts, splits.drop(columns="parent_date").assign(pass_="split")], ignore_index=True)
    # Flags: regulator acts (ruled to count, flagged 10 Dec 2026); BORDERLINE from coders' notes
    flags = pd.read_csv(coded / "confrontation_flags.csv", dtype=str)
    reg = set(zip(flags.power, flags.country, flags.date))
    acts["regulator"] = [int(k in reg) for k in zip(acts.power, acts.country, acts.date)]
    missing = reg - set(zip(acts.power, acts.country, acts.date))
    assert not missing, f"flags with no matching act: {missing}"
    acts["borderline"] = acts.notes.str.contains("BORDERLINE", case=False).astype(int)
    acts["when"] = pd.to_datetime(acts.date, errors="raise")
    assert set(acts.code) <= CODES, set(acts.code) - CODES
    assert acts.when.between("2015-01-01", "2026-11-30").all()
    dups = acts.duplicated(["power", "country", "date", "code"], keep=False)
    if dups.any():
        print("duplicate acts (same power, country, date, code):")
        print(acts.loc[dups, ["power", "country", "date", "code", "pass_"]].to_string())
    acts.drop(columns="when").to_csv(coded / "confrontation_acts.csv", index=False)

    main_ev = collapse(acts[acts.code != "MIL"]).assign(list="main")
    mil_ev = collapse(acts[acts.code == "MIL"]).assign(list="mil_check")
    ev = pd.concat([main_ev, mil_ev], ignore_index=True)
    ev.to_csv(derived / "confrontation_events.csv", index=False)

    print(acts.groupby(["power", "pass_"]).size().unstack(fill_value=0).to_string())
    m = main_ev
    print("\nmain events:", m.groupby("power").size().to_dict())
    print("main events, no waves:", m[m.any_wave == 0].groupby("power").size().to_dict())
    print("main events, strict (no waves, not parliament-only, exact date, opened source):",
          m[(m.any_wave == 0) & (m.parliament_only == 0) & (m.first_act_month_only == 0)
            & (m.all_search_only == 0)].groupby("power").size().to_dict())
    print("main events that are regulator-only:", m[m.all_regulator == 1].groupby("power").size().to_dict())
    print("main events with a borderline act:", m[m.any_borderline == 1].groupby("power").size().to_dict())
    m = m.assign(y=m.date.str[:4])
    print(m.groupby(["power", "y"]).size().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
