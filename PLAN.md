# Raiders Hockey Record Book — project plan and session handoff

**Status (2026-12-16, Calgary): Phases 1–3 complete. Phase 4 workflow implemented and checked locally. GitHub activation and the first public deployment are pending.**

Work inside `/home/jerm/src/hockey-milestone-tracker` only. Preserve the original `logo-home.JPG` tracked in Git. See README for importer commands. Local data is ignored by Git.

**Resume here:** The full backfill is finished. Read [DATA_NOTES.md](DATA_NOTES.md) for coverage and outstanding player questions. The latest build is `website/dist/`; preview it with `python3 -m http.server 4173 --bind 127.0.0.1 --directory website/dist` from the repo root. See [README.md](README.md) for refresh and release instructions. Next: confirm permission to push, configure Pages and run the workflow on `main`. Record the actual public URL after a successful deployment.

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
importer/milestones.py              Career totals, milestones and verified franchise records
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
- [x] Import all eligible periods, rosters, skaters, goalies, standings, schedules and linked player boxes. Review identity conflicts and preserve source IDs.
- [x] Rebuild from cached data, including corrected rows. A second full offline build produced byte-identical JSON.
- [x] Validate points, scope sums, record, player totals, exclusions, goalie appearances and coverage. Compare player lines to period totals and flag conflicts.
- [x] Report coverage, gaps and decisions in `data/coverage.csv`, `data/sources.csv`, `data/validation.txt` and DATA_NOTES.md.
- [x] Generate first sortable export and report. Reproduction steps in README. Matthys matches the 436-point profile sample; Leveque uses the approved 2021/22 profile override in `config/players.json`.

### 2026-12-16 import handoff

43 periods reviewed, 25 included since 2013/14. The snapshot contains 180 named player profiles with appearances, 26 current players, 426 finals (208–166–52), 405 boxes with named lines, two linked defaults and 19 unlinked results. See `data/validation.txt` for nonblocking observations. Leveque's alerts are enabled; Hoang's remain paused pending identity confirmation. Regular season: 398 GP, 198 wins. Playoffs: 28 GP, 10 wins.

**Exit criterion:** A repeatable import produces Raiders-only totals for all three scopes, with a clear explanation of coverage and unresolved discrepancies. The team can review the first report before website work.

## Phase 2 — Milestones, records and chat reports

### Combined and regular-season thresholds

| Statistic | Targets |
| --- | --- |
| Player games | 100, then every 50 |
| Goals or points | 100, then every 50 |
| Assists | 100, then every 50 |
| Penalty minutes | 50, 100, then every 100 |
| Seasons played | Every 5 distinct seasons with an appearance |
| Goalie games and wins | 50, then every 50 |
| Shutouts or hat tricks | 1, 5, then every 5 |
| Franchise games / wins / goals scored | Every 100 / 50 / 500 respectively |
| Franchise shutouts / seasons / championships | Every 10 / 5 / verified title respectively |

- [x] Configure separate playoff intervals and calculate progress per scope.
- [x] Detect crossings including multi-point games, retaining supporting game and date. Separate history from latest-game reports.
- [x] Prioritize by remaining amount and pace. Separate achieved events from pending targets.
- [x] Track verified franchise record ties, breaks and sole leads, personal bests, single-game and single-season highs, scoring streaks and consecutive appearances where coverage supports them. Omit chase predictions and ranking-tier alerts.
- [x] Track team streaks, biggest wins, most wins/goals in a season and head-to-head records. Retain ties. No rate rankings without a minimum sample.
- [x] Produce plain-text **Pregame**, **Postgame** and **Full** reports. Respect scope, current roster and exclusions.

### 2026-12-16 engine handoff

`python3 -m importer.book` generates three scopes plus nine reports. Rebuild after backfill. Franchise record achievements are dated only when all games have lineups and the stat reconciles across the period. All players in a game are ranked simultaneously. No reliable championships source yet.

**Exit criterion:** Fixture tests cover threshold crossings, unchanged refreshes, corrections, scope isolation, roster eligibility, record ties and missing game history. A copied report makes sense without the website.

## Phase 3 — Public website

Use the green, silver and black Viking logo, bold numbers, readable tables and progress bars. Proposed palette: green `#006633`, silver `#A1A6AC`, background `#0D1110`, cards `#181E1B`, text `#F5F5F5`, achievement gold `#FBBF24`. Check contrast and pair colour with text labels.

