from concurrent.futures import ProcessPoolExecutor
from gzip import compress, decompress
from pathlib import Path

from bs4 import BeautifulSoup
from requests import Session
from requests.adapters import HTTPAdapter, Retry
from tqdm import tqdm
import pandas as pd

URL = 'https://live-poker.com'
WORKERS = 4
RETRY = Retry(3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504],
              raise_on_status=False)

session = Session()
session.mount(URL, HTTPAdapter(max_retries=RETRY))


def get(href):
    path = Path(f'html{href}.gz')

    if not path.exists():
        response = session.get(URL + href, timeout=60)

        # Occasionally the site omits every translated label and date.
        if response.ok and b'<html lang="fr"' not in response.content:
            response = session.get(URL + href + '?lang=fr', timeout=60)

        if response.status_code == 500 and not response.content.strip():
            print(f'No details for {href} (empty response, HTTP 500)')
            return None

        response.raise_for_status()

        temporary = path.with_suffix('.tmp')
        temporary.write_bytes(compress(response.content, compresslevel=3))
        temporary.replace(path)

    return BeautifulSoup(decompress(path.read_bytes()).decode(), 'html.parser')


def text(element):
    return ' '.join(element.text.split()) if element else ''


def get_listings(href):
    soup = get(href)
    casino = text(soup.select_one('.app_casino .head .title'))
    city = text(soup.select_one('.app_casino .head .pays'))
    listings = {}

    for item in soup.select('.line.app_show_tournoi'):
        number = int(item['data-id'])
        listings[number] = {
            'casino': casino,
            'city': city,
            'event': text(item.select_one('.nom')),
            'event_href': f'/tournoi.{number}.html',
            'date': text(item.select_one('.dates')),
            'buy_in': text(item.select_one('.buyin')),
        }

    return listings


def get_details(soup, href):
    details = soup.select_one('.list_tournoi_data')
    link = details.select_one('.festival a')
    names = details.select('.names .item')
    values = details.select('.values .item')
    info = {text(name): text(value) for name, value in zip(names, values)}

    # Some casinos publish only a page description and the payouts.
    if not info:
        meta = soup.select_one('meta[property="og:description"]')
        description = meta['content'].removeprefix('Buyin ')
        info['Buy-in'], _, info['Game Type'] = description.partition(' - ')

    return {
        'festival': text(details.select_one('.festival .nom')),
        'festival_href': '/' + link['href'] if link else '',
        'casino': text(details.select_one('.casino .name')),
        'city': text(details.select_one('.casino .pays')),
        'event': text(soup.select_one('.app_tournoi .title')),
        'event_href': href,
        'date': text(soup.select_one('.date_infos .date')),
        'game': info.get('Game Type', ''),
        'buy_in': info.get('Buy-in', ''),
        'bounty': info.get('Bounty', ''),
        'starting_stack': info.get('Jetons de départ', ''),
        'entries': info.get('Participants', ''),
        'prize_pool': info.get('Prize Pool Total', ''),
    }


def get_player(item):
    return {
        'place': text(item.select_one('.order')),
        'player': text(item.select_one('.name')),
        'player_id': item.select_one('.info').get('data-id', ''),
        'country': item['data-pays'].strip(),
    }


def get_chips(soup):
    counts = soup.find(id='chipcounts')

    if not counts:
        return []

    labels = counts.select('option')
    days = counts.select('.days')
    chips = []

    for label, day in zip(labels, days, strict=True):
        for item in day.select('.item'):
            chip = {
                'day': text(label),
                'official': 'type_1' in day['class'],
                'chips': text(item.select_one('.show_chips')),
                'big_blinds': text(item.select_one('.show_bb')),
            }

            chips.append(get_player(item) | chip)

    return chips


def get_payouts(soup):
    payouts = []

    for item in soup.select('#payout .users_registered .item'):
        amount = item.select_one('.montant')
        payout = {'amount': amount.find(string=True).strip()}

        payouts.append(get_player(item) | payout)

    return payouts


def get_event(number):
    href = f'/tournoi.{number}.html'
    soup = get(href)

    if not soup or not soup.select_one('.app_tournoi'):
        return None  # Some numbers have no tournament.

    return get_details(soup, href), get_chips(soup), get_payouts(soup)


def main():
    Path('html').mkdir(exist_ok=True)
    Path('data').mkdir(exist_ok=True)

    links = get('/casinos.html').select('.line[onclick]')
    casinos = [link['onclick'].split('"')[1] for link in links]
    listings = {}
    events = []
    chips = []
    payouts = []

    with ProcessPoolExecutor(WORKERS) as executor:
        pages = executor.map(get_listings, casinos)

        for page in tqdm(pages, 'get_listings', len(casinos)):
            listings.update(page)

        # Some older events have disappeared from the casino listings.
        numbers = range(1, max(listings) + 1)
        pages = executor.map(get_event, numbers)
        pages = tqdm(pages, 'get_event', len(numbers))

        for number, page in enumerate(pages, 1):
            listing = listings.get(number, {})

            if not page:
                if listing:
                    events.append(listing)
                continue

            event, stacks, prizes = page

            for key, value in listing.items():
                if not event[key]:
                    event[key] = value

            events.append(event)
            chips.extend(event | row for row in stacks)
            payouts.extend(event | row for row in prizes)

    pd.DataFrame(events).to_csv('data/events.csv')
    pd.DataFrame(chips).to_csv('data/chips.csv')
    pd.DataFrame(payouts).to_csv('data/payouts.csv')


if __name__ == '__main__':
    main()
