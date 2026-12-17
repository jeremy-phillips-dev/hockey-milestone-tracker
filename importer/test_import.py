import sqlite3
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

from . import book, build, parse, report


def html(fragment):
    return BeautifulSoup(fragment, 'html.parser')


def fixture(number, name, goals=1, player=17):
    return html(f'''<h1 class="text-color-primary">{name}</h1><div>Division 3</div>
        <a href="/team/19/stats/?season={number}">Stats</a>
        <table><tr><th># Player GP G A PTS PPGA SH PP PIM</th></tr>
        <tr><td>7</td><td><a href="/player/{player}/home?team=19&amp;season={number}">Test Player</a></td>
        <td>12</td><td>{goals}</td><td>1</td><td>{goals + 1}</td><td>0</td><td>0</td><td>0</td><td>2</td></tr></table>''')


class ImportTest(unittest.TestCase):
    def snapshot(self, goals=2):
        periods = {'3': '2025 / 2026', '2': 'Playoffs 2025', '1': '2003 / 2004'}
        pages = {'stats-3': fixture(3, 'Raiders', goals), 'stats-2': fixture(2, 'Terra Raiders'),
                 'stats-1': fixture(1, 'BDR Angers', 100)}
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        with patch.object(build, 'seasons', return_value=periods), \
             patch.object(build, 'load', side_effect=lambda db, key: pages.get(key)):
            build.populate(db)
        return db

    def test_scopes_exclusion_and_corrected_snapshot(self):
        for goals, expected in [(2, 5), (2, 5), (3, 6)]:
            db = self.snapshot(goals)
            self.assertEqual(report.leaders(db, 'combined')[0]['points'], expected)
            self.assertEqual(report.leaders(db, 'regular')[0]['points'], goals + 1)
            self.assertEqual(report.leaders(db, 'playoffs')[0]['points'], 2)

    def test_alerts_only_for_current_eligible_ids(self):
        rows = report.leaders(self.snapshot(goals=98), 'combined')
        self.assertFalse(list(report.watch(rows, set())))
        self.assertTrue(list(report.watch(rows, {'17'})))
        self.assertFalse(list(report.watch(rows, {'17'}, ['17'])))

    def test_goalie_appearances_not_added_twice(self):
        db = self.snapshot()
        db.execute("INSERT INTO goalie VALUES ('3','17',12,6,5,1,45,1)")
        row = report.leaders(db, 'regular')[0]
        self.assertEqual((row['games'], row['goalie_gp'], row['wins']), (12, 12, 6))

    def test_csv_and_book_count_mixed_roles_per_period(self):
        db = self.snapshot()
        db.executescript('''
            INSERT INTO source(key) VALUES ('stats-3');
            DELETE FROM skater WHERE season='2';
            INSERT INTO goalie VALUES ('2','17',3,2,1,0,7,1);
            INSERT INTO goalie VALUES ('3','17',14,8,5,1,45,2);
        ''')
        scopes = book.book(db)['scopes']
        for scope, expected in [('regular', 14), ('playoffs', 3), ('combined', 17)]:
            row = report.leaders(db, scope)[0]
            self.assertEqual(row['games'], expected)
            self.assertEqual(row['games'], scopes[scope]['totals']['17']['games'])

    def test_postgame_uses_last_final_in_each_scope(self):
        db = self.snapshot()
        db.executescript('''
            INSERT INTO source(key) VALUES ('stats-3');
            INSERT INTO roster(season,pid) VALUES ('3','17');
            INSERT INTO game(season,id,day,opponent,result,gf,ga) VALUES
                ('2','8','2025-04-01','Blades','W',2,1),
                ('3','9','2025-10-01','Wolves','L',1,2);
            INSERT INTO line VALUES ('8','17',1,1,2,0);
        ''')
        scopes = book.book(db)['scopes']
        for scope in ('regular', 'combined'):
            self.assertIn('Wolves', scopes[scope]['reports']['postgame'])
        for mode in ('postgame', 'full'):
            text = scopes['playoffs']['reports'][mode]
            self.assertIn('2025-04-01', text)
            self.assertIn('Blades', text)
            self.assertIn('Test Player reached 1 goal!', text)

    def test_default_entries_remain_auditable_but_are_not_players(self):
        db = self.snapshot()
        db.execute("UPDATE player SET name='Defaulted Game'")
        self.assertEqual(report.leaders(db, 'combined'), [])
        self.assertEqual(db.execute('SELECT count(*) FROM skater').fetchone()[0], 2)

    def test_missing_shots_flagged_and_corrected(self):
        db = self.snapshot()
        db.execute("INSERT INTO game(season,id,gf,ga,result) VALUES ('3','8',2,3,'L')")
        db.execute("INSERT INTO goalie_line VALUES ('8','17',0,3,0,'0:00')")
        self.assertTrue(any('shot tracking' in flag for flag in report.issues(db)))
        db.execute('UPDATE goalie_line SET sa=23, saves=20')
        self.assertFalse(any('shot tracking' in flag for flag in report.issues(db)))

    def test_boxes_do_not_inflate_totals_and_opponents_excluded(self):
        db = self.snapshot()
        box = html('''<table><tr><th># Player G A P PIM</th></tr>
          <tr><td>1</td><td><a href="/player/17/home?team=19">Test</a></td><td>2</td><td>1</td><td>3</td><td>0</td></tr>
          <tr><td>2</td><td><a href="/player/43/home?team=3">Other</a></td><td>4</td><td>1</td><td>5</td><td>0</td></tr></table>''')
        build.import_players(db, box, '3', 'box', '91')
        self.assertEqual(db.execute('SELECT count(*) FROM line').fetchone()[0], 1)
        self.assertEqual(report.leaders(db, 'regular')[0]['points'], 3)

    def test_schedule_year_result_and_preview(self):
        def row(game, result, score, status):
            return f'''<tr><td>2</td><td>Thu, Feb 29</td><td>9 PM</td><td>SL</td><td>HOME</td>
            <td>Other</td><td>{result}</td><td>{score}</td><td><a href="/game/{game}/summary">{status}</a></td></tr>'''
        schedule = html('<table>' + row(1, 'L', '8 - 2', 'Final') + row(2, '', '', 'Preview') + '</table>')
        final, preview = parse.schedule(schedule, '2023 / 2024')
        self.assertEqual(final[1], '2024-02-29')
        self.assertEqual(final[-2:], (2, 8))
        self.assertEqual(preview[-2:], (None, None))
