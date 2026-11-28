from concurrent.futures import ThreadPoolExecutor
from gzip import compress, decompress
from json import loads
from pathlib import Path
from uuid import uuid4

from bs4 import BeautifulSoup
from requests import Session
from requests.adapters import HTTPAdapter, Retry
from tqdm import tqdm
import pandas as pd

SITES = [
    'www.pokernews.com',  # Global
    'fr.pokernews.com',  # France
    'es.pokernews.com',  # España
    'pt.pokernews.com',  # Portugal
    'br.pokernews.com',  # Brazil
]
WORKERS = 4
RETRY = Retry(5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])

session = Session()

session.mount('https://', HTTPAdapter(max_retries=RETRY))


def get(site, href):
    name = href + 'index.html' if href.endswith('/') else href
    path = Path(f'html/{site}{name}.gz')

    if not path.exists():
        url = f'https://{site}{href}'
        response = session.get(url, allow_redirects=False, timeout=60)

        if response.status_code in (301, 302, 404):
            html = ''
        else:
            response.raise_for_status()

            html = response.text

        path.parent.mkdir(parents=True, exist_ok=True)

        temporary = path.with_name(f'{path.name}.{uuid4().hex}')

        temporary.write_bytes(compress(html.encode()))
        temporary.replace(path)

    return BeautifulSoup(decompress(path.read_bytes()), 'html.parser')


def get_links(soup, selector, key):
    links = []

    for element in soup.select(selector):
        link = {key: element.text.strip(), f'{key}_href': element['href']}

        links.append(link)

    return links


def get_tours(row):
    soup = get(row['site'], '/tours/')

    return get_links(soup, '.tourList > a', 'tour')


def get_years(row):
    soup = get(row['site'], row['tour_href'])
    years = []

    for element in soup.select('#tourYears option'):
        year = {'year': element.text.strip(), 'year_href': element['value']}

        years.append(year)

    return years


def get_tournaments(row):
    soup = get(row['site'], row['year_href'])

    return get_links(soup, '.tourHub__table__tournament a', 'tournament')


def get_events(row):
    site = row['site']
    href = row['tournament_href']
    soup = get(site, href)

    if soup.find('a', href=href + 'schedule.htm'):
        soup = get(site, href + 'schedule.htm')

    return get_links(soup, '.tourHub__table__tournament a', 'event')


def get_days(row):
    href = row['event_href']
    soup = get(row['site'], href + 'chips.htm')
    days = []

    for element in soup.select('.event__nav--days a[href]'):
        day_href = element['href'].removesuffix('chips.htm')

        days.append({'day': element.text.strip(), 'day_href': day_href})

    label = soup.select_one('.event__nav--days .event__nav__label')
    day = label.text.split(maxsplit=1)[1].strip() if label else ''

    days.append({'day': day, 'day_href': href})

    return days


def get_players(site, href):
    soup = get(site, href)
    element = soup.find('script', {'data-chipcountsreact-target': 'jsonData'})
    data = loads(element.text) if element and element.text.strip() else {}
    players = []

    for datum in data.get('players', []):
        player = datum.get('player') or {}
        row = {
            'place': datum.get('place', ''),
            'player': player.get('title', ''),
            'player_href': player.get('url', ''),
            'country': (player.get('country') or {}).get('title', ''),
        }

        if 'chipcounts' in datum:
            row['progress'] = datum['chipcounts'].get('progress', '0')
            row['chips'] = datum['chipcounts']['chips']
            row['big_blinds'] = datum['chipcounts'].get('bigBlinds', '')

        if 'payouts' in datum:
            row['currency'] = data.get('currency', '')
            row['winning'] = datum['payouts']['winning']

        players.append(row)

    return players


def get_chips(row):
    return get_players(row['site'], row['day_href'] + 'chips.htm')


def get_payouts(row):
    return get_players(row['site'], row['event_href'] + 'payouts.htm')


def expand(df, function):
    """Replace each row with the rows that ``function(row)`` returns."""
    rows = df.to_dict('records')

    with ThreadPoolExecutor(WORKERS) as executor:
        expansions = executor.map(function, rows)
        expansions = tqdm(expansions, function.__name__, len(rows))
        expansions = list(expansions)

    data = []

    for row, expansion in zip(rows, expansions):
        for item in expansion:
            data.append(row | item)

    return pd.DataFrame(data)


def main():
    for site in SITES:
        Path(f'data/{site}').mkdir(parents=True, exist_ok=True)

        events = pd.DataFrame({'site': [site]})
        events = expand(events, get_tours)
        events = expand(events, get_years)
        events = expand(events, get_tournaments)
        events = expand(events, get_events)

        events.to_csv(f'data/{site}/events.csv')

        days = expand(events, get_days)
        chips = expand(days, get_chips)
        payouts = expand(events, get_payouts)

        chips.to_csv(f'data/{site}/chips.csv')
        payouts.to_csv(f'data/{site}/payouts.csv')


if __name__ == '__main__':
    main()
