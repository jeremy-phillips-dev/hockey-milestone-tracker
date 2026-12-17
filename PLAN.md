# Raiders Hockey Record Book — project plan and session handoff

**Status (2026-12-16): Phase 1 season import complete; game-level backfill and reconciliation in progress.**

Work inside `/home/jerm/src/hockey-milestone-tracker` only. Preserve the user's untracked `logo-home.JPG`. See README for importer commands. Local data is ignored by Git.

**Resume here:** Check `data/download.log` and `data/rebuild.log` and whether the downloader is still running before resuming. Run `python3 -m importer.download` if interrupted, then `python3 -m importer.build`. Inspect `data/validation.txt`, especially season 60 for player 127131. Do not announce a 500-point milestone until reconciled.

At the end of each session, update the status, check off completed tasks, and append a short handoff with commands run, validation results, unresolved issues and the next concrete step.

## Decisions confirmed with the team

- Build a public, mobile-friendly record book for the Calgary Mens Hockey Association (CMHA) Raiders. No visitor accounts or routine manual stat entry.
- Count **Raiders games only**, including seasons when the Raiders changed divisions. Exclude a player's appearances for other clubs, even in the same season. Never use a league-wide career total as the source of a Raiders total.
- Offer **Combined** (default), **Regular Season** and **Playoffs** throughout. Combined counts each eligible game once. Label the scope in reports and milestone descriptions.
- Go back as far as reliable Raiders data allows. Include former players and spares in history, records and leaderboards.
- Limit player alerts to the current roster. Include spares by default without a minimum-games rule; allow per-player alert exclusions in configuration. Exclusions must not change historical totals.
- Display alerts on the dashboard. Provide copyable team-chat reports; no automatic messages or external notification services.
- Preserve the original high-resolution `logo-home.JPG`. Derive optimized transparent assets for the site.

## CMHA sources and findings

These are observations from the initial review, not an imported dataset. Recheck the live site before relying on page structure or a current-season ID.

