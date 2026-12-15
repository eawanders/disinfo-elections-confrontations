# Pre-registration: hostility and out-of-sample tests

**Status: DRAFT, not submitted.** Drafted 15 December 2026.
Registry: OSF Registries, template "Secondary Data Preregistration". Link and DOI: TODO.
Repository: github.com/eawanders/disinfo-elections-confrontations. Commit hash at
submission: TODO.

---

## Part 1. Study information

**1.1 Title.** Elections or confrontations? Hostility and out-of-sample tests of when
pro-Kremlin disinformation targets European states.

**1.2 Author.** Edward Anders, Oxford Internet Institute, University of Oxford.

**1.3 Research question.** Does pro-Kremlin disinformation about a European country
rise before that country's national elections, or after its government confronts
Russia? And after a confrontation, does that disinformation become more hostile to the
confronting state?

**1.4 Hypotheses.**
- **H1 (hostility).** In the month a government confronts Russia, a larger share of
  EUvsDisinfo cases about that country carry the narrative that the country is hostile
  to Russia.
  - H1a (primary tag set A): "Russophobia" or "Anti-Russian".
  - H1b (broader tag set B, defined in 3.2).
- **H2 (out of sample, 1 July 2025 to 30 November 2026; a registered descriptive check,
  not a confirmatory test, because the period holds few cases: see 4.2 and 5.6).** For
  events in the new period:
  - H2a: EUvsDisinfo cases about a country do **not** rise in the three months before
    its national elections.
  - H2b: EUvsDisinfo cases about a country rise in the month its government confronts
    Russia.

## Part 2. Data description

**2.1 Datasets.**
1. **EUvsDisinfo database** (EEAS East StratCom Task Force),
   <https://euvsdisinfo.eu/disinformation-cases/>. One record per case: title, summary,
   publication date, outlets, languages, "countries / regions discussed", and narrative
   tags assigned by the Task Force.
   - Source for the whole period: the official EUvsDisinfo MCP server (`mcp.euvsd.info`,
     tool `cases`; access granted by the EUvsDisinfo team), pulled on 15 December 2026
     with `code/13_pull_euvsdisinfo_mcp.py`, after the treatments were committed (2.3).
     19,907 cases, 6 January 2015 to 8 December 2026, SHA-256 `c5ab6fb3…6229` (full hash
     in `MANIFEST.txt`).
   - Check: the Hugging Face copy `NLP-UniBW/eu_vs_disinfo` (revision `979d1a1f…`), used
     for our earlier analyses. For January 2015 to June 2025 the API holds 19,280 cases
     and the copy 19,143; 19,120 match, with the same month (99.99%), tags (99.99%) and
     countries. The API has 158 cases the copy lacks (103 dated 2024 or 2025).
2. **Confrontations** (our coding): dated public acts by a sample government aimed at
   Russia. Rules: `data/raw/confrontations_coding/RULES.md`. 238 events from 2015 to June
   2025 and 76 from July 2025 to November 2026; a random audit of 55 of the earlier
   events confirmed 87% exactly.
3. **Elections** (our coding): national lower-house elections and powerful-president
   elections, round 1 dates. Elections scheduled for December 2026 to November 2027
   (`data/coded/elections_2027.csv`, as known on 15 December 2026) enter the lead bins
   as controls; four of their dates are not yet official and are marked.
4. **GDELT 1.0** daily event files, for the secondary test S1 (section 5.8).

**2.2 Availability.** EUvsDisinfo: public website; reuse authorised with acknowledgement
(EEAS legal notice). Our coded data and code are in the repository above (CC BY 4.0 and
MIT). GDELT: public.

**2.3 Data collection still to come.** Before any new EUvsDisinfo case is viewed, we
(i) complete the confrontation coding for 1 July 2025 to 30 November 2026 under the same
rules, (ii) code the elections held in that period, and (iii) commit both and record the
commit hash here. The coders are told not to open EUvsDisinfo.

Done on 15 December 2026, commit `58057e14d64ad05de1fce3b5be2d44f549e9fc6e`. Two coders
(AI agents with web search, told not to open EUvsDisinfo or any fact-check database)
checked the 55 acts already coded for the new period and searched for missing ones. They
added 27 acts and 33 corrections, and coded 11 new elections (`data/coded/elections_2026.csv`).
After the 30-day merge rule there are 76 Russia events in the new period (50 before the
check). Events before June 2025 are unchanged.

