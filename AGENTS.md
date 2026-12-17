# Raiders record book

## Pick the shortest rebuild path (from repo root)

- **UI only:** Reuse `data/book.json`. Both `npm --prefix website run dev` and `npm --prefix website run build` copy it to `website/public/book.json` before starting. After re-exporting during development, run `npm --prefix website run sync` and reload. `website/src/main.tsx` fetches `./book.json`; keep URLs relative for GitHub Pages.
- **Milestones or chat reports:** With `data/raiders.db` present, run `python3 -m importer.book` to regenerate the JSON and nine reports. Edit thresholds in `config/milestones.json`; the last interval repeats. `importer/report.py` generates separate provisional reports, not the website watch.
- **Parsing, schema, franchise or identity changes:** Run `python3 -m importer.build` before `importer.book`. This offline step **replaces** the database from `data/cache/`, even with partial history. Never run it over a restored snapshot until the cache is repopulated.
- **Missing data:** See `README.md` for staged imports and backup recovery. Run one CMHA downloader only; respect robots rules and the 10-second minimum delay. `python3 -m importer.download --refresh` also fetches missing history. `--rebuild` refetches everything (90+ minutes).

## Verification

- Python: `python3 -m unittest discover -v`. One test: `python3 -m unittest -v importer.test_milestones.MilestoneTest.test_only_record_changes_trigger_alerts`.
- After export: `python3 -m importer.validate`. `--partial` skips freshness and linked-box requirements for local work only.
- Website: Node 22.12+; if the local bootstrap exists, `export PATH="$PWD/data/node-linux-x64/package/bin:$PATH"`. Install with `npm --prefix website ci`. Run `npm --prefix website run build` (includes typecheck) before `npm --prefix website run smoke`; smoke serves the existing `dist/` and requires installed Google Chrome.

## Data and handoff

- Read `DATA_NOTES.md` before changing attribution. CMHA team ID 19 spans other clubs. Use approved Raiders periods and team tables for player totals, schedule finals for team results, and reconciled game lines for dates. Never add box scores to season totals.
- Keep unresolved IDs separate. Roster eligibility and alert exclusions must not remove historical stats. Check Combined, Regular Season and Playoffs separately.
- Preserve `logo-home.JPG`; `website/logo.py` generates the web crest. Follow `PLAN.md` for team decisions and end-of-session handoffs; its proposed directory tree is historical.
