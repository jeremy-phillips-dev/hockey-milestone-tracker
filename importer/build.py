"""Rebuild a complete local snapshot from cached sources, without network access."""
import json
import sqlite3
import fcntl
from datetime import datetime, timezone

from . import parse
from .download import RULES, identity
from .source import BASE, CACHE, DATA, ROOT, page, path, seasons

CONFIG = json.loads((ROOT / 'config/players.json').read_text())


def load(db, key):
    file = CACHE / key
    if not file.exists():
        return None
    stamp = datetime.fromtimestamp(file.stat().st_mtime, timezone.utc).isoformat()
    db.execute('INSERT INTO source VALUES (?,?,?)', (key, BASE + path(key), stamp))
    return page(key)


def insert(db, table, values):
    marks = ','.join('?' for _ in values)
    db.execute(f'INSERT INTO {table} VALUES ({marks})', values)


def import_players(db, soup, period, kind, game=None):
    for source_id, cells, fields in parse.players(soup, period):
        pid = CONFIG['aliases'].get(source_id, source_id)
        db.execute('INSERT OR IGNORE INTO player VALUES (?,?)', (pid, cells[1]))
        if kind == 'roster':
            db.execute('INSERT OR IGNORE INTO roster VALUES (?,?,?,?)',
                       (period, pid, cells[0], cells[3]))
            continue
        if kind == 'stats':
            if 'W' in fields:
                table, keys = 'goalie', 'GP W L T GA SO'
            else:
                table, keys = 'skater', 'GP G A PTS PIM SH PP'
        elif 'SA' in fields:
            table, keys = 'goalie_line', 'SA GA SV MIN'
        else:
            table, keys = 'line', 'G A P PIM'
        values = [fields[k] if k == 'MIN' else int(fields[k]) for k in keys.split()]
        insert(db, table, [game or period, pid, *values])


def populate(db):
    db.executescript((ROOT / 'importer/schema.sql').read_text())
    load(db, 'index')
    for period, label in seasons().items():
        playoff = label.startswith('Playoffs')
        year = int(label.split()[-1] if playoff else label[:4]) - int(playoff)
        stats = load(db, 'stats-' + period)
        name, division, decision = None, None, 'missing'
        if stats:
            name, division = identity(stats, period)
            decision = next((key for key, names in RULES.items() if name in names), 'review')
        insert(db, 'season', [period, label, 'playoffs' if playoff else 'regular',
                              year, name, division, decision])
        if decision != 'include':
            continue
        import_players(db, stats, period, 'stats')
        # Approved profile totals replace the team row, even after a full reimport.
        for override in CONFIG.get('skater_overrides', []):
            if override['season'] != period:
                continue
            updated = db.execute('''UPDATE skater SET gp=:gp, g=:g, a=:a, pts=:pts,
                pim=:pim, sh=:sh, pp=:pp WHERE season=:season AND pid=:id''', override)
            if updated.rowcount != 1:
                raise ValueError(f"Expected one skater row for {override['source']}")
        roster = load(db, 'roster-' + period)
        if roster:
            import_players(db, roster, period, 'roster')
        standings = load(db, 'standings-' + period)
        if standings:
            for record in parse.standings(standings, period):
                insert(db, 'standing', [period, *(int(record[k]) for k in 'GP W L T PTS GF GA'.split())])
        fixture = load(db, 'schedule-' + period)
        if fixture:
            for game in parse.schedule(fixture, label):
                insert(db, 'game', [period, *game])
                if game[-1] is not None:
                    box = load(db, 'box-' + game[0])
                    if box:
                        import_players(db, box, period, 'box', game[0])


def build():
    with (DATA / 'build.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rebuild_snapshot()


def rebuild_snapshot():
    from .report import export
    temp = DATA / 'snapshot.tmp'
    temp.unlink(missing_ok=True)
    db = sqlite3.connect(temp)
    db.row_factory = sqlite3.Row
    try:
        with db:
            populate(db)
            export(db, CONFIG['exclude_alerts'], CONFIG.get('reviews', []))
    finally:
        db.close()
    temp.replace(DATA / 'raiders.db')


if __name__ == '__main__':
    build()
