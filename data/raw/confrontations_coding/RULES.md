# Coding rules (hand-coded event dataset; accuracy of dates and sources matters more than volume)

Never invent an event, date or URL. Web research only. Do NOT read or analyse any news-volume or media-coverage dataset.
If a site blocks you, use another source; do not try to bypass blocks.

TASK: list every "confrontation" by the NATIONAL GOVERNMENT of the assigned countries aimed at RUSSIA, 2015-01-01 to 2026-11-30.
(Today is 2026-12-10. Your memory may stop around mid-2026 or earlier: you MUST search for 2025 and 2026 events explicitly.)

A confrontation = a dated, public act by the national government, aimed at Russia by name.

Codes:
- EXP: expulsion of Russian diplomats, closure of a Russian consulate/mission/trade office, ordered reduction of embassy staff.
- ATT: formal public attribution by the government of an attack, poisoning, sabotage, explosion, assassination or cyber operation to Russia or its services.
- BAN: national ban/exclusion of a Russian firm, media outlet, institution or category of persons (national broadcast bans on Russian channels before/independent of EU-wide bans, national visa or entry bans for Russian citizens, border closures, national asset seizures, exclusion of Rosatom from a tender).
- REC: recognition/status step Russia objects to (parliament designating Russia a state sponsor of terrorism / terrorist regime, recognising Holodomor as genocide, removing Soviet monuments by national decision). Parliament votes count here; set parliament_vote=1.
- LEG: arrest, charge or conviction of Russian officials or agents (including locals working for Russian services), announced by national authorities (spy arrests, in-absentia charges such as the MH17 prosecution announcement).
- BLK: government veto/block of a named major deal or project with Russia (halting Nord Stream 2 certification, cancelling Paks/Hanhikivi, blocking an acquisition).
- MIL: national decision on arms to Ukraine or basing ONLY where it is a first or clear step change for that country (first lethal aid, first tanks, first jets, first long-range missiles, permission to strike inside Russia).

Excluded:
- EU-wide or NATO-wide acts applying to all members at once (EU sanctions packages, EU-wide RT/Sputnik ban of March 2022, NATO decisions).
- Statements, condemnations, summoning the ambassador, parliamentary debates without a decision.
- Acts BY Russia against the state (but record in power_retaliated whether Russia retaliated to the row's act: yes/no/unknown).
- Acts by courts, firms or cities without a national government decision (parliament recognition votes are the one exception).

Dating and duplicates:
- Date = first public announcement (YYYY-MM-DD).
- Acts in the same country within 30 days form ONE event (one row), dated at the first act; mention the later acts in description. Use the code of the first/main act.
- Coordinated multi-country waves get one row per participating country with wave=<short name>. Use exactly these names where applicable:
  skripal_2018 (26-30 Mar 2018; UK's own 14 Mar 2018 act also gets wave=skripal_2018),
  navalny_2021 (Germany/Poland/Sweden 8 Feb 2021 tit-for-tat),
  vrbetice_2021 (Czech 17 Apr 2021 and solidarity expulsions by Slovakia, Baltics, Romania etc.),
  invasion_2022 (expulsions Feb-May 2022),
  arms_2022 (first lethal aid decisions late Feb-Mar 2022; MIL),
  entry_ban_2022 (Baltics+Poland+Finland+Czech Schengen-visa entry bans Aug-Oct 2022),
  car_ban_2023 (Sept 2023 Russian-plated cars).
  Create another short name if you find another coordinated wave; non-wave rows leave wave blank.

Output CSV (UTF-8, quote every field with double quotes, escape inner quotes by doubling) with header exactly:
power,country,date,code,wave,parliament_vote,description,n_expelled,power_retaliated,source_url,source_status,date_confidence,notes
- power = Russia. country = exactly: Austria, Belgium, Bulgaria, Croatia, Cyprus, Czech Republic, Denmark, Estonia, Finland, France, Germany, Greece, Hungary, Ireland, Italy, Latvia, Lithuania, Luxembourg, Malta, Netherlands, Poland, Portugal, Romania, Slovakia, Slovenia, Spain, Sweden, United Kingdom, Norway.
- parliament_vote = 1 or 0.
- source_status = OPENED (you fetched the page yourself and its text confirms BOTH the act and the date) or SEARCH_ONLY (seen in a search snippet only). Be honest: a failed/blocked fetch is SEARCH_ONLY. Aim for OPENED on every row, especially every non-wave row.
- date_confidence = exact, or month_only (then use the 15th and say so in notes).
- n_expelled = integer, blank if not applicable. power_retaliated = yes/no/unknown.
- notes: put a short verbatim quote (<=20 words) from the opened source that fixes the date or act, plus any coding caveat (borderline, merged acts, etc.).
- source_url must be a real URL you saw. Prefer government press releases, Reuters, AP, RFE/RL, BBC, Guardian, DW, Politico, ERR/LSM/LRT/Yle etc. Wikipedia is acceptable only as a fallback (say so in notes).

Procedure: you are given a CANDIDATE list compiled from memory. Treat every candidate as a hypothesis: dates and numbers may be wrong and some candidates may not exist or may fail the definition. For each, open a source, then keep (with corrected date/number) or drop. Then go country by country and YEAR BY YEAR 2015-2026 with searches such as "<country> expels Russian diplomat <year>", "<country> Russia spy arrested <year>", "<country> attributes cyberattack Russia", "<country> bans Russian", "<country> closes Russian consulate", "<country> parliament Russia terrorist / Holodomor genocide", "<country> Rosatom excluded", "<country> sabotage Russia blamed <year>" to find events NOT on the candidate list - especially 2024, 2025 and 2026. It is fine to conclude a country-year has none.
Tips: WebFetch works on most sites; reuters.com often blocks - use rferl.org, apnews.com, aljazeera.com, dw.com, theguardian.com, bbc.com, politico.eu, government sites, national English-language public broadcasters instead. Run independent fetches/searches in parallel in one message.

Final handback (under 300 words): rows written by code and by country; OPENED vs SEARCH_ONLY counts; candidates you dropped and why (one line each); 3-5 borderline cases and how you coded them; anything you could not verify. Do not paste the CSV. Do not write any file other than your CSV part (and scratch files in the same folder if needed).
