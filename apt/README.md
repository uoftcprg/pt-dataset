# Asian Poker Tour

A dataset of tournaments on the [Asian Poker Tour](https://www.theasianpokertour.com/) (APT) website. This dataset was last updated on November 28, 2026.

Of the APT, [PokerNews](../pokernews2) has only four events, from 2008 and 2009.

To contribute, please create a pull request or an issue at the accompanying [GitHub repository](https://github.com/uoftcprg/pt-dataset).

Contents:

- Chip counts of 551 events (flights and days).
- Payouts of 2,682 events (flights and days).

## Instructions

```console
python scrape.py
```

The website is built with [SvelteKit](https://svelte.dev/docs/kit), which serves the data of each page at `<page>/__data.json`. The script reads these directly:

- `/series` lists every series.
- `/series/<slug>/events` lists the events of a series. Each flight and day of a tournament is its own event, such as APT Main Event - TWD 30,000,000 GTD - Flight A (60 mins).
- `/series/<slug>/events/<id>/survivors` lists the players who survived an event, with their chip counts.
- `/series/<slug>/events/<id>/results` lists the players who finished in the money.

Every response is saved under `json/`, gzipped and mirroring its URL path. For example, `https://www.theasianpokertour.com/series/apt-taipei-2023/events/6123802d-0746-4bc5-b4be-1a746a99f0c6/survivors/__data.json` is saved as `json/series/apt-taipei-2023/events/6123802d-0746-4bc5-b4be-1a746a99f0c6/survivors/__data.json.gz`. Saved responses are read from there on later runs. So, the script can be stopped and rerun at any time. To update the dataset, delete `json/` and rerun.

The responses are in SvelteKit's flat format ([devalue](https://github.com/sveltejs/devalue)), which the script turns back into ordinary objects.

The script writes:

- `data/events.csv`: one row per event.
- `data/chips.csv`: one row per player per event, from `<event_href>/survivors`.
- `data/payouts.csv`: one row per paid player per event, from `<event_href>/results`.

| Column | Description |
| --- | --- |
| `series`, `series_href` | Series, such as APT Taipei, Taiwan 2023 |
| `number`, `event`, `event_href` | Event number and event, such as 16 and APT Main Event - TWD 30,000,000 GTD - Flight A (60 mins) |
| `start` | Start time (UTC) |
| `game` | Game, such as Texas Hold'em No Limit |
| `buy_in`, `fee`, `currency` | Buy-in, fee, and currency |
| `entries`, `remaining`, `prize_pool` | Entries, players remaining, and prize pool |
| `secondary_payout` | What `bonus` is: Ticket, Bounty, Mystery Bounty, or empty |
| `satellite` | Whether the event is a satellite |
| `phase` | Status, such as Completed or Scheduled |
| `day` | Day, such as 1/A or 2 (only in `chips.csv`) |
| `player`, `country` | Player |
| `table`, `seat`, `chips` | Table, seat, and chips (only in `chips.csv`) |
| `place` | Place (only in `payouts.csv`) |
| `payout`, `bonus`, `bounties`, `amount` | Payout, secondary payout (bounty prizes or tickets won; see `secondary_payout`), bounties won, and total (the payout plus the value of the secondary payout) (only in `payouts.csv`) |

The data is kept as served by the website:

- Values are not converted (for example, `buy_in` is `45000`, and `start` is `2023-05-01T04:00:00.000Z`).
- Nothing is deduplicated. For most tournaments, the website shows the same results on the results page of each of its flights and days, so they appear once per flight and day. (In a few, such as the APT National Cup of APT Taipei, Taiwan 2026, each flight has its own results.) The website's list of events also sometimes repeats some events (this time, 13 events of APT Taipei, Taiwan 2026; which ones changes between visits), so they appear more than once.
- Some events have no results on the website, such as the APT Main Event of APT Taipei, Taiwan 2023. Some results have no player, mostly those of events that had not finished, whose payouts the website shows in advance.
- On a few days, mostly Day 2 of a Main Event (such as that of APT Incheon, South Korea 2025), `remaining` is larger than the number of survivors listed.
- The website also lists side events that are not poker tournaments, such as APT Players Party and golf and pickleball tournaments.
- APT Championship, Taipei 2026 was still running when this dataset was updated, so its last events are incomplete or have not started.

The website has no series before APT Manila, Philippines 2022. The [archive](https://archives.theasianpokertour.com/) of the old website has live reports of 32 Main and Championship events from 2018 to 2022, but it is not included, as its chip counts are tables inside live updates (posts) with no fixed format.
