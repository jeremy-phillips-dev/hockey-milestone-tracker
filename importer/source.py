import fcntl
import re
import time
from pathlib import Path
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
CACHE = DATA / 'cache'
BASE = 'https://cmhahockey.com'
AGENT = 'RaidersRecordBook/1.0'


def path(key):
    if key == 'index':
        return '/team/19/home'
    kind, number = key.split('-')
    if kind == 'box':
        return f'/game/{number}/team-stats'
    if kind == 'standings':
        return f'/standings/?season={number}'
    return f'/team/19/{kind}/?season={number}'


def page(key):
    raw = (CACHE / key).read_bytes()
    try:
        text = raw.decode('utf8')
    except UnicodeDecodeError:
        text = raw.decode('cp1252', 'replace')
    return BeautifulSoup(text, 'html.parser')


def seasons():
    result = {}
    for link in page('index').select('a[href]'):
        match = re.search(r'/team/19/home/\?season=(\d+)', link['href'])
        label = ' '.join(link.stripped_strings).strip()
        if match and re.match(r'(Playoffs|20\d\d\s*/)', label):
            result[match[1]] = label
    if not result:
        raise ValueError('Missing season menu')
    return result


class Client:
    def __init__(self):
        CACHE.mkdir(parents=True, exist_ok=True)
        self.http = requests.Session()
        self.http.headers['User-Agent'] = AGENT
        self.delay = 10
        self.rules = RobotFileParser()
        self.rules.parse(self.request('/robots.txt').text.splitlines())
        self.delay = max(10, self.rules.crawl_delay(AGENT) or 0)

    def request(self, route):
        with (DATA / 'last-request').open('a+') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            lock.seek(0)
            last = float(lock.read() or 0)
            time.sleep(max(0, last + self.delay - time.time()))
            lock.truncate(0)
            lock.write(str(time.time()))
            lock.flush()
            response = self.http.get(BASE + route, timeout=35, allow_redirects=False)
            response.raise_for_status()
            if response.status_code != 200:
                raise ValueError(response.status_code)
            return response

    def fetch(self, key, refresh=False):
        target = CACHE / key
        if target.exists() and not refresh:
            return
        route = path(key)
        if not self.rules.can_fetch(AGENT, BASE + route):
            raise PermissionError(route)
        print('Downloading', key, flush=True)
        for attempt in range(3):
            try:
                response = self.request(route)
                break
            except requests.RequestException as error:
                print(error, flush=True)
                if attempt == 2 or (error.response is not None and error.response.status_code < 500):
                    raise
                time.sleep(20 * (attempt + 1))
        if b'</html>' not in response.content.lower():
            raise ValueError(f'Incomplete page: {key}')
        temp = target.with_suffix('.tmp')
        temp.write_bytes(response.content)
        temp.replace(target)
