import unittest
from collections import Counter

from .milestones import RULES, crossings, next_target, rank_changes, reports, team_delta, verified_events
from .book import records


class MilestoneTest(unittest.TestCase):
    def test_unlinked_default_result_is_not_a_shutout(self):
        game = dict(id='unlinked:2015:2', result='W', gf=1, ga=0)
        self.assertEqual(team_delta(game)['wins'], 1)
        self.assertEqual(team_delta(game)['shutouts'], 0)
        game['id'] = '8765'
        self.assertEqual(team_delta(game)['shutouts'], 1)
        game['defaulted'] = True
        self.assertEqual(team_delta(game)['shutouts'], 0)

    def test_exact_threshold_overshoot_and_repeat(self):
        marks = RULES['player']['goals']
        self.assertEqual(next_target(75, marks), 100)
        self.assertEqual(next_target(211, marks), 250)
        self.assertEqual(list(crossings(0, 12, marks)), [])
        self.assertEqual(list(crossings(49, 101, marks)), [100])
        self.assertEqual(list(crossings(10, 10, marks)), [])

    def test_only_reconciled_metrics_get_dates(self):
        totals = Counter(goals=99, games=99, points=99)
        season = Counter(goals=3, games=2, points=3)
        game = dict(day='2025-03-01', id='8')
        lines = [(game, Counter(goals=3, games=1, points=3))]
        events = list(verified_events('7', totals, season, lines, RULES['player']))
        self.assertEqual([e['stat'] for e in events], ['goals', 'points'])
        self.assertEqual(events[0]['target'], 100)
        season['goals'] = 0
        self.assertEqual(len(list(verified_events('7', totals, season, lines, RULES['player']))), 1)

    def test_only_record_changes_trigger_alerts(self):
        game = dict(id='9', day='2025-02-01', box=True)
        season = {'x': Counter(points=2)}
        rows = {'x': [(game, season['x'])]}
        for rank in (3, 5, 10):
            before = {str(i): Counter(points=100-i) for i in range(rank)}
            before['x'] = Counter(points=100-rank)
            self.assertFalse(list(rank_changes(before, season, rows, [game])))
        for points, action in [(99, 'broke the record'), (100, 'took sole possession of the record')]:
            before = {'x': Counter(points=points), 'y': Counter(points=100)}
            self.assertEqual([r['action'] for r in rank_changes(before, season, rows, [game])], [action])

    def test_rank_changes_require_reconciled_totals_and_respect_simultaneous_scoring(self):
        before = {'a': Counter(goals=19), 'b': Counter(goals=20)}
        season = {'a': Counter(goals=2), 'b': Counter(goals=1)}
        game = dict(id='9', day='2025-02-01', box=True)
        rows = {pid: [(game, delta.copy())] for pid, delta in season.items()}
        changes = list(rank_changes(before, season, rows, [game]))
        self.assertEqual([x['action'] for x in changes], ['tied the record'])
        season['b']['goals'] = 3
        self.assertFalse(list(rank_changes(before, season, rows, [game])))

    def test_postgame_is_stable_and_latest_only(self):
        summary = dict(watch=[], events=[
            dict(game='3', id='x', target=50, stat='goals'),
            dict(game='3', id='y', target=25, stat='games'),
            dict(game='2', id='x', target=25, stat='assists')])
        game = dict(id='3', day='2026-01-01', gf=5, ga=3, opponent='Other')
        args = ('regular', summary, {'x': 'Test', 'y': 'Spare'}, {'x'}, game, None)
        result = reports(*args)['postgame']
        self.assertIn('50 goals', result)
        self.assertNotIn('25', result)
        self.assertEqual(result, reports(*args)['postgame'])

    def test_missing_line_breaks_player_streak(self):
        games = [dict(id=i, day=f'2024-02-0{i}', opponent='Blades', gf=4, ga=2,
                      result='W', year=2023) for i in (1, 2, 3)]
        line = {'x': Counter(games=1, goals=1, points=1)}
        result = records(games, {}, {1: line, 2: {}, 3: line})
        self.assertEqual(result['personal']['x']['Point streak'], 1)
        self.assertEqual(result['records']['Winning streak']['value'], 3)
        self.assertEqual(len(result['records']['Single-game goals']['holders']), 2)