- [x] Dashboard: banner, fixture, milestone watch, recent achievements, leaders, team stats and freshness.
- [x] Searchable and filterable milestones with scoped progress and priorities.
- [x] Limit Upcoming to 15 after filtering, hide Tracking by default and allow expansion.
- [x] Current and former player profiles, career splits, season charts, records, rankings and history.
- [x] Players combines the roster and rankings. Default: active roster by points. Franchise Leaders links open all players by selected stat. P/GP uses unrounded totals for sorting; zero-game players are unranked.
- [x] Season browser, standings, results, comparisons, coverage and links to CMHA.
- [x] Selectable reports and clipboard fallback.
- [x] Production build and Chrome smoke tests at 320, 390 and 1360px. Exercised report copy, Escape, mobile menu, scopes, profiles, tables and empty search. See README.

Implementation: React, TypeScript and Vite with scoped components and plain CSS. Native progress bars handle the charts. The static site consumes `data/book.json` at build time. In this workspace Node was bootstrapped locally; use `export PATH="$PWD/data/node-linux-x64/package/bin:$PATH"` at the repo root if Node is not already installed.

**Exit criterion:** A teammate can open the site on a phone, find their Raiders totals in each scope and copy an accurate game-day report without signing in.

## Phase 4 — Updates and hosting

- [ ] Confirm Pages support and repository-relative asset paths. Publish only the static site and intended public statistics.
- [x] Scheduled and manual workflow with incremental refresh, season discovery and full rebuild option.
- [x] Separate raw-page cache and validated SQLite backup artifacts. See README for recovery and retention.
- [x] Gate publishing on tests, checks for freshness, scope consistency, roster and historical coverage, and a successful browser smoke test. A failure keeps the prior deployment.
- [x] Test local refresh, repeat build, correction fixtures, failed release checks, recovery and backup restore.
- [ ] Run Actions on GitHub, verify hosted refresh and rollback behaviour, and document the public URL.

### 2026-12-16 release handoff

`python3 -m importer.download --refresh` filled the last 31 boxes and refreshed the latest period. `python3 -m importer.build`, `python3 -m importer.book`, `python3 -m importer.validate` passed. The gate caught both incomplete downloads and two default-only boxes before explicit default handling. SQLite backup/restore produced an equivalent book. `python3 -m unittest discover -v` passed 16 tests; `actionlint` passed. `npm --prefix website run build` and `npm --prefix website run smoke` passed. The generated JSON, database and website build are local artifacts. A fresh runner must fetch history. Commits are local on `main`; nothing has been pushed or deployed.

**Exit criterion:** A successful refresh updates the public site automatically; a failed refresh leaves the prior working site available.

## Later enhancements

After the core releases: “On this day” history, side-by-side player comparisons, shared games where lineups permit, a franchise-wide milestone timeline, automatic season recaps and optional men's-league achievement badges.

### 2026-12-16 milestone and dashboard handoff

Commit `557883e` removed the duplicate Team milestones panel, chase predictions and top 10/5/3 alerts. The dashboard shows six targets alongside Recently reached and Franchise leaders. Upcoming shows up to 15 after filtering. **Show all milestones** sits below the list; **Show less** collapses it and returns to the top. Team goal intervals are 500 for Combined and Regular Season and 50 for Playoffs. See [Milestone rules](README.md#milestone-rules).

Regenerated the book and nine reports with `python3 -m importer.book`. `python3 -m unittest discover` (16 tests), `python3 -m importer.validate`, `npm --prefix website run build` and `npm --prefix website run smoke` passed. Chrome checks at 390 and 1360px confirmed expansion and collapse across all scopes. Next: confirm push permission for Pages deployment.

### 2026-12-16 importer review handoff

Release checks now require both roles in played periods except the 2014–16 playoffs. Removing goalies from an in-memory snapshot blocked all 21 applicable periods. Regenerated CSVs matched website GP across all scopes. `python3 -m importer.book` restored six achievements for playoff game 15746 in the scoped reports.

`python3 -m unittest discover -v` (19 tests), `python3 -m importer.validate`, `npm --prefix website run build` and `npm --prefix website run smoke` passed. Next: confirm push permission for Pages deployment.
