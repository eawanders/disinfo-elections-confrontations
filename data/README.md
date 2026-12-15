# Data

Our own coded data (`coded/`, `raw/confrontations_coding/`) and the derived panels (`derived/`) are in this repository. Third-party raw files are not: `raw/` holds them locally and git ignores them. This file records where each one comes from.

## EUvsDisinfo disinformation cases

- **Original source:** EEAS East StratCom Task Force, EUvsDisinfo cases database, <https://euvsdisinfo.eu/disinformation-cases/>. The official site has no bulk download and refuses automated requests.
- **Copy used:** Hugging Face `NLP-UniBW/eu_vs_disinfo`, revision `979d1a1f6e571ee2384921777a0026179748275c`, downloaded 8 December 2026.
- **File:** `raw/euvsdisinfo_hf/train-00000-of-00001.parquet`, 43,980,617 bytes, SHA-256 `f2ff6353fa92d5b1cf1a5fcc652fe46ee1259a55e19c2cfe4a7827303950e97e` (matches the publisher's hash).
- **Contents:** 19,202 cases, 6 January 2015 to 15 July 2025. No duplicate links; no missing dates, titles or summaries. July 2025 is partial.
- **Zotero:** collection "Dahrendorf essay", tag `data-source`.

### Known limits

- The copy has no licence, no description and no documented scraping method.
- **Validated 8 December 2026** (`code/02_validate_copy.py`) against Barbaro and Skumanich (2023) for cases to 22 November 2022: 14,406 of 14,497 cases match on URL; dates agree in 100% of matches; country tags agree in 99.8%; monthly totals correlate at 0.998. 135 cases are in the copy only (114 from 2022, logged after the earlier scrape); 91 are in the earlier scrape only (77 from 2016 to 2017, consistent with cases later removed or renamed).
- Three cases (2019, 2021, 2025) were checked by hand against the live site on 8 December 2026: date, outlet, language, countries and tags all match. The site labels the field "Countries / regions discussed".
- Cases after November 2022 have no second scrape to compare with.
- `countries` lists countries a claim is about, not the audience it targets.
- `article_language` is empty for every case before 2021.
- A case is not an event: similar items can be grouped into one record, and cases can be edited or removed later.
- Case counts reflect the Task Force's monitoring choices as well as disinformation volume. Total cases a year range from 341 (2015) to 3,338 (2020).
- European Court of Auditors, Special Report 09/2021, paras 61 to 64, criticises the database's independence and records the 2018 Dutch misattribution episode.

### Second scrapes, for validation

- Barbaro and Skumanich (2023), Mendeley Data, DOI 10.17632/yhdtkszvgp.3: 14,497 cases to 22 November 2022, CC BY 4.0. File: `raw/euvsdisinfo_mendeley/euvsdisinfo_all_texts_rename.csv`, fetched from the authors' GitHub mirror (`FloFloB/Euvsdisinfo-dataset`, MIT) because Mendeley blocks automated downloads; SHA-256 `31c55724efcd704493adccb60ab669c31908920920cbb4d45f0c74e211b83994` matches the hash Mendeley publishes.
- Leite et al. (2024), Zenodo, DOI 10.5281/zenodo.10514307: about 18,000 article URLs to 1 August 2023, CC BY 4.0.

## Elections table (hand-coded)

- **File:** `coded/elections_2014_2025.csv`. 133 rows: 98 lower-house elections and 35 direct presidential elections in the 29 sample countries, 1 January 2014 to 31 December 2025. Compiled 8 December 2026.
- **Sources:** each date read from the election's English Wikipedia page (`source_url`). Lower-house dates to June 2023 also compared with ParlGov. No date was checked against an electoral commission site.
- **`early`:** 1 if a government collapse or failed government formation forced the election, or if a discretionary dissolution put it about 90 days or more before the latest regular date. ParlGov's own `early` column is inconsistent and was not used. Contestable rows are marked in `notes` (Croatia 2020 and 2024, Greece 2019 and May 2023, Ireland 2024, UK 2024, Malta 2022, Slovenia 2018, Denmark 2015).
- **`date_called`:** empty for 7 early elections where no date was verified.
- **`president_powerful`:** 1 for France, Poland, Romania, Lithuania, Portugal and Cyprus. Contestable for all but France and Cyprus.
- **Join key:** this table uses "United Kingdom"; the case panel uses "UK".
- **Not independently checked:** completeness for July 2023 to December 2025.

## GDELT 1.0 event files, filtered

- **Original source:** GDELT Project, daily event exports, <https://data.gdeltproject.org/events/>. Free to use with citation. English-language sources only.
- **Built by:** `code/06_gdelt_build.py`, run 8 to 10 December 2026, covering 1 January 2015 to 6 December 2026.
- **Files:** `raw/gdelt_events/YYYY-MM.parquet` (144 files, 961 MB) and `raw/gdelt_events/daily_totals.csv` (rows in each daily file).
- **Kept rows:** events between Russia, China, Turkey, India or the US and one of the 29 sample countries; and every event whose source URL is on one of 24 listed outlet domains (subdomains included). 31.7 million rows.
- **Missing days at source:** 20 of 4,358, including 14 June to 1 July 2025.
- **Known limits:**
  - Events are machine-coded and duplicated; counts are events, not articles. The panels count distinct URLs.
  - `date` (SQLDATE) is the event date, not the publication date. The panels drop events dated outside the month of their file.
  - Outlet indexing changes over time: RT is absent from mid-2022; TASS is absent 2016 to 2018; Sputnik falls by about 90%; Xinhua changes domain in 2021. Outcomes are shares within each power's outlets.
- **An earlier run** with a faulty outlet filter (subdomains missed) is in `raw/gdelt_filtered/`. It is obsolete and can be deleted.

## Confrontation events (hand-coded)

- **Definition (approved 10 December 2026):** a dated, public act by the national government of a sample country, aimed at Russia or China by name. Codes: EXP, ATT, BAN, REC, LEG, BLK; MIL is a separate check list. EU-wide and NATO-wide acts, statements, and acts by courts, firms or cities are excluded. Parliament votes count under REC. Full rules: `raw/confrontations_coding/RULES.md`.
- **Coding:** research agents, 10 December 2026, in two passes, country by country and year by year. Each row has a source URL and states whether the source page was opened. Raw files, corrections and the audit are in `raw/confrontations_coding/` (Turkey was coded and then dropped from scope).
- **Audit:** a random sample of 55 Russia and China events (seed 11) was checked against an independent publisher. 48 were confirmed (87%); 2 dates were 12 days off (since corrected); 4 broke a rule (regulator acts, a non-targeted act); 1 day could not be confirmed. No event was invented.
- **Files:**
  - `coded/confrontation_acts.csv`: one row per act, corrections and flags applied (Russia 351 acts, China 133).
  - `coded/confrontation_splits.csv`: 7 second acts split out of merged rows after the audit. Their dates come from audit notes; no separate source was opened.
  - `coded/confrontation_flags.csv`: 14 acts by independent regulators (ruled to count, flagged).
  - `derived/confrontation_events.csv`: acts collapsed into events, built by `code/07_confrontations_build.py`. Acts in the same power-country pair within 30 days of an event's first act form one event. Main list: Russia 288 events, China 120.
- **Known limits:** the lists are not complete. Coverage is thinner for 2015 to 2017, and for 2024 to 2026 in about 12 countries. Missing events bias estimates towards zero. 59 events contain an act flagged BORDERLINE by the coders.

## ACLED aggregated data (unrest control)

- **File:** `raw/acled/Europe-Central-Asia_aggregated_data_up_to_week_of-2026-11-28_0.xlsx`, downloaded by Edward from https://acleddata.com/conflict-data/download-data-files (Aggregated data tab, myACLED account) on 15 December 2026. 132,074 rows: week × country × admin1 × event type, with event counts.
- **Use:** protests plus riots per country-month, as a robustness control (`code/12_acled_unrest.py`). Weeks start on Saturday and are assigned to the month of their start date.
- **Coverage:** most EU states, the UK and Norway from 2020; eastern Europe earlier. The control sample is about 2017 to June 2025, not the full panel.
- **Terms:** ACLED EULA (updated 1 November 2026). Non-commercial use is allowed; published outputs must be transformative and must cite ACLED (Attribution Policy). Section 7 restricts AI use and automated access: an ACLED contact gave verbal approval for AI-assisted analysis, and written confirmation is pending. Do not redistribute the raw file.

## Derived

- `derived/country_month_cases.csv`: 29 countries by 126 months (January 2015 to June 2025), built by `code/01_data_checks.py`. Columns: `country`, `month`, `cases`, `all_cases`, `share`.
- `derived/panel_month.csv` and `derived/panel_week.csv`: Russia and China by 29 countries, January 2015 to November 2026 (143 months, 621 weeks), built by `code/08_build_panels.py`. Outcomes: `articles` (distinct URLs from the power's outlets involving the country), `articles_total`, `share`, `conflict_share`, `tone_mean`; Russia rows also carry EUvsDisinfo `euvs_cases` to June 2025. Treatments: `n_conf`, `n_conf_strict` (monthly only), `n_elec`. Elections are coded only to December 2025.
