"""Deterministic Raiders milestones from season totals and reconciled game lines."""
import json
from collections import Counter, defaultdict

from .source import ROOT

RULES = json.loads((ROOT / 'config/milestones.json').read_text())
NAMES = {'pim': 'penalty minutes', 'goalie_gp': 'goalie games', 'hats': 'recorded hat tricks'}
SCOPES = {'combined': 'Combined', 'regular': 'Regular season', 'playoffs': 'Playoffs'}


def next_target(value, marks):
    for mark in marks:
        if value < mark:
            return mark
    step = marks[-1] - marks[-2]
    return value + step - (value - marks[-1]) % step


def crossings(previous, value, marks):
    while (mark := next_target(previous, marks)) <= value:
        yield mark
        previous = mark


def targets(pid, totals, rules):
    for stat, marks in rules.items():
        value = totals.get(stat, 0)
        if stat in ('wins', 'goalie_gp', 'shutouts') and pid != 'team' and not totals['goalie_gp']:
            continue
        if (stat == 'games' and totals.get('goalie_gp') == value and value
                and next_target(value, marks) == next_target(value, rules['goalie_gp'])):
            continue
        target = next_target(value, marks)
        need = target - value
        appearances = totals.get('goalie_gp') if stat in ('wins', 'shutouts', 'goalie_gp') else None
        games = appearances or totals['games']
        pace = value / games if games and value else 0
        if stat in ('games', 'goalie_gp'):
            pace = 1
        eta = need / pace if pace and stat != 'seasons' else None
        priority = ('Imminent' if eta and eta <= 1.5 else 'Approaching' if eta and eta <= 5
                    else 'On the radar' if value and (need <= 5 or eta and eta <= 12) else 'Tracking')
        yield dict(id=pid, stat=stat, value=value, target=target, need=need,
                   priority=priority, eta=round(eta, 1) if eta else None)


def chases(totals, eligible):
    for stat in ('goals', 'assists', 'points', 'games', 'wins', 'shutouts'):
        values = sorted((x[stat] for x in totals.values() if x[stat]), reverse=True)
        for pid in sorted(eligible):
            value = totals[pid][stat]
            if not value:
                continue
            seen = set()
            for rank in (1, 3, 5, 10):
                if rank > len(values):
                    continue
                threshold = values[rank - 1]
                if threshold in seen or threshold < value:
                    continue
                seen.add(threshold)
                if threshold == value and (rank != 1 or values.count(value) == 1):
                    continue
                goal = threshold + (threshold == value)
                action = ('break the record' if threshold == value else 'tie the record' if rank == 1
                          else f'enter the top {rank}')
                if goal - value <= 10:
                    yield dict(id=pid, stat=stat, value=value, target=goal, need=goal-value, action=action)


def team_delta(game):
    # CMHA also lists administrative 1–0 and 0–0 results without a box.
    shutout = game['ga'] == 0 and not game.get('defaulted') and not str(game['id']).startswith('unlinked:')
    return Counter(games=1, goals=game['gf'], wins=int(game['result'].endswith('W')),
                   losses=int(game['result'].endswith('L')), ties=int(game['result'] == 'T'),
                   against=game['ga'], shutouts=int(shutout))


def milestones(pid, stat, previous, delta, marks, game):
    for target in crossings(previous, previous + delta, marks):
        yield dict(id=pid, stat=stat, target=target, game=game['id'], day=game['day'])


def verified_events(pid, before, season, lines, rules):
    # Date a crossing only if that stat reconciles to the season table. Other
    # seasons can be incomplete: never extrapolate a date from scoring pace.
    for stat, marks in rules.items():
        if stat == 'seasons' or not season[stat]:
            continue
        if sum(delta[stat] for _, delta in lines) != season[stat]:
            continue
        value = before[stat]
        for game, delta in lines:
            yield from milestones(pid, stat, value, delta[stat], marks, game)
            value += delta[stat]


def rank_changes(before, season, appearances, finals):
    """Apply the full game together; never rank the first scorer midgame."""
    if not finals or any(not game['box'] for game in finals):
        return
    for stat in ('games', 'points', 'goals', 'assists', 'wins', 'shutouts'):
        if any(sum(delta[stat] for _, delta in appearances.get(pid, [])) != season.get(pid, Counter())[stat]
               for pid in season.keys() | appearances.keys()):
            continue
        by_game = defaultdict(Counter)
        for pid, rows in appearances.items():
            for game, delta in rows:
                if delta[stat]:
                    by_game[game['id']][pid] += delta[stat]
        scores = Counter({pid: row[stat] for pid, row in before.items() if row[stat]})
        for game in finals:
            updates = by_game[game['id']]
            prior = scores.copy()
            scores.update(updates)
            old_high = max(prior.values(), default=0)
            high = max(scores.values(), default=0)
            for pid in sorted(updates):
                previous = 1 + sum(value > prior[pid] for value in prior.values())
                rank = 1 + sum(value > scores[pid] for value in scores.values())
                action = None
                if rank == 1 and old_high and previous > 1:
                    action = 'tied the record' if list(scores.values()).count(high) > 1 else 'broke the record'
                elif rank == 1 and list(prior.values()).count(old_high) > 1 and list(scores.values()).count(high) == 1:
                    action = 'took sole possession of the record'
                else:
                    for tier in (3, 5, 10):
                        if rank <= tier < previous:
                            action = f'entered the top {tier}'
                            break
                if action:
                    yield dict(id=pid, stat=stat, action=action, target=scores[pid],
                               day=game['day'], game=game['id'])


