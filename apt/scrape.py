from concurrent.futures import ThreadPoolExecutor
from gzip import compress, decompress
from json import loads
from pathlib import Path
from uuid import uuid4

from requests import Session
from requests.adapters import HTTPAdapter, Retry
from tqdm import tqdm
import pandas as pd

URL = 'https://www.theasianpokertour.com'
WORKERS = 4
RETRY = Retry(5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])

session = Session()

session.mount(URL, HTTPAdapter(max_retries=RETRY))


def unflatten(values, index=0):
    if index < 0:  # a special value, such as undefined
        return None

    value = values[index]

    if isinstance(value, dict):
        return {key: unflatten(values, i) for key, i in value.items()}

    if isinstance(value, list):
        return [unflatten(values, i) for i in value]

    return value


def get(href):
    path = Path(f'json{href}/__data.json.gz')

    if not path.exists():
        response = session.get(f'{URL}{href}/__data.json', timeout=60)

        response.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)

        temporary = path.with_name(f'{path.name}.{uuid4().hex}')

        temporary.write_bytes(compress(response.content))
        temporary.replace(path)

    node = loads(decompress(path.read_bytes()))['nodes'][-1]

    return unflatten(node['data']) if node['type'] == 'data' else {}


def get_series():
    data = get('/series')
    series = []

    for datum in data['pastLeagues'] + data['upcomingLeagues']:
        href = f'/series/{datum["slug"]}'

        series.append({'series': datum['name'], 'series_href': href})

    return series


def get_events(row):
    href = row['series_href']
    data = get(href + '/events')
    events = []

    for datum in data['events']:
        event = {
            'number': datum['number'],
            'event': datum['name'],
            'event_href': f'{href}/events/{datum["kholdemId"]}',
            'start': datum['startTimeUTC'],
            'game': datum['gameType'],
            'buy_in': datum['buyin'],
            'fee': datum['fee'],
            'currency': datum['currency'],
            'entries': datum['totalEntries'],
            'remaining': datum['playersRemaining'],
            'prize_pool': datum['prizePool'],
            'secondary_payout': datum['secondaryPayoutType'],
            'satellite': datum['isSatellite'],
            'phase': datum['phase'],
        }

        events.append(event)

    return events


def get_chips(row):
    data = get(row['event_href'] + '/survivors')
    chips = []

    for datum in data.get('survivors', []):
        chip = {
            'day': data['event']['day'],
            'player': datum['name'],
            'country': datum['country'],
            'table': datum['tableIndex'],
            'seat': datum['seatIndex'],
            'chips': datum['chipsCount'],
        }

        chips.append(chip)

    return chips


def get_payouts(row):
    data = get(row['event_href'] + '/results')
    payouts = []

    for datum in data.get('results', []):
        payout = {
            'place': datum['position'],
            'player': datum['name'],
            'country': datum['country'],
            'payout': datum['payoutAmount'],
            'bonus': datum.get('bonus'),  # missing for a few players
            'bounties': datum['bountyCount'],
            'amount': datum['amount'],
        }

        payouts.append(payout)

    return payouts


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

    series = get_series()
    events = pd.DataFrame(series)
    events = expand(events, get_events)

    events.to_csv('data/events.csv')

    chips = expand(events, get_chips)
    payouts = expand(events, get_payouts)

    chips.to_csv('data/chips.csv')
    payouts.to_csv('data/payouts.csv')


if __name__ == '__main__':
    main()
