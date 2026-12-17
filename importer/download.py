"""Download in priority order; a subsequent run resumes from disk."""
import argparse
import json
import re

from .source import ROOT, Client, page, seasons

RULES = json.loads((ROOT / 'config/franchise.json').read_text())


def identity(soup, number):
    title = soup.select_one('h1.text-color-primary')
    if not title or not soup.select_one(f'a[href="/team/19/stats/?season={number}"]'):
        raise ValueError(f'Unrecognized team page {number}')
    return ' '.join(title.text.split()), title.find_next_sibling().get_text(strip=True)


def download(stage, refresh):
    client = Client()
    client.fetch('index', refresh)
    periods = seasons()
    current = next(iter(periods))
    accepted = []
    for number, label in periods.items():
        key = 'stats-' + number
        client.fetch(key, refresh and number == current)
        name, division = identity(page(key), number)
        print(label, name, division, flush=True)
        if name in RULES['include']:
            accepted.append(number)
    if stage == 'inventory':
        return
    for kind in ('schedule', 'roster', 'standings'):
        for number in accepted:
            client.fetch(kind + '-' + number, refresh and number == current)
    if stage == 'seasons':
        return
    for number in accepted:
        games = page('schedule-' + number).select('td a[href$="/summary"]')
        for link in reversed(games):
            game = re.search(r'/game/(\d+)/summary', link['href'])
            if game:
                client.fetch('box-' + game[1], refresh and number == current)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', choices=['inventory', 'seasons', 'all'], default='all')
    parser.add_argument('--refresh', action='store_true', help='refresh latest period and index')
    args = parser.parse_args()
    download(args.stage, args.refresh)
