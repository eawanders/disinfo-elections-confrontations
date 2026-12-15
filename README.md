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
- National elections: 103 in the sample to June 2025 (`data/coded/elections_*.csv`; the
  2026 and scheduled 2027 elections are coded too, because they enter the lead bins).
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
| 1 | `01_data_checks.py` | EUvsDisinfo copy (Hugging Face) | `derived/country_month_cases.csv` (now a check only) |
| 2 | `02_validate_copy.py` | EUvsDisinfo copy + second scrape | agreement report |
| 3-5 | `03_`, `04_`, `05_` | cases, elections | first, election-only design (kept for reference); figures 1-5 |
| 6 | `06_gdelt_build.py` | GDELT 1.0 daily files | `raw/gdelt_events/` (not in repo) |
| 7 | `07_confrontations_build.py` | `raw/confrontations_coding/` | `coded/confrontation_acts.csv`, `derived/confrontation_events.csv` |
| 8 | `08_build_panels.py` | steps 1, 6, 7 + elections | `derived/panel_month.csv`, `derived/panel_week.csv` |
| 9 | `09_event_study_euvs.py` | monthly panel | main results; figure 6 |
| 10 | `10_robustness_russia.py` | monthly panel | `derived/robustness_russia.csv` |
| 11 | `11_replicate_stewart.py` | monthly panel | `derived/replication_stewart.csv` |
| 12 | `12_acled_unrest.py` | monthly panel + ACLED | `derived/robustness_acled.csv` |
| 13 | `13_pull_euvsdisinfo_mcp.py` | EUvsDisinfo API (key needed) | `raw/euvsdisinfo_mcp/<run>/` (not in repo) |
| 16 | `16_cases_from_api.py` | full API pull | `derived/country_month_cases_api.csv` (to June 2025; feeds step 8) |
| 14 | `14_prereg_tests.py` | full API pull + treatments | pre-registered tests H1 and H2 → `derived/prereg_results.csv` |
| 15 | `15_s1_gdelt.py` | `raw/gdelt_events/` + treatments | pre-registered secondary test S1 → `derived/prereg_s1.csv` |
| 17 | `17_paper_exports.py` | results of steps 9 and 14 | series and estimates for the essay's figures and tables (`derived/paper_*.csv`); no new model |

`code/checks/` holds the calibration of the randomisation tests and an audit of step 14
against step 1.

## Status

- Analyses of 2015 to June 2025 (steps 1 to 12): done. They were **not** pre-registered.
  The main specification was fixed on 8 December 2026 before its results were seen; the
  robustness checks followed; exploratory analyses are labelled in the code.
- From 15 December 2026 the cases come from the official EUvsDisinfo API (step 13). It
  holds every case in the Hugging Face copy plus 158 more. Steps 9 to 12 were rerun on it
  and on the updated coding. Main result: cases in the three months before an election
  -12.7% [-31.0, +10.6]; in the month of a confrontation +7.2% [-7.1, +23.8].
- Pre-registration (`preregistration/`): a confirmatory hostility test (H1), a
  descriptive out-of-sample check on July 2025 to November 2026 (H2) and a secondary
  GDELT test (S1). **Registered on OSF on 15 December 2026: https://osf.io/n3xzf**
  (repository at commit `bc4f8f5`), before the tests ran on real data.
- Pre-registered results (run 15 December 2026, after registration). Primary test H1a:
  hostile share in the confrontation month -2.4 pp [-5.1, +0.2], randomisation p = 0.095.
  **H1a is not supported.** H1b (wide tags) -1.2 pp, p = 0.50. H2a +27% [-61, +313],
  p = 0.31, too imprecise to bound. H2b +6% [-16, +35], p = 0.20. S1: conflict share
  +0.4 pp, p = 0.82; Goldstein -0.02, p = 0.90.

## Data and licences

See `data/README.md` for every source, version, hash and known limit.

- **In this repository:** our coded data (elections, confrontations, coding files and
  audit) and the derived country-month and country-week panels.
- **Not in this repository:** third-party raw files. To rebuild them:
  - EUvsDisinfo: the official API (`code/13_pull_euvsdisinfo_mcp.py`; ask the EUvsDisinfo
    team for a key), saved to `data/raw/euvsdisinfo_mcp/`. Earlier copy, kept as a
    check: Hugging Face `NLP-UniBW/eu_vs_disinfo`, revision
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
$RUN code/16_cases_from_api.py data data/raw/euvsdisinfo_mcp/<run>   # needs the API pull
$RUN code/08_build_panels.py data          # needs data/raw/gdelt_events
$RUN code/09_event_study_euvs.py data figures
$RUN code/10_robustness_russia.py data
$RUN code/11_replicate_stewart.py data
$RUN code/12_acled_unrest.py data          # needs data/raw/acled
```

Steps 9 to 11 run from the committed panel alone, with no raw data.

Check each script's docstring for its exact arguments. Figures are greyscale, with
markers and line styles to separate series.