def summarize(periods, games, splits, lines, eligible, scope):
    rules = RULES['playoffs' if scope == 'playoffs' else 'player']
    team_rules = RULES['playoff_team' if scope == 'playoffs' else 'team']
    totals = defaultdict(Counter)
    years = defaultdict(set)
    events, finals, movements = [], [], []
    team = Counter()
    for period in periods:
        if scope != 'combined' and period['scope'] != scope:
            continue
        sid, year = period['id'], period['start_year']
        movements.extend(rank_changes(totals, splits[sid], lines[sid],
                                      [g for g in games[sid] if g['gf'] is not None]))
        for game in games[sid]:
            if game['gf'] is None:
                continue
            finals.append(game)
            change = team_delta(game)
            change['seasons'] = int(year not in years['team'])
            years['team'].add(year)
            for stat, marks in team_rules.items():
                events.extend(milestones('team', stat, team[stat], change[stat], marks, game))
            team.update(change)
        for pid, season in splits[sid].items():
            if not season['games']:
                continue
            appearances = lines[sid][pid]
            events.extend(verified_events(pid, totals[pid], season, appearances, rules))
            if year not in years[pid] and len(appearances) == season['games']:
                events.extend(milestones(pid, 'seasons', len(years[pid]), 1, rules['seasons'], appearances[0][0]))
            years[pid].add(year)
            totals[pid].update(season)
            totals[pid]['seasons'] = len(years[pid])
    for pid in sorted(eligible):
        totals.setdefault(pid, Counter())
    watch = list(targets('team', team, team_rules))
    for pid, row in totals.items():
        for stat in rules:
            row.setdefault(stat, 0)
        if pid in eligible:
            watch.extend(targets(pid, row, rules))
    watch.sort(key=lambda x: (x['eta'] or 99999, x['need'], -x['target'], x['id'], x['stat']))
    races = sorted(chases(totals, eligible), key=lambda x: (x['need'], -x['target']))
    events.sort(key=lambda x: (x['day'], x['game'], x['target']), reverse=True)
    return dict(team=team, totals=totals, watch=watch, chases=races, events=events, movements=movements[::-1],
                latest=finals[-1]['id'] if finals else None)


def reports(scope, summary, names, eligible, latest, upcoming):
    title = f"🏒 RAIDERS · {SCOPES[scope]}"
    pre, post = [], []
    if upcoming:
        pre.append(f"Next: {upcoming['opponent']} · {upcoming['day']} · {upcoming['clock']} Calgary")
    pre.append('MILESTONE WATCH')
    for item in summary['watch']:
        if item['priority'] == 'Tracking' or len(pre) >= 8:
            continue
        stat = NAMES.get(item['stat'], item['stat'])
        pre.append(f"• {names[item['id']]} — {item['need']} away from {item['target']} {stat}")
    if pre[-1] == 'MILESTONE WATCH':
        pre.append('No close targets in this scope.')
    for race in summary['chases'][:3]:
        unit = race['stat'].removesuffix('s') if race['need'] == 1 else race['stat']
        pre.append(f"• {names[race['id']]} — {race['need']} more {unit} to {race['action']}")
    if latest:
        post.append(f"{latest['day']} · Raiders {latest['gf']}–{latest['ga']} {latest['opponent']}")
        for item in summary['events']:
            if item['game'] == latest['id'] and item['id'] in eligible | {'team'}:
                unit = NAMES.get(item['stat'], item['stat'])
                if item['target'] == 1:
                    unit = unit.removesuffix('s')
                post.append(f"• {names[item['id']]} reached {item['target']} {unit}!")
        for item in summary.get('movements', []):
            if item['game'] == latest['id'] and item['id'] in eligible:
                post.append(f"• {names[item['id']]} {item['action']} for {item['stat']} ({item['target']})")
    if len(post) <= 1:
        post.append('No verified milestones for the latest game in this scope.')
    return {key: '\n'.join([title, '', *body]) for key, body in
            [('pregame', pre), ('postgame', post), ('full', pre + [''] + post)]}
