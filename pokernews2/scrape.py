"""Scrape chip counts and payouts from PokerNews live reporting.

Every fetched page is saved (gzipped) under html/, mirroring its URL path,
and is read from there on later runs. So, the script can be stopped and
rerun at any time. Delete html/ to fetch everything again.
"""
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

URL = 'https://www.pokernews.com'
WORKERS = 4
RETRY = Retry(5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])

session = Session()

session.mount(URL, HTTPAdapter(max_retries=RETRY))


def get(href):
    path = Path(f'html{href}{"index.html" if href.endswith("/") else ""}.gz')

    if not path.exists():
        response = session.get(URL + href, allow_redirects=False, timeout=60)

        if response.status_code in (301, 302, 404):  # no such page
            html = ''
        else:
            response.raise_for_status()

            html = response.text

        path.parent.mkdir(parents=True, exist_ok=True)

        # Write to a temporary file first, so that a half-written file is
        # never read (by another thread or after an interrupted run).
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


def get_years(row):
    soup = get(row['tour_href'])
    years = []

    for element in soup.select('#tourYears option'):
        year = {'year': element.text.strip(), 'year_href': element['value']}

        years.append(year)

    return years


def get_tournaments(row):
    soup = get(row['year_href'])

    return get_links(soup, '.tourHub__table__tournament a', 'tournament')


def get_events(row):
    href = row['tournament_href']
    soup = get(href)

    if soup.find('a', href=href + 'schedule.htm'):
        soup = get(href + 'schedule.htm')

    return get_links(soup, '.tourHub__table__tournament a', 'event')


def get_days(row):
    href = row['event_href']
    soup = get(href + 'chips.htm')
    days = []

    for element in soup.select('.event__nav--days a[href]'):
        day_href = element['href'].removesuffix('chips.htm')

        days.append({'day': element.text.strip(), 'day_href': day_href})

    # The last day is the one shown on the event's own chip count page.
    label = soup.select_one('.event__nav--days .event__nav__label')
    day = label.text.removeprefix('Day:').strip() if label else ''

    days.append({'day': day, 'day_href': href})

    return days


def get_players(href):
    soup = get(href)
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
    return get_players(row['day_href'] + 'chips.htm')


def get_payouts(row):
    return get_players(row['event_href'] + 'payouts.htm')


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
    Path('data').mkdir(exist_ok=True)

    tours = get_links(get('/tours/'), '.tourList > a', 'tour')
    events = pd.DataFrame(tours)
    events = expand(events, get_years)
    events = expand(events, get_tournaments)
    events = expand(events, get_events)

    events.to_csv('data/events.csv')

    days = expand(events, get_days)
    chips = expand(days, get_chips)
    payouts = expand(events, get_payouts)

    chips.to_csv('data/chips.csv')
    payouts.to_csv('data/payouts.csv')


if __name__ == '__main__':
    main()
