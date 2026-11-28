from concurrent.futures import ThreadPoolExecutor
from gzip import compress, decompress
from pathlib import Path
from uuid import uuid4

from bs4 import BeautifulSoup
from requests import Session
from requests.adapters import HTTPAdapter, Retry
from tqdm import tqdm
import pandas as pd

URL = 'https://msptpoker.com'
WORKERS = 4
RETRY = Retry(5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])

session = Session()

session.mount(URL, HTTPAdapter(max_retries=RETRY))


def get(href):
    path = href.replace('?', '/')
    path = Path(f'html{path}{"index.html" if path.endswith("/") else ""}.gz')

    if not path.exists():
        response = session.get(URL + href, allow_redirects=False, timeout=60)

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


def text(element):
    return ' '.join(element.text.split()) if element else ''


def get_links(soup, selector, key):
    links = []

    for element in soup.select(selector):
        link = {key: text(element), f'{key}_href': element['href']}

        links.append(link)

    return links


def get_events(row):
    soup = get(row['listing_href'])
    events = []

    for element in soup.select('.event_schedule'):
        event_id = element.select_one('.event_cnt a')['href'].split('=')[-1]
        event = {
            'venue': text(element.select_one('.schedule_cnt h4')),
            'event': text(element.select_one('.schedule_cnt h6')),
            'event_href': f'/pastevents/Eventdetails.aspx?EventID={event_id}',
        }

        events.append(event)

    return events


def get_details(row):
    soup = get(row['event_href'])
    details = {
        'date': text(soup.select_one('#ctl00_ContentPlaceHolder1_FEventDate')),
        'entrants': text(soup.select_one('.venetian_right h5')),
    }

    return [details]


def get_days(row):
    soup = get(row['event_href'])
    days = []

    for element in soup.select('.days_lst a'):
        day = {'day': text(element), 'day_href': '/Pages/' + element['href']}

        days.append(day)

    return days


def get_chips(row):
    soup = get(row['day_href'])
    chips = []

    for element in soup.select('#chipcounts .count_res:not(.cont_main)'):
        link = element.select_one('.count_name a')
        icon = element.select_one('.count_symbol i')
        arrow = icon['class'][1].removeprefix('fa-caret-') if icon else ''
        chip = {
            'player': text(element.select_one('.count_name strong')),
            'player_href': link['href'] if link else '',
            'chips': text(element.select_one('.count_chip')),
            'progress': text(element.select_one('.count_progress')),
            'arrow': arrow,
            'city': text(element.select_one('.count_city')),
            'state': text(element.select_one('.count_state')),
            'country': text(element.select_one('.count_country')),
        }

        chips.append(chip)

    return chips


def get_payouts(row):
    soup = get(row['event_href'])
    payouts = []

    for element in soup.select('.res_list'):
        link = element.select_one('.name a')
        payout = {
            'place': text(element.select_one('.rank')),
            'player': text(element.select_one('.name')),
            'player_href': link['href'] if link else '',
            'city': text(element.select_one('.city')),
            'state': text(element.select_one('.state')),
            'amount': text(element.select_one('.amount')),
            'points': text(element.select_one('.points')),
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

    return pd.DataFrame(data)


def main():
    Path('data').mkdir(exist_ok=True)

    listings = [{'listing': 'Upcoming Events', 'listing_href': '/'}]
    listings += get_links(get('/'), '#PastEvents .drop_down a', 'listing')
    events = pd.DataFrame(listings)
    events = expand(events, get_events)
    events = expand(events, get_details)

    events.to_csv('data/events.csv')

    days = expand(events, get_days)
    chips = expand(days, get_chips)
    payouts = expand(events, get_payouts)

    chips.to_csv('data/chips.csv')
    payouts.to_csv('data/payouts.csv')


if __name__ == '__main__':
    main()
