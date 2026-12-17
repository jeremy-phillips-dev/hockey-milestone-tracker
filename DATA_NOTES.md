# CMHA record book — reconciliation notes

## Which seasons count?

Use the CMHA team 19 [season menu](https://cmhahockey.com/team/19/home). The 43 selector entries in the initial December 2026 snapshot include 25 Raiders periods: 14 regular seasons from 2013/14 and 11 playoff entries. The first Raiders name found was [Terra Raiders](https://cmhahockey.com/team/19/stats/?season=37). [2014/15](https://cmhahockey.com/team/19/stats/?season=40) has the standings prefix `x -` and 22 player IDs overlapping each adjacent regular season. Include Terra Raiders, Raymond James Raiders and Raiders across divisions. Exclude BDR Angers and Devils; 20 shared IDs across the Devils/Raiders boundary don't establish that the team wants those games counted.

## Which source wins?

- Team record: completed schedule results, including listed results without game links. An overtime loss counts as a loss. All regular-season records matched the corresponding standings in the initial snapshot. The [2025 playoffs](https://cmhahockey.com/team/19/schedule/?season=1066) include an OTL not counted under L in standings. The [2022 playoffs](https://cmhahockey.com/team/19/schedule/?season=61) include a 5–4 win absent from the standings W column. Standings points remain those published by CMHA.
- Player totals: team-specific season tables including goalies in the GP column. The profile's headline total can include other teams or repeated rows. Scoresheets are supporting evidence for timing, not an additional source of points. A dated achievement requires the relevant game statistic to reconcile to the period total. Recorded hat tricks, game highs and streaks are lower bounds in periods with missing lines. Inconsistent shot counts make save percentages unsuitable for rankings.
- Coverage: 19 of the 426 initial finals had no linked player box. Playoffs 2014 have zero skater totals despite results; the 2015 and 2016 playoff tables have no players. The 2024 playoff period has no listed games. Missing player credit is never assigned by inferring a scorer from the final score. Consult generated `data/coverage.csv`, `data/validation.txt` and `data/sources.csv` for period-level details.

## Approved profile overrides

Andrew Leveque (`127131`), 2021/22 regular season (`60`): use both Raymond James Raiders rows on his [CMHA profile](https://cmhahockey.com/player/127131/home/?team=19&season=60) per team direction. The 23 GP / 48 PTS and 5 GP / 11 PTS rows combine to **28 GP, 25 G, 34 A, 59 PTS, 20 PIM**. `config/players.json` pins this replacement for every rebuild. Alerts are enabled. The [team table](https://cmhahockey.com/team/19/stats/?season=60) lists only the first row and the boxes total 26 GP / 56 PTS, so expect a reconciliation flag. No missing points are assigned to specific games.

## Review queue

Six schedule entries have a 1–0 or 0–0 result with no box link. They count for W–L–T but not as verified shutouts. Of 407 linked boxes, 405 have player lines. [8085](https://cmhahockey.com/game/8085/team-stats) and [9286](https://cmhahockey.com/game/9286/team-stats) have only `Default Game` and `Defaulted Game` placeholders. The latter accounts for one of the seven CMHA goalie shutouts. The record book counts six after excluding that default.

`config/players.json` holds alert exclusions, reviews and confirmed ID mappings. Keep questionable identities separate; update `aliases` with the older string ID as key and the retained ID as value only after confirmation. Remove a resolved review and rebuild from the cache. If aliases share a game or a season, reconcile the raw rows before publishing. Deleted and default-game placeholders stay in SQLite for auditing but are omitted from the public directory, rankings and alerts.

| Case | Evidence and decision |
| --- | --- |
| Matthew Hoang `296773` and Matt Hoang `268582` | Both listed as #29 in adjacent seasons, with different IDs. Keep separate and pause current alerts pending confirmation. |
| Other possible duplicate profiles | Connor Coates `65399/37730`, Aaron Joyes `54936/95431`, JD Stevenson `77118/127130`, Jacob/Jake Lapointe `261150/287298`, and Mike/Michael Oldfield `275879/293081`. A matching name or jersey alone isn't proof. |
