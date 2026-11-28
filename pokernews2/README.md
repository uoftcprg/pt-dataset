# PokerNews

A dataset of tournaments on [PokerNews](https://www.pokernews.com/) live reporting. This dataset was last updated on November 27, 2026.

This replaces [pokernews](../pokernews), whose scripts no longer work with the website's new layout. Unlike the old dataset, it includes every starting flight (for example, Days 1a, 1b, 1c, and 1d), not only some of them.

To contribute, please create a pull request or an issue at the accompanying [GitHub repository](https://github.com/uoftcprg/pt-dataset).

Contents:

- Chip counts of 4,235 events (12,819 days).
- Payouts of 4,785 events.

## Instructions

```console
python scrape.py
```

The script walks the website (tours, years, tournaments, events, and days) and saves every page it fetches under `html/`, gzipped and mirroring its URL path. For example, `https://www.pokernews.com/tours/wsop/2024-wsop/event-81-10000-wsop-main-event/day1a/chips.htm` is saved as `html/tours/wsop/2024-wsop/event-81-10000-wsop-main-event/day1a/chips.htm.gz`. Saved pages are read from there on later runs. So, the script can be stopped and rerun at any time. To update the dataset, delete `html/` and rerun.

The script writes:

- `data/events.csv`: one row per event.
- `data/chips.csv`: one row per player per day, from `<day_href>chips.htm`.
- `data/payouts.csv`: one row per paid player, from `<event_href>payouts.htm`.

| Column | Description |
| --- | --- |
| `tour`, `tour_href` | Tour, such as World Series of Poker |
| `year`, `year_href` | Year |
| `tournament`, `tournament_href` | Tournament (series), such as 2024 World Series of Poker |
| `event`, `event_href` | Event, such as Event #81: $10,000 WSOP Main Event World Championship |
| `day`, `day_href` | Day, such as 1a (only in `chips.csv`) |
| `place`, `player`, `player_href`, `country` | Player |
| `progress`, `chips`, `big_blinds` | Change since the previous count, chips, and chips in big blinds (only in `chips.csv`) |
| `currency`, `winning` | Payout (only in `payouts.csv`) |

The data is kept as shown on the website:

- Values are not converted (for example, `1,189,000` and `$8,250,000`).
- Nothing is deduplicated. For example, the schedule of the 2018 PokerStars EPT Barcelona lists 9 events twice, so they appear twice.
- PokerNews edits its player profiles over time, so players and countries can differ slightly from the old dataset. A few players are shown as `[Removed:<id>]`.
- PokerNews removed some tournaments, such as PokerStars SCOOP 2021. These are only in the old dataset.
