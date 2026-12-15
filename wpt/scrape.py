from concurrent.futures import ThreadPoolExecutor
from gzip import compress, decompress
from pathlib import Path
from time import sleep
from uuid import uuid4
from xml.etree import ElementTree

from bs4 import BeautifulSoup
from curl_cffi.requests import Session
from tqdm import tqdm
import pandas as pd

URL = 'https://www.worldpokertour.com'
ARCHIVE = 'https://cms.worldpokertour.com'
WORKERS = 2

session = Session(impersonate='chrome', retry=5)


def tab(href, name):
    """The request WPT makes when you click a tab."""
    props = {'eventSlug': href.split('/')[-1]}
    panel = name.title() + 'TabPanel/index'

    return {
        'component': 'Tabs/Partial',
        'props': {
            'panelComponent': f'Event/TabPanels/{panel}',
            'panelComponentProps': props,
            'id': name,
        },
    }


def download(site, href, params):
    # WPT limits how often we can request a page.
    pause = 0.8 if params or href.startswith('/booster') else 1.75

    for delay in (pause, 15, 30, 60, 120):
        sleep(delay)
        response = session.get(site + href, params=params, timeout=60)

        if response.ok:
            return response.content

        if response.status_code == 500 and href.endswith('/payouts'):
            # Some event pages are broken, but their payout tabs work.
            params = tab(href.removesuffix('/payouts'), 'payouts')
            href = '/partials'

        if response.status_code == 500 and site == ARCHIVE:
            # Some pages fail after WPT has sent the event header.
            body = response.content
            if b'breadcrumbs' in body and b'shortlink' in body:
                return body

        if response.status_code not in (429, 500, 502, 503, 504):
            break

    response.raise_for_status()


def get(href, params=None, site=URL):
    name = href.replace('?', '/').rstrip('/')

    if site == ARCHIVE:
        name = '/cms' + name

    path = Path(f'html{name}.gz')

    if not path.exists():
        body = download(site, '/partials' if params else href, params)
        path.parent.mkdir(parents=True, exist_ok=True)

        temporary = path.with_name(f'{path.name}.{uuid4().hex}')
        temporary.write_bytes(compress(body))
        temporary.replace(path)

    body = decompress(path.read_bytes())

    if href.endswith('.xml'):
        return ElementTree.fromstring(body)

    return BeautifulSoup(body.decode(), 'html.parser')


def get_events():
    index = get('/sitemap.xml')
    events = []

    for link in index.findall('.//{*}loc'):
        href = link.text.removeprefix(URL)

        if href.startswith('/event-sitemap'):
            sitemap = get(href)

            for event in sitemap.findall('.//{*}loc'):
                events.append(event.text.removeprefix(URL).rstrip('/'))

    return events


def get_results(href):
    # WPT's archive has the tour and season for each event.
    archive = get(href + '/', site=ARCHIVE)
    crumbs = archive.select('.breadcrumbs li')
    title = archive.select_one('.mdl-top h1')
    post = archive.select_one('link[rel=shortlink]')['href'].split('=')[-1]
    soup = get(href + '/payouts')
    details = get(href + '/details', tab(href, 'details'))
    facts = {}

    for item in details.select('.facts div'):
        facts[item.dt.text.strip()] = item.dd.text.strip()

    if soup.select_one('.error-fallback'):
        payout_href = (
            f'/booster?action=get_event_tab&data=event_payout&post={post}'
        )
        soup = get(payout_href, site=ARCHIVE)

    event = {
        'season': crumbs[3].text.strip().removeprefix('Season').strip(),
        'tour': crumbs[2].text.strip(),
        'event': title.text.strip() if title else '',
        'event_href': href,
        'date': facts.get('Dates', ''),
        'start': facts.get('Start time', ''),
        'venue': facts.get('Venue', ''),
        'buy_in': facts.get('Buy-In', ''),
        'guarantee': facts.get('Guarantee', ''),
        'entries': facts.get('Entries', ''),
        'prize_pool': facts.get('Prize Pool', ''),
    }

    payouts = []

    for element in soup.select('tr.payout, table.payouts tbody tr'):
        cells = element.find_all('td')
        place = cells[0]
        player, amount, points = cells[-3:]
        link = player.select_one('a.payout__name, strong a')
        payout = {
            'place': place.text.strip(),
            'player': player.text.strip(),
            'player_href': link['href'].strip().rstrip('/') if link else '',
            'amount': amount.text.strip(),
            'points': points.text.strip(),
        }

        payouts.append(event | payout)

    days = []
    chips = soup.select_one('a[data-tab="chip-counts"]')

    if chips or archive.select_one('li[rel=chip_count]'):
        for label in details.select('.day-list b'):
            day = label.text.strip().removeprefix('Day ')
            day_href = (
                f'/booster?action=get_event_tab&data=chip_count&post={post}'
                f'&day={day}'
            )

            days.append(event | {'day': day, 'day_href': day_href})

    return event, payouts, days


def get_chips(row):
    # WPT's archive also has pre-2017 stacks and eliminated players.
    soup = get(row['day_href'], site=ARCHIVE)
    chips = []

    for element in soup.select('tr'):
        _, player, amount, _ = element.find_all('td')
        link = player.find('a')
        chip = {
            'player': player.text.strip(),
            'player_href': link['href'].strip().rstrip('/') if link else '',
            'chips': amount.text.strip(),
            'busted': 'busted' in element.get('class', []),
        }

        chips.append(row | chip)

    return chips


def collect(rows, function):
    with ThreadPoolExecutor(WORKERS) as executor:
        results = executor.map(function, rows)

        yield from tqdm(results, function.__name__, len(rows))


def main():
    Path('data').mkdir(exist_ok=True)
    events = []
    payouts = []
    days = []
    chips = []

    for event, results, flights in collect(get_events(), get_results):
        events.append(event)
        payouts.extend(results)
        days.extend(flights)

    pd.DataFrame(events).to_csv('data/events.csv')
    pd.DataFrame(payouts).to_csv('data/payouts.csv')

    for players in collect(days, get_chips):
        chips.extend(players)

    pd.DataFrame(chips).to_csv('data/chips.csv')


if __name__ == '__main__':
    main()