## Part 3. Variables

**3.1 Unit.** Country-month. 29 countries (EU-27, United Kingdom, Norway). January 2015
to November 2026.

**3.2 Measured variables.**
- **Cases (H2):** the number of EUvsDisinfo cases that list the country under "countries
  / regions discussed", by publication month. Label rules, as in
  `code/01_data_checks.py`: "UK" is the United Kingdom, "The Netherlands" is the
  Netherlands, "Czechia" is the Czech Republic, and "Baltic states" counts for Estonia,
  Latvia and Lithuania. `code/14_prereg_tests.py` reproduces the earlier counts for
  2015 to June 2025 exactly (8,837 case-country pairs).
- **Hostile share (H1):** among the country's cases in that month, the share that carry
  at least one tag from the set.
  - Set A: `Russophobia`, `Anti-Russian`.
  - Set B: Set A plus `Nazi/Fascist`, `Puppets`, `Warmongering`, `Dictatorship`,
    `State oppression`, `Repression`, `Censorship`, `Corruption`, `Provocation`,
    `Destabilising Russia`, `Encircling Russia`, `Information war`, `Hybrid war`.
  - Tags are matched as exact strings. A tag added later under a new name is not
    counted; we report any such tag found.
- **Treatments:** distributed-lag counts of confrontation events (main list; acts in the
  same country within 30 days form one event) and of elections, in bins: months -12 to -7
  (reference), -6 to -4, -3 to -1, 0, +1 to +3, +4 to +6.

## Part 4. Knowledge of the data

**4.1 Prior work on these data.** Stewart et al. (2024, East European Politics) and
Nyström (2025, Uppsala thesis) regress EUvsDisinfo case counts on elections.

**4.2 What we have already seen. This statement matters for judging the registration.**
- We analysed case **counts** for January 2015 to June 2025 against elections and
  confrontations (`code/09` to `code/12`). Main specification fixed on 8 December 2026;
  results: no pre-election rise (months -3 to -1: -12% [-31, +12]); confrontation month
  +7.5% [-7, +24], not significant; checks and an unrest control did not change these.
  These analyses are **not** pre-registered.
- For H1 we have seen the **overall** frequency of each tag in the whole database (for
  example, Anti-Russian 2,406 cases, Russophobia 1,306). We have **not** seen tag counts
  by country, by month, or around any event.
- We have not seen any case published after 15 July 2025, with one exception: while
  locating the database's filter controls on 15 December 2026, we saw the titles and
  dates of about five cases from early December 2026 (outside the analysis window). We
  saw no countries, tags or counts.
- The pulls were made on 15 December 2026, after the treatments were frozen (2.3). The
  script printed only counts, dates and the hash. We compared the pull with the Hugging
  Face copy for January 2015 to June 2025 only (2.1).
- We reran the count analyses for 2015 to June 2025 on the API data and the updated
  coding: months -3 to -1 before an election -12.7% [-31.0, +10.6]; confrontation month
  +7.2% [-7.1, +23.8].
- One fact about the new period is known: it holds 614 cases in total (about 36 a month,
  against about 155 a month in early 2025). We do not know why. It could be a real fall
  in the database's output or an incomplete index. We saw no counts by country, month or
  tag. The smaller number lowers the power of H2; a null on H2b is weak evidence.
- Russian state outlet data from GDELT: we analysed article counts; we have not built or
  viewed the outcomes of test S1.

**4.3 How we limit bias.** The H1 outcome, tag sets and model are fixed here, before any
tag count by country or month is computed. The H2 treatments are coded and committed
before the new case data are collected.

## Part 5. Analyses

**5.1 Common design** (as `code/09_event_study_euvs.py`): country and calendar-month
fixed effects; confrontation and election bins in one model; standard errors clustered
by country; effects relative to the reference bin.

**5.2 H1.** Weighted least squares on the hostile share, each cell weighted by its
number of cases. Cells with no cases are dropped. Sample: January 2015 to November 2026
(the period after June 2025 is used once collected).
- Confirmatory parameter: confrontation bin 0 minus the reference bin.
- Inference is by randomisation inference. Each confrontation moves to a random month of
  the same calendar year in the same country; elections stay fixed. We refit 1,000 times
  (seed 2026). The two-sided p-value is (1 + number of draws with an absolute contrast at
  least as large as observed) / (1 + number of draws).
