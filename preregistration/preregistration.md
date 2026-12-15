# Pre-registration: hostility and out-of-sample tests

**Status: DRAFT, not submitted.** Drafted 15 December 2026.
Registry: to be decided (OSF Registries or AsPredicted). Link and number: TODO.

Repository state at drafting: commit `5800826` (analyses of 2015 to June 2025).

## 0. What is and is not pre-registered

- **Not pre-registered:** the analyses of EUvsDisinfo cases and Russian outlet articles,
  2015 to June 2025 (`code/01` to `code/12`). Their main specification was fixed on
  8 December 2026 before its results were seen; robustness checks followed. We report
  them as non-pre-registered.
- **Pre-registered here:** two tests whose outcome data we have not examined.
  - **H1, hostility:** no hostility outcome defined below has been built or examined.
    The existing panel columns `conflict_share` and `tone_mean` have also not been
    examined; they are not used (reasons in section 2).
  - **H2, out of sample:** EUvsDisinfo cases from 1 July 2025 to 31 December 2026 have
    not been collected or viewed.

## 1. Hypotheses

**H1 (hostility).** In the month a European government confronts Russia, Russian state
outlets portray that country's own affairs as more conflictual than in its reference
months.
- H1a: the share of conflict events rises.
- H1b: the mean Goldstein score falls.

**H2 (out of sample, July 2025 to December 2026).** The pattern from 2015 to June 2025
holds for events in the new period.
- H2a: EUvsDisinfo cases about a country do **not** rise in the three months before
  its national elections.
- H2b: EUvsDisinfo cases about a country rise in the month its government confronts
  Russia.

## 2. Dependent variables

**H1.** Source: GDELT 1.0 daily event files (`code/06_gdelt_build.py`), events reported
by RT, Sputnik or TASS (outlet domains as in `code/08_build_panels.py`). Unit:
country-month, 29 countries, January 2015 to December 2021. Later months are not used:
these outlets almost vanish from GDELT from 2022.
- Events counted: events with the sample country as Actor1 or Actor2 country, **and
  with Russia (RUS) as neither Actor1 nor Actor2 country**. Events dated outside the
  month of their daily file are dropped, as in `code/08`. Each (URL, event) pair counts
  once.
- H1a outcome: the share of these events with QuadClass 3 or 4 (verbal or material
  conflict).
- H1b outcome: the mean Goldstein score of these events.
- Why not the existing columns: `conflict_share` includes events between the country
  and Russia, so a reported expulsion is itself a conflict event, and the outcome would
  rise mechanically. `tone_mean` uses GDELT's AvgTone, which averages over all documents
  that mention an event, not only the Russian outlet's article.

**H2.** EUvsDisinfo cases that list the country under "Countries / regions discussed",
counted per country-month as in `code/01_data_checks.py`, 1 July 2025 to 31 December
2026, appended to the existing series (January 2015 to June 2025).

## 3. Treatments

- **Confrontations:** the main event list from `code/07` (rules in
  `data/raw/confrontations_coding/RULES.md`; acts within 30 days in the same country form
  one event).
- **Elections:** national lower-house elections and powerful-president elections, round
  1 dates (`data/coded/elections_*.csv`).
- **For H2:** before any new EUvsDisinfo case is viewed, we (i) complete the coding of
  confrontations from 1 July 2025 to 31 December 2026 under the same rules, and (ii)
  code elections held in 2026 under the same rules. Both files are committed, and the
  commit hash is recorded here, before the case data are collected.

## 4. Analyses

**Common design** (as `code/09_event_study_euvs.py`): for each event type, distributed-lag
bins of event counts: months -12 to -7 (reference), -6 to -4, -3 to -1, 0, +1 to +3,
+4 to +6. Country and calendar-month fixed effects. Standard errors clustered by country.
Effects are reported relative to the reference bin. Confrontations and elections enter
the same model.

**H1.** Weighted least squares, with each cell weighted by its number of counted events.
Cells with no counted events are dropped.
- Confirmatory parameter: confrontation bin 0 minus the reference bin.
- H1a is supported if this parameter is positive and p < 0.05; H1b is supported if it
  is negative and p < 0.05. Two-sided tests, Holm correction across H1a and H1b.

**H2.** Poisson model on the extended panel, January 2015 to December 2026. Each event
type gets two sets of bins: one for events dated before 1 July 2025, one for events
dated from 1 July 2025. Confirmatory parameters use the new-event bins only.
- H2a: election bin -3 to -1 minus the reference bin. A one-sided test for a rise, at
  alpha = 0.05. H2a is supported if this test is **not** significant. We report the
  estimate and its upper 95% bound, so readers can see which rises the data rule out.
- H2b: confrontation bin 0 minus the reference bin. A one-sided test for a rise; H2b is
  supported if p < 0.05.
- Events late in 2026 have incomplete post-event windows; post bins with no data are
  not estimated.

## 5. Power and limits (stated in advance)

- H2 has low power. The new period gives about 520 country-months, an estimated 10 to
  20 elections and an unknown number of confrontations. A null H2b is weak evidence
  against the confrontation effect.
- H1 measures which events the outlets choose to report about a country, not the
  wording of the articles.
- EUvsDisinfo counts reflect the Task Force's monitoring as well as disinformation volume.

## 6. Secondary and exploratory analyses (not confirmatory)

- Secondary: the +1 to +3 bin for H1 and H2; the election bins for H1; H2 pooled over
  old and new events.
- Exploratory, labelled as such: a contrast between new-period and old-period
  confrontation effects (a "post-2025 period" contrast). It is not a test of generative
  AI, and we will not describe it as one.

## 7. Data access risks and deviations

- EUvsDisinfo has no bulk download, and its site refuses automated requests. If cases
  for the full window cannot be obtained, we analyse the longest continuous window from
  1 July 2025 that we can obtain, and we say so. We record the source, date and file
  hash of the new data.
- Any deviation from this plan is listed and explained in the results.

## 8. Sample size and stopping

Fixed by the calendar: all 29 countries, January 2015 to December 2021 (H1) and January
2015 to December 2026 (H2). No optional stopping.
