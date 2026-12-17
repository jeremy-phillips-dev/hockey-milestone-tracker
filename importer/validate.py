"""Release gate. Unverified snapshots must not replace the deployed site."""
import argparse
import json
import sqlite3
from datetime import datetime, timedelta, timezone

from .source import DATA


def validate(db, book, *, complete=True, now=None):
    now = now or datetime.now(timezone.utc)
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    check(db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'SQLite integrity check failed')
    periods = book['periods']
    check(len(periods) >= 25 and periods[0]['start_year'] == 2013, 'Lost Raiders history')
    check(not db.execute("SELECT 1 FROM season WHERE decision IN ('missing','review')").fetchone(),
          'Missing season or unreviewed franchise name')
    check(periods[-1]['id'] == db.execute('SELECT id FROM season ORDER BY rowid LIMIT 1').fetchone()[0],
          'Newest CMHA period is not included')
    check(sum(p['active'] for p in book['players'].values()) >= 5, 'Current roster missing or too small')
    check(set(book['eligible']) <= {pid for pid,p in book['players'].items() if p['active']},
          'An inactive player is eligible for alerts')
    check(len(book['scopes']['combined']['totals']) >= 170, 'Unexpected loss of historical players')
    check(not db.execute('SELECT 1 FROM skater WHERE pts!=g+a OR gp<0 OR g<0 OR a<0').fetchone(),
          'Inconsistent scoring totals')
    check(not db.execute('SELECT 1 FROM line WHERE pts!=g+a').fetchone(), 'Inconsistent game points')
    for table in ('skater', 'goalie'):
        check(not db.execute(f'SELECT 1 FROM {table} GROUP BY season,pid HAVING count(*)>1').fetchone(),
              f'Duplicate {table} rows require identity review')
    for period in periods:
        label = period['label']
        stats, standing = period['teamStats'], period['standing']
        check(standing is not None, f'{label}: no standings')
        if not standing:
            continue
        for field, column in [('games','gp'), ('goals','gf'), ('against','ga')]:
            check(stats.get(field, 0) == standing[column], f'{label}: schedule and standings disagree on {field}')
        # CMHA has no usable player totals for the 2014–16 playoffs.
        sid = period['id']
        if stats.get('games') and sid not in {'39','41','44'}:
            splits = book['splits'].get(sid, {})
            # Exported games include both roles, so check role-specific GP at the source.
            for table, field in (('skater', 'games'), ('goalie', 'goalie_gp')):
                players = db.execute(f'SELECT pid FROM {table} WHERE season=? AND gp>0', (sid,))
                check(any(splits.get(pid, {}).get(field, 0) > 0 for pid, in players),
                      f'{label}: missing {table} totals')
        if period['scope'] == 'regular':
            for field, column in [('wins','w'), ('losses','l'), ('ties','t')]:
                check(stats.get(field, 0) == standing[column], f'{label}: standings disagree on {field}')
    check(sum(g['gf'] is not None for g in book['games']) >= 426, 'Unexpected loss of team results')
    if complete:
        check(sum(g['box'] or g.get('defaulted', False) for g in book['games']) >= 407,
              'Unexpected loss of historical box links')
        missing = [g['id'] for g in book['games'] if g['gf'] is not None and not g['box']
                   and not g.get('defaulted') and not g['id'].startswith('unlinked:')]
        check(not missing, f'Missing linked game lines: {missing[:10]} ({len(missing)} total)')
        checked = datetime.fromisoformat(book['updated'])
        check(timedelta(minutes=-5) <= now - checked < timedelta(hours=24), 'Current stats fetch is stale')
        current = periods[-1]['id']
        for kind in ('stats', 'schedule', 'roster', 'standings'):
            source = db.execute('SELECT retrieved_utc FROM source WHERE key=?', (kind + '-' + current,)).fetchone()
            check(source is not None and timedelta(minutes=-5) <= now - datetime.fromisoformat(source[0]) < timedelta(hours=24),
                  f'Current {kind} is missing or stale')
    for key in ('games', 'wins', 'losses', 'ties', 'goals', 'against'):
        values = [book['scopes'][s]['team'].get(key,0) for s in ('combined','regular','playoffs')]
        check(values[0] == values[1] + values[2], f'Team scope mismatch: {key}')
    for pid, totals in book['scopes']['combined']['totals'].items():
        for stat in ('games', 'goals', 'assists', 'points', 'pim', 'wins', 'shutouts'):
            other = sum(book['scopes'][s]['totals'].get(pid, {}).get(stat,0) for s in ('regular','playoffs'))
            check(totals[stat] == other, f'Player scope mismatch: {pid} {stat}')
    if errors:
        raise ValueError('\n'.join(errors))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--partial', action='store_true', help='local only: allow old or incomplete box cache')
    args = parser.parse_args()
    db = sqlite3.connect(f'file:{DATA / "raiders.db"}?mode=ro', uri=True)
    validate(db, json.loads((DATA / 'book.json').read_text()), complete=not args.partial)
    db.close()
    print('Partial checks passed' if args.partial else 'Ready to publish')
