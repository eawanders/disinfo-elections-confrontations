# Elections or confrontations? When pro-Kremlin disinformation targets European states

Code and data for a country-month study of pro-Kremlin disinformation about 29 European
countries (EU-27, the UK and Norway), January 2015 to June 2025. Written for the
Dahrendorf Scholarship essay, St Antony's College, Oxford (theme: "Europe in a Changing
World").

Author: Edward Anders (Oxford Internet Institute).

## The question

European governments expect Russian disinformation to surge before elections. An
alternative view is that Russia reacts: it targets a state after that state confronts
it (for example, it expels diplomats or blames Russia for an attack). This study asks
whether disinformation about a country rises before its national elections, or after
its government confronts Russia.

## How the pieces fit

**Outcomes**
- EUvsDisinfo cases that discuss each country, per month (main outcome).
- Articles by Russian state outlets (RT, Sputnik, TASS) involving each country, from
  GDELT 1.0 (second outcome; usable 2015 to 2021 only).

**Treatments**
- National elections: 103 in the sample (`data/coded/elections_2014_2025.csv`).
- Confrontations: dated public acts by a sample government against Russia, coded by rule
  (`data/coded/confrontation_acts.csv`; rules in `data/raw/confrontations_coding/RULES.md`).
  This list is new. A random audit of 55 events confirmed 87% exactly.

**Main model** (`code/09_event_study_euvs.py`, fixed 8 December 2026 before results):
Poisson with country and calendar-month fixed effects, standard errors clustered by
country. Elections and confrontations enter together as distributed-lag bins from 12
months before to 6 months after each event (reference: months -12 to -7).

**Pipeline**

| Step | Script | In | Out |
|---|---|---|---|
| 1 | `01_data_checks.py` | EUvsDisinfo copy | `derived/country_month_cases.csv` |
| 2 | `02_validate_copy.py` | EUvsDisinfo copy + second scrape | agreement report |
| 3-5 | `03_`, `04_`, `05_` | cases, elections | first, election-only design (kept for reference); figures 1-5 |
| 6 | `06_gdelt_build.py` | GDELT 1.0 daily files | `raw/gdelt_events/` (not in repo) |
| 7 | `07_confrontations_build.py` | `raw/confrontations_coding/` | `coded/confrontation_acts.csv`, `derived/confrontation_events.csv` |
| 8 | `08_build_panels.py` | steps 1, 6, 7 + elections | `derived/panel_month.csv`, `derived/panel_week.csv` |
| 9 | `09_event_study_euvs.py` | monthly panel | main results; figure 6 |
| 10 | `10_robustness_russia.py` | monthly panel | `derived/robustness_russia.csv` |
| 11 | `11_replicate_stewart.py` | monthly panel | `derived/replication_stewart.csv` |
| 12 | `12_acled_unrest.py` | monthly panel + ACLED | `derived/robustness_acled.csv` |

## Status

- Analyses of 2015 to June 2025 (steps 1 to 12): done. They were **not** pre-registered.
  The main specification was fixed on 8 December 2026 before its results were seen; the
  robustness checks followed; exploratory analyses are labelled in the code.
- Pre-registration of two further tests (a hostility test and an out-of-sample test on
  July 2025 to December 2026): in `preregistration/`, **not yet submitted**.

## Data and licences

See `data/README.md` for every source, version, hash and known limit.

- **In this repository:** our coded data (elections, confrontations, coding files and
  audit) and the derived country-month and country-week panels.
- **Not in this repository:** third-party raw files. To rebuild them:
  - EUvsDisinfo: Hugging Face `NLP-UniBW/eu_vs_disinfo`, revision
    `979d1a1f6e571ee2384921777a0026179748275c`, saved to `data/raw/euvsdisinfo_hf/`.
    EUvsDisinfo (EEAS East StratCom Task Force) content: reuse authorised with
    acknowledgement of the source (EEAS legal notice). Counts here are derived from it.
  - GDELT 1.0: run `code/06_gdelt_build.py` (free to use with citation).
  - ACLED: aggregated data, downloaded by hand from <https://acleddata.com> with a
    myACLED account, saved to `data/raw/acled/`. ACLED's licence forbids redistribution,
    so no ACLED data or ACLED-derived counts are in this repository. Cite Raleigh,
    Kishi and Linke (2023), <https://doi.org/10.1057/s41599-023-01559-4>.
- **Licences:** code under the MIT licence (`LICENSE`); our coded data and derived
  panels under CC BY 4.0.

## How to reproduce

Python 3.12 or later and [uv](https://docs.astral.sh/uv/). Run from the repository root:

```sh
RUN="uv run -q --no-project --with pandas --with pyarrow --with pyfixest --with scipy --with matplotlib --with statsmodels --with openpyxl python -I"
$RUN code/07_confrontations_build.py data/raw/confrontations_coding data/coded data/derived
$RUN code/08_build_panels.py data          # needs data/raw/gdelt_events
$RUN code/09_event_study_euvs.py data figures
$RUN code/10_robustness_russia.py data
$RUN code/11_replicate_stewart.py data
$RUN code/12_acled_unrest.py data          # needs data/raw/acled
```

Steps 9 to 11 run from the committed panel alone, with no raw data.

Check each script's docstring for its exact arguments. Figures are greyscale, with
markers and line styles to separate series.
