# Pre-registration: do pro-Kremlin disinformation cases turn hostile after a confrontation?

**Status: DRAFT, not submitted.** Registry: OSF, template "Secondary Data
Preregistration". Link and DOI: TODO.
Code and data: github.com/eawanders/disinfo-elections-confrontations, commit TODO.
Written to the Data Colada [64] rule: exact on the confirmatory analysis, and short.

## 1. Study information

**Title.** Elections or confrontations? Hostility and out-of-sample tests of when
pro-Kremlin disinformation targets European states.

**Author.** Edward Anders, Oxford Internet Institute, University of Oxford.

**Primary hypothesis (H1a), the one confirmatory test.** In the month a European
government confronts Russia, a larger share of the EUvsDisinfo cases about that country
carry the tag "Russophobia" or "Anti-Russian".

Everything else in this document is secondary or exploratory and is labelled so.

## 2. Data

- **Cases.** EUvsDisinfo database (EEAS East StratCom Task Force), all cases from the
  official API (`mcp.euvsd.info`, tool `cases`), pulled 15 December 2026 with
  `code/13_pull_euvsdisinfo_mcp.py`: 19,907 cases, 6 January 2015 to 8 December 2026,
  SHA-256 `c5ab6fb3c8f851bb5e45c771cba9d946ffbedad714182b05b3e201bafe4b6229`.
- **Confrontations.** Our coding of dated public acts by a sample government aimed at
  Russia (rules: `data/raw/confrontations_coding/RULES.md`). Acts in the same country
  within 30 days form one event, dated at the first act. Main list: 314 events (238 to
  June 2025, 76 from July 2025 to November 2026). File:
  `data/derived/confrontation_events.csv`, frozen at commit `58057e1`.
- **Elections.** Our coding: lower-house elections and elections of presidents coded as
  powerful, round 1 date. Files: `data/coded/elections_*.csv`. Elections scheduled for
  December 2026 to November 2027 are included as controls (dates as known on 15
  December 2026; four are not yet official).
- No data remain to be collected.

## 3. Variables

- **Unit.** Country-month. 29 countries (EU-27, United Kingdom, Norway). January 2015
  to November 2026.
- **A case counts for a country** if the country is in the case's "countries" field.
  Label rules: "UK" = United Kingdom; "The Netherlands" = Netherlands; "Czechia" = Czech
  Republic; "Baltic states" counts for Estonia, Latvia and Lithuania. A case counts once
  per country. The month is the month of the case's date (UTC).
- **Outcome (H1a).** Hostile share = (cases for the country-month with at least one of
  the tags `Russophobia`, `Anti-Russian`) / (all cases for the country-month). Tags are
  matched as exact strings.
- **Treatments.** For each event type (confrontation, election) and each country-month,
  the number of events in each relative-month bin: -12 to -7 (reference), -6 to -4,
  -3 to -1, 0, +1 to +3, +4 to +6.

## 4. What we already know about the data

- We analysed case **counts** for January 2015 to June 2025 against the same treatments
  (`code/09` to `code/12`; not pre-registered). Results: months -3 to -1 before an
  election -12.7% [-31.0, +10.6]; confrontation month +7.2% [-7.1, +23.8].
- **Tags:** we have seen the frequency of each tag in the whole database (for example
  Anti-Russian 2,406 cases, Russophobia 1,306) and the share of cases with any tag by
  year (98% to 100%). We have **not** computed any tag count by country, by month or
  around any event.
- **Cases after 15 July 2025:** not read. We know only that there are 614 cases from July
  2025 to November 2026, and we saw about five case titles from December 2026 by
  accident. The pull script printed only counts, dates and the file hash.
- The confrontations and elections for July 2025 to November 2026 were coded and
  committed (`58057e1`) before the cases were pulled. The coders (AI agents with web
  search) were told not to open EUvsDisinfo.
- `code/14_prereg_tests.py` and `code/15_s1_gdelt.py` have run only on synthetic cases
  or placebo event dates.

## 5. Analysis

### 5.1 Primary test (H1a)

- **Model.** Weighted least squares. Outcome: hostile share. Regressors: the six
  confrontation bins and the six election bins. Fixed effects: country and calendar
  month. Weights: the number of cases in the country-month.
- **Sample.** All country-months from January 2015 to November 2026 with at least one
  case. Country-months with no case have no share and are dropped. No other exclusion.
- **Parameter.** Coefficient of confrontation bin 0 minus coefficient of the
  confrontation reference bin, in percentage points.
- **Inference.** Randomisation inference, two-sided. In each of 1,000 draws (seed 2026),
  each confrontation event moves to a random month of the same calendar year in the same
  country (2026: January to November); elections stay fixed; the model is refitted.
  p = (1 + number of draws whose absolute parameter is at least the observed absolute
  parameter) / (1 + number of draws).
- **Decision rule.** H1a is supported if the parameter is positive and p < 0.05.
  Otherwise it is not supported. We add no further analysis to rescue a null.
- **Code.** `code/14_prereg_tests.py`, row "H1 shareA", column `p_ri`.

### 5.2 Secondary analyses (reported whatever they show; none changes the verdict on H1a)

- **H1b, wide tag set.** The primary test with tags `Russophobia`, `Anti-Russian`,
  `Nazi/Fascist`, `Puppets`, `Warmongering`, `Dictatorship`, `State oppression`,
  `Repression`, `Censorship`, `Corruption`, `Provocation`, `Destabilising Russia`,
  `Encircling Russia`, `Information war`, `Hybrid war`.
- **Later months.** The primary model's confrontation bin +1 to +3 minus reference.
- **Other event lists.** The primary model with (a) the strict list (no wave events, no
  parliament-only events, exact dates, opened sources) and (b) no wave events.
- **Count version.** Poisson on the number of set-A cases with log(1 + cases) as a
  control, same bins and fixed effects.
- **Clustered p-values** (by country) for the primary test.
- **H2, out-of-sample check on counts.** Poisson, outcome = cases, same fixed effects,
  January 2015 to November 2026. Each event type has separate bins for events before 1
  July 2025, from 1 July 2025 to 30 November 2026 (new), and later (scheduled elections).
  - H2a: new-election bin -3 to -1 minus reference. The data are consistent with "no
    pre-election rise" only if the one-sided test for a rise has p >= 0.05 **and** the
    upper bound of the 90% clustered interval is below +22% (the election-year effect in
    our reconstruction of Stewart et al. 2024 on this sample).
  - H2b: new-confrontation bin 0 minus reference. Consistent with a rise if the
    one-sided p < 0.05.
  - p-values: randomisation inference, 1,000 draws, seed 2026; each new event moves to a
    random month of July 2025 to November 2026 in the same country.
  - This check is descriptive: the new period holds 614 cases, 13 elections and 76
    confrontations.
- **S1, Russian state outlets (GDELT 1.0).** RT, Sputnik and TASS, January 2015 to
  December 2021. Among their coded events that involve the country and do not have
  Russia as an actor: (a) the share with QuadClass 3 or 4, (b) the mean Goldstein score.
  Model, parameter and inference as the primary test, weighted by the number of events.
  Code: `code/15_s1_gdelt.py`.

### 5.3 Exploratory (labelled as exploratory in any report)

- The confrontation-month effect on counts for new events minus that for old events.
  This is a contrast between periods. We will not describe it as an effect of
  generative AI.

### 5.4 Deviations

Any deviation is filed as an OSF Update and listed with the results.
