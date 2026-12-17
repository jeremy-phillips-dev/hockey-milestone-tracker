import re
from datetime import datetime
from urllib.parse import parse_qs, urlsplit


def rows(soup):
    for row in soup.select('tr'):
        cells = [' '.join(td.text.split()) for td in row.select('td')]
        if cells:
            yield row, cells


def players(soup, period):
    for row, cells in rows(soup):
        link = row.find('a', href=re.compile(r'/player/\d+/'))
        if not link:
            continue
        url = urlsplit(link['href'])
        params = parse_qs(url.query)
        if params.get('team') != ['19']:
            continue
        if params.get('season', [period]) != [period]:
            raise ValueError(f'Period mismatch: {url}')
        pid = url.path.split('/')[2]
        header = row.find_parent('table').tr.get_text(' ', strip=True).split()
        yield pid, cells, dict(zip(header, cells))


def schedule(soup, label):
    year = int(re.search(r'20\d\d', label)[0])
    for row, cells in rows(soup):
        link = row.find('a', href=re.compile(r'/game/\d+/'))
        if not link and (len(cells) != 9 or not cells[6] or not cells[7]):
            continue
        game = link['href'].split('/')[2] if link else f'unlinked:{label}:{cells[0]}'
        _, day, clock, rink, side, opponent, result, score, status = cells
        if '/' in label and day.split()[1] in ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'):
            game_year = year + 1
        else:
            game_year = year
        date = datetime.strptime(f'{day} {game_year}', '%a, %b %d %Y')
        gf = ga = None
        if not link and not status:
            status = 'Final (unlinked)'
        if status.lower().startswith('final'):
            high, low = sorted(map(int, re.findall(r'\d+', score)), reverse=True)
            if result not in ('W', 'L', 'T', 'OTL', 'OTW', 'SOL', 'SOW'):
                raise ValueError(f'Unknown result {game}: {result}')
            gf, ga = (low, high) if result.endswith('L') else (high, low)
        yield game, date.date().isoformat(), clock, rink, side, opponent, status, result, gf, ga


def standings(soup, number):
    for row, cells in rows(soup):
        if row.find('a', href=re.compile(fr'/team/19/home/\?season={number}$')):
            header = row.find_parent('table').tr.get_text(' ', strip=True).split()
            # CMHA emits unclosed th tags for numeric data in standings rows.
            yield dict(zip(header, row.stripped_strings))