| Source | Use |
| --- | --- |
| [Raiders home](https://cmhahockey.com/team/19/home) | Season selector, team name, division, team totals, previous and next games. At review: Division 2, 2026/27, season ID `1069`. |
| [Roster](https://cmhahockey.com/team/19/roster) | Current alert eligibility, jersey numbers and player links. Check historical availability. |
| [Stats](https://cmhahockey.com/team/19/stats) | Team-specific skater and goalie tables. Follow season links rather than guessing consecutive IDs. |
| [Schedule](https://cmhahockey.com/team/19/schedule) and [example game](https://cmhahockey.com/game/16024/summary) | Game IDs, opponents, dates, results, box scores and lineups where available. Distinguish previews from completed games. |
| [Standings](https://cmhahockey.com/standings) | Cross-check team records and season totals. |
| [2003/04 team stats](https://cmhahockey.com/team/19/stats/?season=1) | Earliest selector entry reviewed: **BDR Angers**, despite the same team ID. Exclude unless evidence confirms franchise continuity. |
| [Andrew Leveque](https://cmhahockey.com/player/127131/home/?team=19) and [Ryan Matthys](https://cmhahockey.com/player/135477/home/?team=19) | Compare team-specific season rows, regular/playoff splits, career highs and game logs against calculated totals. |

Known names to include: **Terra Raiders**, **Raymond James Raiders**, **Raiders**. Review earlier names using season pages, roster overlap and other franchise evidence. Keep uncertain periods out of published totals and explain them in the coverage report. The selector reaching 2003/04 does not establish a Raiders founding date.

### Validation examples from the initial review

These are published profile snapshots, not permanent expected values. Check team attribution and the source date before comparing. Combined figures include playoffs.

| Player (CMHA ID) | Scope | GP | G | A | PTS | PIM |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Andrew Leveque (`127131`) | Regular | 224 | 196 | 287 | 483 | 297 |
| | Playoffs | 17 | 11 | 8 | 19 | 26 |
| | Combined | 241 | 207 | 295 | 502 | 323 |
| Ryan Matthys (`135477`) | Regular | 214 | 198 | 224 | 422 | 116 |
| | Playoffs | 15 | 6 | 8 | 14 | 18 |
| | Combined | 229 | 204 | 232 | 436 | 134 |

Leveque's 2021/22 regular season has two rows, with 23 and 5 games. Repeated season labels alone do not prove duplication. Some goalies also appear in skater tables; avoid counting their appearances twice. Negative published save percentages suggest missing shot data. Mark unreliable statistics unavailable rather than treating missing data as zero.

## Proposed implementation

Python importer → SQLite history → validation and milestone calculations → static data export → React/TypeScript website. Use Tailwind CSS for styling and Recharts for charts as needed. Prefer GitHub Actions and GitHub Pages if supported by the repo and account. Visitors read published data without contacting CMHA directly.

```text
.github/workflows/update-stats.yml   Scheduled/manual refresh, checks, build and publish
config/franchise.json               Season decisions, accepted names and evidence
config/players.json                 Reviewed identity mappings and alert exclusions
config/milestones.json              Thresholds by scope and statistic
importer/scraper/                   Source discovery, caching and parsing
importer/database/                  SQLite schema, imports and queries
importer/milestones/                Career totals, achievements and record chasing
importer/reports/                   Coverage, validation, website exports and chat text
importer/tests/                     Fixtures and regression tests
data/cache/                         Local source cache
data/raiders.db                     Local history database
website/public/                     Optimized assets and published data
website/src/                        Responsive website
logo-home.JPG                       User-supplied original
```

This is a proposed layout, not a list of existing files. Add `.gitignore` rules for local environments, caches, database files and build outputs before generating them. Document setup, imports, checks and local preview commands in `README.md` as they become available.

## Phase 1 — Historical data and first report

- [x] Check [CMHA robots directives](https://cmhahockey.com/robots.txt), cache pages and space requests at least 10 seconds apart.
- [x] Inventory regular/playoff periods, years, team names, divisions, source IDs, URLs and inclusion decisions.
- [x] Build parser fixtures for current, historical, playoff and non-Raiders pages. Verify selectors and player IDs.
- [x] Create SQLite schema for history and source provenance. Team names are stored per period; alias decisions live in config.
- [ ] Import eligible rosters, skater and goalie totals, standings, schedules, final results and available box scores. Use stable CMHA IDs rather than names or jersey numbers. Review suspected duplicate profiles manually; preserve source mappings.
- [ ] Make reimports safe: rerunning the same data must not change totals, and a corrected result must replace the earlier version. Do not add season totals to the individual games they summarize.
- [ ] Validate points against goals plus assists, scope sums, team records, player totals and game coverage. Compare game sums with season totals where complete. Test team exclusions, multiple rows, roster changes, goalie appearances, missing stats and corrected results.
- [ ] Report coverage by season and source: included/excluded names, earliest verified data, missing games, partial lineups, identity conflicts and discrepancies. Use season totals when game logs are incomplete; do not invent dates, streaks or records.
- [x] Generate first sortable export and report. Reproduction steps in README. Matthys matches the 436-point profile sample; Leveque needs reconciliation.

### 2026-12-16 import handoff

`python3 -m unittest discover -v` passed five tests. `python3 -m importer.build` produced `data/report.md`, CSVs and SQLite. All 43 menu entries checked. Include the 25 Raiders periods since 2013/14, including `x - Terra Raiders` (22 shared IDs with each adjacent regular season). Exclude Devils (2008/09–2012/13) despite 20 IDs overlapping the 2013/14 team, and BDR Angers before them. First schedule count: 426 finals, including 19 without box links. Regular-season results match standings. Check playoff 2022 and 2025 result categories, empty 2015 and 2016 playoff player tables, no 2024 playoff games, and deleted profiles. Leveque's team table omits a 5 GP, 11 point row present on his profile in 2021/22. Compare the 28 game lines before making a decision.

**Exit criterion:** A repeatable import produces Raiders-only totals for all three scopes, with a clear explanation of coverage and unresolved discrepancies. The team can review the first report before website work.

## Phase 2 — Milestones, records and chat reports

### Starting thresholds (configurable proposals)

| Statistic | Targets |
| --- | --- |
| Player games | 1, 25, 50, 100, then every 50 |
| Goals or assists | 1, 10, 25, 50, 75, 100, then every 50 |
| Points | 1, 25, 50, 100, then every 50 |
| Penalty minutes | 50, 100, then every 100 |
| Seasons played | Every 5 distinct seasons with an appearance |
| Goalie games | 10, 25, 50, 100, then every 50 |
| Goalie wins | 1, 10, 25, then every 25 |
| Shutouts or hat tricks | 1, 5, then every 5 |
| Franchise games / wins / goals scored | Every 100 / 50 / 250 respectively |
| Franchise shutouts / seasons / championships | Every 10 / 5 / verified title respectively |

- [ ] Define smaller playoff intervals. Calculate progress and the next target separately for each scope. Recompute rates from underlying counts rather than adding averages.
- [ ] Detect crossings with `previous < target <= current`, including multi-point games. Store the supporting game and date when verifiable. Keep historical achievements separate from newly achieved ones; a first import must not announce every historical milestone.
- [ ] Prioritize **Imminent**, **Approaching**, **On the radar** and **Achieved** using distance and scoring pace where meaningful. Show the exact remaining count even when pace is unknown.
- [ ] Track entry into the top 10, 5 and 3, ties and broken franchise records, personal bests, single-game and single-season highs, scoring streaks and consecutive appearances where coverage supports them.
- [ ] Track team streaks, biggest wins, most goals in a game, best seasons and head-to-head records. Define tie handling and minimum sample sizes for rate-based rankings.
- [ ] Produce plain-text **Pregame** (next opponent/date, milestones and record chases), **Postgame** (verified latest-game crossings only) and **Full** reports. Respect scope, current roster and exclusions. Avoid duplicate announcements after refreshes or corrections.

**Exit criterion:** Fixture tests cover threshold crossings, unchanged refreshes, corrections, scope isolation, roster eligibility, record ties and missing game history. A copied report makes sense without the website.

## Phase 3 — Public website

Use the green, silver and black Viking logo, bold numbers, readable tables and progress bars. Proposed palette: green `#006633`, silver `#A1A6AC`, background `#0D1110`, cards `#181E1B`, text `#F5F5F5`, achievement gold `#FBBF24`. Check contrast and pair colour with text labels.

- [ ] **Dashboard:** season record, goals for/against, standings points, next game in Calgary time, upcoming and recent milestones, franchise leaders, report button and last successful update.
- [ ] **Milestones:** searchable, filterable progress with current value, target, remaining count, priority and scope.
- [ ] **Players and profiles:** current and historical directory, career splits, season charts, records, team rankings and achievement timeline.
- [ ] **Leaderboards and record book:** sort and filter skaters and goalies, active vs. all players, franchise records and record chases.
- [ ] **Team history:** season browser, standings, results, comparisons, data coverage and links back to CMHA.
- [ ] **Reports:** preview and copy each report type with selectable text if clipboard access fails.
- [ ] Verify phone and desktop layouts, keyboard navigation, consistent scope switching, long tables and missing/empty/offseason states.

**Exit criterion:** A teammate can open the site on a phone, find their Raiders totals in each scope and copy an accurate game-day report without signing in.

## Phase 4 — Updates and hosting

- [ ] Confirm Pages support and repository-relative asset paths. Publish only the static site and intended public statistics.
- [ ] Configure scheduled and manual Actions runs. Refresh current data and corrections incrementally, detect new seasons, and provide a controlled historical rebuild.
- [ ] Choose durable database backups and restore procedures across ephemeral runners. Keep the HTTP cache separate from the authoritative history.
- [ ] Validate before publishing. On failure retain the last good dataset and its timestamp. Check stale data, unexpected empty rosters and incomplete exports.
- [ ] Test a manual refresh, repeat run, corrected game, failed import and recovery. Document the public URL and maintenance steps after deployment.

**Exit criterion:** A successful refresh updates the public site automatically; a failed refresh leaves the prior working site available.

## Later enhancements

After the core releases: “On this day” history, side-by-side player comparisons, shared games where lineups permit, a franchise-wide milestone timeline, automatic season recaps and optional men's-league achievement badges.
