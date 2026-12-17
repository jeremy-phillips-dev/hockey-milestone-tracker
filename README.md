# Raiders hockey milestone tracker

See [PLAN.md](PLAN.md) for the handoff and [DATA_NOTES.md](DATA_NOTES.md) for franchise history and source discrepancies. Use Linux, Python 3.11+ and SQLite 3.39+.

If a local production build already exists, run `python3 -m http.server 4173 --bind 127.0.0.1 --directory website/dist` and open [the local dashboard](http://127.0.0.1:4173/). For a fresh checkout, follow the import and website steps below.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m importer.download --stage inventory
python -m importer.download --stage seasons
python -m importer.build
python -m importer.book
```

`inventory` caches the season menu and team stats for every period. `seasons` adds schedules, rosters and standings for approved names in `config/franchise.json`. Unknown names default to review. The newest menu entry supplies the current roster.

For a full backfill run `python -m importer.download` then `python -m importer.build` and `python -m importer.book`. Downloading 400+ box scores takes over an hour at CMHA's 10-second minimum spacing. Rerun to resume; use only one downloader. `--refresh` refetches the index, newest period tables and three newest boxes, plus missing pages. `--rebuild` refetches all history for corrections. The build is offline and can run during downloads for a partial snapshot.

## Record book and team chat

`python -m importer.book` reads the snapshot and writes `data/book.json` and nine `data/{combined,regular,playoffs}-{pregame,postgame,full}.txt` reports. Run after each rebuild. Current roster IDs are eligible except `exclude_alerts` and unresolved `reviews` in `config/players.json`. Historical records include former players.

Edit `config/milestones.json` to tune targets. Each list continues at its final interval. Priorities estimate remaining games from scoring pace. A tied ranking uses the number of strictly better totals plus one. A game date requires the available lines for that statistic to match the published period total. A missing box breaks player streaks; recorded hat tricks and game records are limited to available boxes. Each postgame report uses the latest completed game in its selected scope and is regenerated rather than queued or sent.

## Milestone rules

- **Dashboard:** Milestone Watch shows up to six upcoming targets. Team and player milestones share the same list.
- **Milestones → Upcoming:** Search and filters apply before the 15-entry cap. Long-term **Tracking** targets are hidden by default. Select **Tracking** to see only those targets, or use **Show all milestones** at the bottom to see every matching target. **Show less** restores the cap and scrolls back to the top of the list.
- **Team goals:** Combined and Regular Season milestones occur every 500 goals. Playoff milestones occur every 50 goals.
- **Franchise records:** Alerts cover verified record breaks, ties and moves into sole possession. Leaderboards still show current rankings. The site and team-chat reports omit chase predictions and alerts for entering the top 10, 5 or 3.

## Website

After exporting `data/book.json`, use Node 22.12+ and npm from the repo root:

```sh
npm --prefix website ci
npm --prefix website run dev
```

For a production preview, run `npm --prefix website run build` then `npm --prefix website run preview`. The site is static; only `website/dist/` is intended for hosting. `npm --prefix website run smoke` tests the build with installed Google Chrome at phone and desktop widths. Rebuild after exporting updated data. `website/logo.py` optionally regenerates the optimized crest from `logo-home.JPG` with Pillow.

## Outputs (ignored by Git)

- `data/raiders.db`: SQLite snapshot rebuilt from `data/cache/`, with `source` provenance and `season` inclusion decisions.
- `data/report.md`: provisional W-L-T, points leaders and current-roster watch. This report lists selected targets within ten. The website and team-chat reports use the [milestone rules](#milestone-rules) above.
- `data/{combined,regular,playoffs}.csv`, `data/watch-*.csv`, `data/roster.csv`: sortable exports. `config/players.json` accepts reviewed string ID mappings under `aliases` and canonical IDs under `exclude_alerts`.
- `data/coverage.csv`, `data/sources.csv`, `data/validation.txt`: counts, URLs, timestamps and flags. Zero coverage does not establish zero participation. Unlinked schedule results count towards team totals. Overtime losses count as losses. Player totals use team tables; goalie appearances overlap skater GP. Deleted profiles remain in SQLite but are omitted from rankings. Game lines validate rather than inflate totals.

## Publishing and recovery

1. Enable Actions and **Settings → Pages → Source: GitHub Actions** for this repository. The hosting account must support Pages for the repository's visibility.
2. Once the workflow is on `main`, use **Actions → Raiders record book → Run workflow**. A cold start takes about 90 minutes. Later runs restore the raw-page cache. The daily trigger is 10:27 UTC (03:27 or 04:27 in Calgary). Run manually with “Fetch full CMHA history again” for older corrections.
3. Check the deployment URL in the Actions summary. Only a successful `main` build can deploy. `python -m importer.validate` checks historical coverage, roster, standings, box completeness, freshness and scope totals. Local `--partial` omits freshness and linked-box requirements and is never used for deployment. Review `import-review` on failure, fix the source or parsing issue, and rerun. A failed validation does not replace Pages or its last successful timestamp.
4. Successful builds retain a `raiders-backup-*` Actions artifact (up to 90 days, subject to repository policy). Download and archive a known-good copy outside Actions for long-term retention. To restore, extract `raiders.db`, `book.json` and `sources.csv` into `data/` in a clean checkout. Use `python -m importer.book` and `npm --prefix website run build` to recreate the static site from the database. Avoid running the raw-page build over a restored database until the cache has been repopulated. The cache is disposable, not the backup.
