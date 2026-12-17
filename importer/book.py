"""Build the public record book from a validated local SQLite snapshot."""
import json
import re
import sqlite3
from collections import Counter, defaultdict

from .build import CONFIG
from .milestones import SCOPES, reports, summarize, team_delta
from .source import DATA


def group():
    return defaultdict(Counter)


def load_splits(db, players):
    splits = defaultdict(group)
    for row in db.execute('SELECT * FROM skater'):
        if row['pid'] in players:
            splits[row['season']][row['pid']].update(games=row['gp'], points=row['pts'],
                goals=row['g'], assists=row['a'], pim=row['pim'])
    for row in db.execute('SELECT * FROM goalie'):
        if row['pid'] in players:
            values = splits[row['season']][row['pid']]
            values.update(goalie_gp=row['gp'], wins=row['w'], shutouts=row['so'])
            values['games'] = max(values['games'], values['goalie_gp'])
    return splits


def load_lines(db, players, games, splits):
    by_game = defaultdict(group)
    defaults = {r[0] for r in db.execute('''SELECT game FROM line JOIN player ON player.id=line.pid
        GROUP BY game HAVING min(lower(name) IN ('default game','defaulted game'))=1''')}
    for row in db.execute('SELECT * FROM line'):
        if row['pid'] in players:
            by_game[row['game']][row['pid']].update(games=1, goals=row['g'], assists=row['a'],
                points=row['pts'], pim=row['pim'], hats=int(row['g'] >= 3))
    for row in db.execute('SELECT *, count(*) OVER (PARTITION BY game) n FROM goalie_line'):
        if row['pid'] in players:
            values = by_game[row['game']][row['pid']]
            values['games'] = values['goalie_gp'] = 1
            if row['n'] == 1:
                game = games[row['game']]
                values['wins'] = int(game['result'].endswith('W'))
                values['shutouts'] = int(game['ga'] == 0)
    lines = defaultdict(lambda: defaultdict(list))
    for game in games.values():
        sid = game['season']
        entries = by_game[game['id']]
        game['box'] = bool(entries)
        game['defaulted'] = game['id'] in defaults
        for pid, delta in entries.items():
            lines[sid][pid].append((game, delta))
            if delta['hats']:
                splits[sid][pid]['hats'] += 1
    return lines, by_game


def records(finals, rows, by_game):
    """Keep every tie. A missing box ends player streaks, not team streaks."""
    best, personal = {}, defaultdict(dict)
    opponents, streaks = group(), Counter()
    runs = group()

    def note(key, value, detail, pid='team'):
        if value <= 0:
            return
        if pid != 'team':
            personal[pid][key] = max(personal[pid].get(key, 0), value)
        if key not in best or value > best[key]['value']:
            best[key] = dict(value=value, holders=[])
        if value == best[key]['value']:
            best[key]['holders'].append(dict(id=pid, detail=detail))

    season_stats = group()
    for year, players in rows.items():
        for pid, totals in players.items():
            for key in ('points', 'goals', 'assists', 'games', 'pim', 'wins', 'shutouts'):
                note('Season ' + key, totals[key], year, pid)
    for game in finals:
        other = re.sub(r'^[xyz]+\s*-\s*', '', game['opponent'])
        opponents[other].update(team_delta(game))
        season_stats[game['year']].update(team_delta(game))
        label = f"{game['day']} vs {other}"
        diff = game['gf'] - game['ga']
        note('Biggest win', diff, label)
        note('Team goals in a game', game['gf'], label)
        for key, continues in [('Winning streak', diff > 0), ('Unbeaten streak', diff >= 0)]:
            streaks[key] = streaks[key] + 1 if continues else 0
            note(key, streaks[key], label)
        entries = by_game[game['id']]
        for pid in set(runs) - set(entries):
            del runs[pid]
        for pid, line in entries.items():
            for key in ('points', 'goals', 'assists', 'pim'):
                note('Single-game ' + key, line[key], label, pid)
            for key, stat in [('Point streak', 'points'), ('Consecutive games', 'games')]:
                runs[pid][key] = runs[pid][key] + 1 if line[stat] else 0
                note(key, runs[pid][key], label, pid)
    for year, team in season_stats.items():
        note('Most wins in a season', team['wins'], str(year))
        note('Most goals in a season', team['goals'], str(year))
    return dict(records=best, personal=personal, opponents=opponents)


