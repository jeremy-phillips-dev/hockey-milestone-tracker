from datetime import datetime, timedelta, timezone
import sqlite3
import unittest
from unittest.mock import patch

from .download import download
from .source import BeautifulSoup
from .validate import validate


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.now = datetime.now(timezone.utc)
        self.db.executescript('''
          CREATE TABLE source(key, retrieved_utc);
          CREATE TABLE season(id, decision);
          CREATE TABLE skater(season,pid,pts,g,a,gp);
          CREATE TABLE goalie(season,pid,gp);
          CREATE TABLE line(pts,g,a);
          INSERT INTO season VALUES('99','include');
        ''')
        for kind in ('stats','schedule','roster','standings'):
            self.db.execute('INSERT INTO source VALUES(?,?)', (kind+'-99', self.now.isoformat()))
        self.sample = {
            'periods': [dict(start_year=2013, label='Test', id='99', scope='regular',
                             teamStats={}, standing=dict(gp=0,gf=0,ga=0,w=0,l=0,t=0)) for _ in range(25)],
            'players': {n: dict(active=True) for n in range(6)}, 'eligible': [],
            'scopes': {key: {'team': {}, 'totals': {n: dict(games=0, goals=0, assists=0, points=0,
                        pim=0, wins=0, shutouts=0) for n in range(170)}} for key in ('regular','combined','playoffs')},
            'updated': self.now.isoformat(),
            'games': [dict(id=str(n), gf=2, box=True) for n in range(426)]
        }

    def test_each_played_period_requires_both_roles_except_historical_gaps(self):
        period = self.sample['periods'][0]
        period.update(teamStats={'games': 1, 'ties': 1}, hasStats=True)
        period['standing'].update(gp=1, t=1)
        self.sample['splits'] = {'99': {'s': {'games': 1, 'points': 0}, 'g': {'games': 1}}}
        self.db.execute("INSERT INTO skater VALUES ('99','s',0,0,0,1)")
        with self.assertRaisesRegex(ValueError, 'missing goalie totals'):
            validate(self.db, self.sample)
        self.db.execute("INSERT INTO goalie VALUES ('99','g',1)")
        with self.assertRaisesRegex(ValueError, 'missing goalie totals'):
            validate(self.db, self.sample)
        self.sample['splits']['99']['g']['goalie_gp'] = 1
        validate(self.db, self.sample)
        self.db.execute('DELETE FROM skater')
        with self.assertRaisesRegex(ValueError, 'missing skater totals'):
            validate(self.db, self.sample)
        for sid in ('39', '41', '44'):
            period.update(id=sid, scope='playoffs', hasStats=False)
            validate(self.db, self.sample)

    def test_incomplete_refresh_and_recovery(self):
        self.sample['games'][0]['box'] = False
        with self.assertRaisesRegex(ValueError, 'Missing linked'):
            validate(self.db, self.sample)
        self.sample['games'][0]['box'] = True
        validate(self.db, self.sample)
        with self.assertRaisesRegex(ValueError, 'stale'):
            validate(self.db, self.sample, now=self.now+timedelta(days=2))
        self.sample['players'] = {}
        with self.assertRaisesRegex(ValueError, 'roster'):
            validate(self.db, self.sample)

    @patch('importer.download.Client')
    @patch('importer.download.seasons', return_value={'2':'Playoffs 2026','1':'2025 / 2026'})
    @patch('importer.download.identity', return_value=('Raiders','Division 2'))
    @patch('importer.download.page')
    def test_incremental_download_prioritizes_newest_boxes(self, page, _identity, _seasons, client):
        page.return_value = BeautifulSoup('<table><tr>'+''.join(
            f'<td><a href="/game/{i}/summary">Final</a></td>' for i in range(1,6))+'</tr></table>', 'html.parser')
        download('all', True)
        refreshed = [key for (key, refresh), _ in client.return_value.fetch.call_args_list if refresh]
        self.assertEqual(set(refreshed), {'index','stats-2','roster-2','standings-2','schedule-2',
                                          'box-5','box-4','box-3'})
