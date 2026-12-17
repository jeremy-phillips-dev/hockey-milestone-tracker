import csv
from .milestones import RULES, targets
from .source import DATA


def write(name, fields, rows):
    with (DATA / f'{name}.csv').open('w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(fields.split())
        writer.writerows(rows)


def leaders(db, scope):
    return db.execute('''
        WITH selected AS (SELECT id FROM season WHERE scope=? OR ?='combined'),
        s AS (SELECT season,pid,sum(gp) gp,sum(g) g,sum(a) a,sum(pts) pts,sum(pim) pim
              FROM skater WHERE season IN selected GROUP BY season,pid),
        k AS (SELECT season,pid,sum(gp) goalie_gp,sum(w) w,sum(so) so
              FROM goalie WHERE season IN selected GROUP BY season,pid),
        splits AS (SELECT pid,max(coalesce(gp,0),coalesce(goalie_gp,0)) games,
                          g,a,pts,pim,goalie_gp,w,so
                   FROM s FULL JOIN k USING (season,pid))
        SELECT id,name,sum(games) games,coalesce(sum(g),0) goals,coalesce(sum(a),0) assists,
               coalesce(sum(pts),0) points,coalesce(sum(pim),0) pim,
               sum(goalie_gp) goalie_gp,sum(w) wins,sum(so) shutouts
        FROM named_player JOIN splits ON id=pid
        GROUP BY id,name HAVING sum(games)>0
        ORDER BY points DESC, goals DESC, name, id
    ''', (scope, scope)).fetchall()


def watch(rows, active, excluded=(), scope='combined'):
    rules = RULES['playoffs' if scope == 'playoffs' else 'player']
    # The simple leaderboard CSV has no game-line or season-count columns.
    rules = {k: v for k, v in rules.items() if k not in ('hats', 'seasons')}
    for row in rows:
        if row['id'] not in active or row['id'] in excluded:
            continue
        stats = {key: row[key] or 0 for key in rules}
        for item in targets(row['id'], stats, rules):
            if item['value'] and item['need'] <= 10:
                yield item['need'], row['name'], item['stat'], item['value'], item['target'], row['id']


def issues(db):
    checks = {
        'unlinked final': "SELECT season,id FROM game WHERE id LIKE 'unlinked:%'",
        'no player stats': '''SELECT id,label FROM season WHERE decision='include'
             AND NOT EXISTS (SELECT 1 FROM skater WHERE season=id)''',
        'no schedule results': '''SELECT id,label FROM season WHERE decision='include'
             AND NOT EXISTS (SELECT 1 FROM record WHERE season=id)''',
        'no standings': '''SELECT id,label FROM season WHERE decision='include'
             AND NOT EXISTS (SELECT 1 FROM standing WHERE season=id)''',
        'incomplete boxes (available/finals)': '''SELECT season,count(distinct line.game),gp
             FROM game JOIN record USING(season) LEFT JOIN line ON line.game=game.id
             GROUP BY season HAVING count(distinct line.game)!=gp''',
        'points mismatch': 'SELECT season,pid FROM skater WHERE g+a!=pts',
        'season skater goals vs team GF': '''SELECT season,sum(g),gf FROM skater
             JOIN record USING(season) GROUP BY season HAVING sum(g)!=gf''',
        'missing or inconsistent shot tracking (games)': '''SELECT season,count(*)
             FROM goalie_line l JOIN game ON game=id WHERE sa<l.ga OR sa!=l.ga+saves
             GROUP BY season''',
        'game points mismatch': 'SELECT game,pid FROM line WHERE g+a!=pts',
        'multiple skater rows': 'SELECT season,pid FROM skater GROUP BY season,pid HAVING count(*)>1',
        'multiple goalie rows': 'SELECT season,pid FROM goalie GROUP BY season,pid HAVING count(*)>1',
        'possible duplicate identity': '''SELECT rtrim(name,'*'),group_concat(id) FROM named_player
             GROUP BY lower(rtrim(name,'*')) HAVING count(*)>1''',
        'unidentified profiles omitted from rankings': '''SELECT count(*) FROM player
             WHERE id NOT IN (SELECT id FROM named_player) HAVING count(*)>0''',
        'standings vs schedule (GP,W,L,T,GF,GA)': '''SELECT season,s.gp,s.w,s.l,s.t,s.gf,s.ga,
             r.gp,r.w,r.l,r.t,r.gf,r.ga FROM standing s JOIN record r USING(season)
             WHERE (s.gp,s.w,s.l,s.t,s.gf,s.ga)!=(r.gp,r.w,r.l,r.t,r.gf,r.ga)''',
        'box goals vs final': '''SELECT game,sum(g),gf FROM line JOIN game ON game=id
             GROUP BY game HAVING sum(g)!=gf''',
        'skater vs complete boxes (GP,G,A,PIM)': '''WITH complete AS (
             SELECT season FROM game JOIN record USING(season) JOIN line ON game=id
             GROUP BY season HAVING count(distinct game)=gp),
             totals AS (SELECT season,pid,count(*) gp,sum(g) g,sum(a) a,sum(pim) pim
                       FROM line JOIN game ON game=id GROUP BY season,pid)
             SELECT season,pid,s.gp,s.g,s.a,s.pim,b.gp,b.g,b.a,b.pim
             FROM skater s FULL JOIN totals b USING(season,pid) WHERE season IN complete
             AND (coalesce(s.gp,0),s.g,s.a,s.pim)!=(coalesce(b.gp,0),b.g,b.a,b.pim)''',
    }
    for reason, sql in checks.items():
        for row in db.execute(sql):
            yield f'{reason}: ' + ' / '.join(map(str, row))


def export(db, excluded, reviews):
    current = db.execute('SELECT id FROM season ORDER BY rowid LIMIT 1').fetchone()[0]
    roster = db.execute('''SELECT pid,name,jersey,role FROM roster JOIN named_player ON pid=id
                           WHERE season=? ORDER BY name''', (current,)).fetchall()
    active = {r['pid'] for r in roster}
    write('roster', 'id name jersey role', roster)
    write('sources', 'key url retrieved_utc', db.execute('SELECT * FROM source'))
    coverage = db.execute('''SELECT *,
        (SELECT count(*) FROM roster WHERE season=id) roster_count,
        (SELECT count(*) FROM skater WHERE season=id) skaters,
        (SELECT count(*) FROM goalie WHERE season=id) goalies,
        (SELECT count(*) FROM standing WHERE season=id) standings,
        (SELECT count(*) FROM game WHERE season=season.id) scheduled,
        (SELECT count(*) FROM game WHERE season=season.id AND gf IS NOT NULL) finals,
        (SELECT count(distinct game) FROM line JOIN game ON game=game.id WHERE game.season=season.id) boxes
        FROM season''')
    periods = coverage.fetchall()
    write('coverage', ' '.join(periods[0].keys()), periods)
    problems = list(issues(db))
    (DATA / 'validation.txt').write_text('\n'.join(problems) + '\n')
    linked = db.execute("SELECT count(*) FROM game WHERE gf IS NOT NULL AND id NOT LIKE 'unlinked:%'").fetchone()[0]
    boxes = sum(p['boxes'] for p in periods)
    lines = ['# Raiders — provisional CMHA team totals', '',
             f'Current roster: {len(active)}. See coverage.csv and validation.txt ({len(problems)} flags).',
             f'Game lines imported for {boxes} of {linked} linked finals. '
             f'{sum(p["finals"] for p in periods) - linked} more results have no box link.',
             'Season tables drive player totals; completed schedule rows drive W-L-T. Missing data is excluded.',
             'See coverage.csv for gaps. Skater scoring is absent from the 2014–16 playoff results.', '']
    for review in reviews:
        params = (review['season'], review['id'])
        excluded = [*excluded, review['id']]
        team = db.execute('''SELECT name,gp,pts FROM skater JOIN player ON pid=id
                            WHERE season=? AND pid=?''', params).fetchone()
        if not team:
            continue
        period = next(p for p in periods if p['id'] == review['season'])
        games, points = db.execute('''SELECT count(*),sum(pts) FROM line JOIN game ON game=id
                                    WHERE season=? AND pid=?''', params).fetchone()
        evidence = (f'Found {games} appearances and {points or 0} points in {period["boxes"]} '
                    'imported boxes.' if period['boxes'] else 'Awaiting game lines.')
        lines += [f'**{period["label"]} review — {team["name"]}:** team table '
                  f'{team["gp"]} GP / {team["pts"]} points. {review["reason"]} '
                  f'{evidence} Alerts paused pending review.', '']
    for scope in ('combined', 'regular', 'playoffs'):
        rows = leaders(db, scope)
        write(scope, 'id name games goals assists points pim goalie_gp wins shutouts', rows)
        upcoming = sorted(watch(rows, active, excluded, scope))
        write('watch-' + scope, 'needed name stat current target id', upcoming)
        totals = db.execute('''SELECT sum(gp),sum(w),sum(l),sum(t),sum(gf),sum(ga)
            FROM record JOIN season ON season.id=record.season WHERE scope=? OR ?='combined' ''',
                            (scope, scope)).fetchone()
        gp, w, l, t, gf, ga = totals
        lines.extend([f'## {scope.title()} — {len(rows)} players', '',
                      f'{gp} finals: {w}-{l}-{t}, {gf} GF, {ga} GA' if gp else 'No finals imported.', '',
                      '### Points leaders', ''])
        for row in rows[:10]:
            lines.append('- {name}: {points} points ({goals} G, {assists} A) in {games} games'.format(**row))
        lines.extend(['', '### Active watch (selected targets within 10)', ''])
        for needed, name, stat, value, target, _ in upcoming:
            lines.append(f'- {name}: {needed} away from {target} {stat} ({value} now)')
        lines.append('')
    (DATA / 'report.md').write_text('\n'.join(lines))
    print(f'{len(active)} active; {len(problems)} checks flagged. See data/report.md')