def book(db):
    db.row_factory = sqlite3.Row
    periods = [dict(row) for row in db.execute('''SELECT * FROM season WHERE decision='include'
                    ORDER BY start_year,scope DESC''')]
    if not periods:
        raise ValueError('No approved seasons')
    current = periods[-1]['id']
    players = {row['id']: dict(row) for row in db.execute('''SELECT id,name,jersey,role,
        pid IS NOT NULL active FROM named_player LEFT JOIN roster ON id=pid AND season=?
        WHERE pid IS NOT NULL OR EXISTS (SELECT 1 FROM skater s WHERE s.pid=id AND gp>0)
              OR EXISTS (SELECT 1 FROM goalie g WHERE g.pid=id AND gp>0)
        ORDER BY name,id''', (current,))}
    reviews = {r['id']: r['reason'] for r in CONFIG.get('reviews', [])}
    eligible = {pid for pid, p in players.items() if p['active']} - set(CONFIG['exclude_alerts']) - reviews.keys()
    splits = load_splits(db, players)
    games = {r['id']: dict(r) for r in db.execute('SELECT * FROM game ORDER BY day,id')}
    lines, by_game = load_lines(db, players, games, splits)
    by_period = defaultdict(list)
    latest, upcoming = None, None
    for game in games.values():
        by_period[game['season']].append(game)
        if game['gf'] is not None:
            latest = game
            upcoming = None
        elif game['season'] == current and game['status'] == 'Preview' and not upcoming:
            upcoming = game
    for period in periods:
        sid = period['id']
        period['teamStats'] = Counter()
        period['boxes'] = 0
        for game in by_period[sid]:
            game['year'] = period['start_year']
            if game['gf'] is not None:
                period['teamStats'].update(team_delta(game))
                period['boxes'] += int(game['box'])
        period['hasStats'] = any(row['games'] for row in splits[sid].values())
        s = db.execute('SELECT * FROM standing WHERE season=?', (sid,)).fetchone()
        period['standing'] = dict(s) if s else None
    names = {pid: p['name'] for pid, p in players.items()}
    names['team'] = 'Raiders'
    summaries = {}
    scope_by_period = {p['id']: p['scope'] for p in periods}
    for scope in SCOPES:
        summary = summarize(periods, by_period, splits, lines, eligible, scope)
        years = defaultdict(group)
        finals = []
        for period in periods:
            if scope != 'combined' and scope != period['scope']:
                continue
            sid = period['id']
            finals.extend(g for g in by_period[sid] if g['gf'] is not None)
            for pid, stats in splits[sid].items():
                years[str(period['start_year'])][pid].update(stats)
        summary.update(records(finals, years, by_game))
        next_game = upcoming if upcoming and scope in ('combined', scope_by_period[upcoming['season']]) else None
        summary['reports'] = reports(scope, summary, names, eligible,
            latest if latest and summary['latest'] == latest['id'] else None, next_game)
        summaries[scope] = summary
    timestamp = db.execute('SELECT retrieved_utc FROM source WHERE key=?', ('stats-' + current,)).fetchone()[0]
    return dict(periods=periods, players=players, splits=splits, games=list(games.values()),
                latest=latest, upcoming=upcoming, updated=timestamp, scopes=summaries,
                eligible=sorted(eligible), reviews=reviews)


def export():
    db = sqlite3.connect(f'file:{DATA / "raiders.db"}?mode=ro', uri=True)
    try:
        data = book(db)
    finally:
        db.close()
    target = DATA / 'book.json'
    temp = target.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'), sort_keys=True))
    temp.replace(target)
    for scope, summary in data['scopes'].items():
        for mode, text in summary['reports'].items():
            (DATA / f'{scope}-{mode}.txt').write_text(text + '\n')
        print(scope, summary['team'], len(summary['events']), 'dated milestones')


if __name__ == '__main__':
    export()
