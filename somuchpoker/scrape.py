from concurrent.futures import ThreadPoolExecutor
from gzip import compress, decompress
from json import JSONDecoder, loads
from pathlib import Path
import re
from uuid import uuid4
from xml.etree import ElementTree

from bs4 import BeautifulSoup
from requests import Session
from requests.adapters import HTTPAdapter, Retry
from tqdm import tqdm
import pandas as pd

URL = 'https://somuchpoker.com'
WORKERS = 4
RETRY = Retry(5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])

session = Session()
session.mount(URL, HTTPAdapter(max_retries=RETRY))


def get(href):
    path = Path(f'html{href}.gz')

    if not path.exists():
        response = session.get(URL + href, timeout=60)

        if response.status_code == 404:
            content = b''
        else:
            response.raise_for_status()
            content = response.content

        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(f'{path.name}.{uuid4().hex}')
        temporary.write_bytes(compress(content, compresslevel=3))
        temporary.replace(path)

    return decompress(path.read_bytes()).decode()


def get_series():
    sitemap = ElementTree.fromstring(get('/sitemap/events-calendar.xml'))
    series = []

    for element in sitemap.iterfind('.//{*}loc'):
        href = element.text.removeprefix(URL)

        if href.startswith('/events-calendar/') and href.count('/') == 4:
            series.append({'series_href': href})

    return series


def next_data(html):
    # Next.js splits its data across script tags.
    chunks = html.split('<script>self.__next_f.push([1,')[1:]

    return ''.join(loads(chunk.split('])</script>', 1)[0]) for chunk in chunks)


def read_object(data, start):
    return JSONDecoder().raw_decode(data, data.index(start))[0]


def get_schedule(row):
    html = get(row['series_href'] + '/schedule')
    start = '{"@context":"https://schema.org","@type":"Festival"'
    festival = read_object(html, start)

    if not festival.get('subEvent'):
        return []

    # The page lists each flight twice, in the same order. The calendar
    # has the URLs and buy-ins. The visible schedule adds the results.
    schedule = read_object(next_data(html), '{"snapshotDate":')
    flights = [item for day in schedule['days'] for item in day['events']]
    rows = []

    for item, flight in zip(festival['subEvent'], flights, strict=True):
        href = item['url'].removeprefix(URL)
        result = flight.get('result')

        if not isinstance(result, dict):
            result = {}

        day = {
            'series': festival['name'],
            'number': flight['number'],
            'event': item['name'],
            'event_href': href,
            'date': item['startDate'],
            'time': flight['time'],
            'flight': flight['flight'],
            'buy_in': item['offers']['price'],
            'currency': item['offers'].get('priceCurrency', ''),
            'linked': flight['href'] != '$undefined',
            'prize_pool': flight.get('totalPrizePool'),
            'entries': result.get('entries'),
            'itm': result.get('itm'),
            'winner': result.get('winnerName'),
            'first_prize': result.get('firstPrize'),
        }

        rows.append(day)

    return rows


def get_events(schedule):
    # Combine each event's flights before fetching its payouts.
    return schedule.groupby('event_href', sort=False, as_index=False).agg(
        series_href=('series_href', 'first'),
        series=('series', 'first'),
        number=('number', 'first'),
        event=('event', 'first'),
        start=('date', 'first'),
        end=('date', 'last'),
        buy_in=('buy_in', 'first'),
        currency=('currency', 'first'),
        linked=('linked', 'any'),
        prize_pool=('prize_pool', 'last'),
        entries=('entries', 'last'),
        itm=('itm', 'last'),
    )


def get_payouts(row):
    html = get(row['event_href'] + '/payouts')

    if not html:
        return []

    data = read_object(next_data(html), '{"payouts":[')
    payouts = []

    for item in data['payouts']:
        payout = {
            'place': item['position'],
            'player': item['name'],
            'country': item.get('country', ''),
            'winning': item['prize'].replace('$$', '$'),
        }

        payouts.append(payout)

    return payouts


def get_cells(row):
    return [cell.get_text(' ', strip=True) for cell in row.select('th,td')]


def get_players(html):
    soup = BeautifulSoup(html, 'html.parser')
    players = []

    for table in soup.select('table'):
        rows = table.select('tr')
        names = get_cells(rows[0])
        headers = [name.lower().replace(' ', '') for name in names]

        for row in rows[1:]:
            values = dict(zip(headers, get_cells(row)))
            name = values.get('name') or values.get('player')
            chips = (values.get('chipcount') or values.get('chipcounts')
                     or values.get('chips'))

            if name and chips:
                player = {
                    'player': name,
                    'country': (values.get('country') or
                                values.get('country/region', '')),
                    'chips': chips,
                    'big_blinds': (values.get('bigblinds') or
                                   values.get('bigblind') or
                                   values.get('bb', '')),
                    'seat': values.get('seat', ''),
                    'table': values.get('table', ''),
                }

                players.append(player)

    return players


def get_chips(row):
    href = row['series_href'] + '/live-updates'

    if href not in get(row['series_href'] + '/schedule'):
        return []

    data = next_data(get(href))
    report = read_object(data, '{"festivalHref":')
    events = {event['value']: event['href'] for event in report['events']}

    # Long posts are stored separately, with an ID and a byte count in hex.
    posts = {}
    raw = data.encode()

    for match in re.finditer(rb'([0-9a-f]+):T([0-9a-f]+),', raw):
        start = match.end()
        size = int(match[2], 16)
        posts['$' + match[1].decode()] = raw[start:start + size].decode()

    chips = []

    for update in report['updates']:
        html = posts.get(update['html'], update['html'])

        if '<table' not in html:
            continue

        post = {
            'event_href': events[update['eventId']],
            'day': update['dayName'],
            'date': update['dayDate'],
            'published': update['publishedAt'],
            'title': update['title'],
            'update_href': update['shareUrl'].removeprefix(URL),
        }

        for player in get_players(html):
            chips.append(post | player)

    return chips


def expand(df, function):
    rows = df.to_dict('records')

    with ThreadPoolExecutor(WORKERS) as executor:
        expansions = executor.map(function, rows)
        expansions = tqdm(expansions, function.__name__, len(rows))
        expansions = list(expansions)

    data = []

    for row, expansion in zip(rows, expansions):
        for item in expansion:
            data.append(row | item)

    return pd.DataFrame(data, dtype=object).replace('$undefined', None)


def main():
    Path('data').mkdir(exist_ok=True)

    series = pd.DataFrame(get_series())
    schedule = expand(series, get_schedule)
    schedule.to_csv('data/schedule.csv')

    events = get_events(schedule)
    events.to_csv('data/events.csv')

    chips = expand(series, get_chips)
    chips = events.merge(chips, on=['series_href', 'event_href'])
    chips.to_csv('data/chips.csv')

    payouts = expand(events[events.linked], get_payouts)
    payouts.to_csv('data/payouts.csv')


if __name__ == '__main__':
    main()
