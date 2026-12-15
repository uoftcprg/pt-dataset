from concurrent.futures import ThreadPoolExecutor
from gzip import compress, decompress
from json import loads
from pathlib import Path
from uuid import uuid4
from xml.etree import ElementTree

from curl_cffi.requests import RetryStrategy, Session
from tqdm import tqdm
import pandas as pd

URL = 'https://www.wsop.com'
WORKERS = 4
RETRY = RetryStrategy(count=5, delay=1, backoff='exponential')

session = Session(impersonate='chrome', retry=RETRY, raise_for_status=True)


def get(href):
    name = href.replace('?', '/')
    path = Path(f'raw{name}.gz')

    if not path.exists():
        response = session.get(URL + href, timeout=60)

        path.parent.mkdir(parents=True, exist_ok=True)

        temporary = path.with_name(f'{path.name}.{uuid4().hex}')
        temporary.write_bytes(compress(response.content))
        temporary.replace(path)

    return decompress(path.read_bytes())


def get_series():
    sitemap = ElementTree.fromstring(get('/sitemap/tournaments.xml'))
    series = []

    for link in sitemap.iterfind('.//{*}loc'):
        series.append({'series_href': link.text.removeprefix(URL)})

    return series


def get_events(row):
    href = row['series_href'].rstrip('/')
    data = loads(get('/api' + href))
    info = data['info']
    events = []

    for item in data['events']:
        event = {
            'year': info['startDate'][:4],
            'series': info['title'],
            'venue': info['venueTitle'],
            'location': info['venueLocation'],
            'number': item['numbering'],
            'event': item['title'],
            'event_id': item['id'],
            'event_href': '',
            'start': item['startDateTime'],
            'end': item.get('endDateTime'),
            'buy_in': item['buyIn'],
            'currency': item['currencyCode'],
            'entries': item.get('entries'),
            'itm': item.get('itm'),
            'prize_pool': item.get('prize'),
            'has_story': item.get('hasStory', False),
        }

        if data['hasResults']:
            event['event_href'] = f'/tournaments/result/{item["id"]}/'

        events.append(event)

    return events


def get_payouts(row):
    if not row['event_href']:
        return []

    href = f'/api/tournaments/events/{row["event_id"]}/itms'
    page = 1
    payouts = []

    while True:
        data = loads(get(f'{href}?page={page}&limit=50'))

        for player in data['dataList']:
            payouts.append({
                'place': player['rank'],
                'player': player['displayName'],
                'player_href': player['profileLink'],
                'country': player['playerCountry'],
                'payout': player['prize'],
            })

        if page * 50 >= data['totalCount']:
            return payouts

        page += 1


def get_chips(row):
    data = loads(get(f'/api/tournaments/events/{row["event_id"]}'))
    href = f'/api/stories?eventId={data["event"]["storyEventId"]}'
    page = href
    chips = []

    while True:
        data = loads(get(page))

        for story in data['dataList']:
            table = story['chipStatusTable']

            if not table:
                continue

            blinds = table['flightBlindInfo']

            for player in table['playerChipStatusList']:
                chips.append({
                    'story_id': story['id'],
                    'posted': story['createAt'],
                    'flight': blinds['eventFlightName'],
                    'level': blinds['level'],
                    'small_blind': blinds['smallBlind'],
                    'big_blind': blinds['bigBlind'],
                    'ante': blinds['ante'],
                    'player': player['playerName'],
                    'chips': player['chipCount'],
                    'progress': player['chipDifference'],
                })

        if not data['hasMore']:
            return chips

        last = data['dataList'][-1]['id']
        page = f'{href}&lastId={last}'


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

    return pd.DataFrame(data, dtype=object)


def main():
    Path('data').mkdir(exist_ok=True)

    series = pd.DataFrame(get_series())
    events = expand(series, get_events)

    events.to_csv('data/events.csv')

    payouts = expand(events, get_payouts)

    payouts.to_csv('data/payouts.csv')

    chips = expand(events[events['has_story']], get_chips)

    chips.to_csv('data/chips.csv')


if __name__ == '__main__':
    main()