- H1a and H1b are supported if the parameter is positive with p < 0.05, with a Holm
  correction across H1a and H1b. Clustered p-values are reported as secondary.

**5.3 H2 (descriptive check).** Poisson on case counts, panel January 2015 to November 2026. Each event type
gets two sets of bins, one for events dated before 1 July 2025 and one for events from
1 July 2025. Confirmatory parameters use the new-event bins only.
- H2a: election bin -3 to -1 minus the reference bin. One-sided test for a rise,
  alpha = 0.05. We call the data consistent with H2a only if the test is **not**
  significant **and** the upper bound of the 90% clustered interval is below +22%. That
  bound is the election-year effect in our reconstruction of Stewart et al.'s design on
  our sample (b = 0.198; their published coefficient is 0.402, about +49%). If the upper
  bound is above +22%, the result is uninformative, not support.
- H2b: confrontation bin 0 minus the reference bin. One-sided test for a rise; the data
  are consistent with H2b if p < 0.05.
- Elections after November 2026 get their own bins (controls). Confrontations after
  November 2026 cannot be known, so the last months may sit in unobserved lead windows.
- Events late in the window have incomplete post-event bins; bins with no data are not
  estimated.
- **Inference for H2 is by randomisation inference**, not by clustered standard errors.
  Each event dated from 1 July 2025 is moved to a random month of the new window (July
  2025 to November 2026) in the same country; events before July 2025 stay fixed. We
  refit the model 1,000 times (seed 2026). The one-sided p-value is (1 + number of draws
  with a contrast at least as large as observed) / (1 + number of draws). Clustered
  one-sided p-values are reported as secondary.
- Why randomisation inference: few units are treated in the new period, and the panel
  has 29 clusters. On synthetic datasets with no true effect (`--synthetic`;
  `code/checks/`), the clustered test for H2a rejected at 0.05 in 20%, 10% and 7.5% of
  three batches of 40. In the last batch (100 draws each), randomisation inference
  rejected in 5% (H2a), 2.5% (H2b) and 7.5% (H1a and H1b each); at least one of H1a and
  H1b passed the Holm threshold in 10%. Forty datasets give a rough check only (4 of 40
  is within sampling error of 5%), and the synthetic cases are simpler than real ones.

**5.4 Effect size.** Percentage change (Poisson) and percentage points (WLS), with 95%
confidence intervals.

**5.5 Missing data.** Cases with no country are dropped. Countries are not imputed.
Months with no cases have a count of zero (H2) and no hostile share (H1).

**5.6 Power, stated in advance.** H2 has low power: 493 new country-months, 13
qualifying elections (in 13 countries), 76 confrontation events (in 21 countries) and
614 cases in the whole database for the period. A null H2b is weak
evidence against a confrontation effect.

**5.7 Robustness (secondary; clustered p-values).** For H1 and H2: the strict confrontation list, and
dropping wave events. For H1: tag set A as a count outcome (Poisson) controlling for
log(1 + all cases).

**5.8 Secondary test S1 (GDELT; `code/15_s1_gdelt.py`, run so far only with placebo event
dates).** Russian state outlets (RT, Sputnik, TASS), January
2015 to December 2021: among the outlets' coded events involving the country **and not
involving Russia as an actor**, the share of conflict events (QuadClass 3 or 4) and the
mean Goldstein score. Same design as H1 (WLS, weighted by events; clustered and
randomisation p-values). The existing panel
columns `conflict_share` and `tone_mean` are not used: the first includes the reported
confrontation itself, and the second averages tone over all documents.

**5.9 Exploratory (labelled as such).** A contrast between new-period and old-period
confrontation effects. This is a period contrast, **not** a test of generative AI, and we
will not describe it as one.

**5.10 Limits.** EUvsDisinfo counts and tags reflect the Task Force's monitoring and
tagging practice as well as Russian output. Month fixed effects absorb changes that
apply to all countries, not country-specific changes in monitoring.

**5.11 Deviations.** Any deviation is reported as an OSF Update and listed in the
results. If cases for the full new window cannot be obtained, we analyse the longest
continuous window from 1 July 2025 and say so.
