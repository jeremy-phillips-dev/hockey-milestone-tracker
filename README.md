# Raiders hockey milestone tracker

See [PLAN.md](PLAN.md) for decisions and the session handoff. Use Linux, Python 3.11+ and SQLite 3.39+.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m importer.download --stage inventory
python -m importer.download --stage seasons
python -m importer.build
```

`inventory` caches the season menu and team stats for every period. `seasons` adds schedules, rosters and standings for approved names in `config/franchise.json`. Unknown names default to review. The newest menu entry supplies the current roster.

For a full backfill run `python -m importer.download` then `python -m importer.build`. Downloading 400+ box scores takes over an hour at CMHA's 10-second minimum spacing. Rerun to resume; use only one downloader. `--refresh` refetches the index and latest period; for older corrections remove the affected cached page and resume. The build is offline and can run during downloads for a partial snapshot.

## Outputs (ignored by Git)

- `data/raiders.db`: SQLite snapshot rebuilt from `data/cache/`, with `source` provenance and `season` inclusion decisions.
- `data/report.md`: provisional W-L-T, points leaders and current-roster watch. The watch uses selected targets within ten; detailed thresholds are Phase 2.
- `data/{combined,regular,playoffs}.csv`, `data/watch-*.csv`, `data/roster.csv`: sortable exports. `config/players.json` accepts reviewed string ID mappings under `aliases` and canonical IDs under `exclude_alerts`.
- `data/coverage.csv`, `data/sources.csv`, `data/validation.txt`: counts, URLs, timestamps and flags. Zero coverage does not establish zero participation. Unlinked schedule results count towards team totals. Overtime losses count as losses. Player totals use team tables; goalie appearances overlap skater GP. Deleted profiles remain in SQLite but are omitted from rankings. Game lines validate rather than inflate totals.
