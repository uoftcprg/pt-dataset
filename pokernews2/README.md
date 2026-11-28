# PokerNews

A dataset of tournaments on [PokerNews](https://www.pokernews.com/) live reporting, from every edition of the website. This dataset was last updated on November 28, 2026.

This replaces [pokernews](../pokernews), whose scripts no longer work with the website's new layout. Unlike the old dataset, it includes every starting flight (for example, Days 1a, 1b, 1c, and 1d), not only some of them, and the regional editions of the website.

To contribute, please create a pull request or an issue at the accompanying [GitHub repository](https://github.com/uoftcprg/pt-dataset).

Contents:

| Edition | Chip counts | Payouts |
| --- | --- | --- |
| [Global](https://www.pokernews.com/) | 4,235 events (12,819 days) | 4,785 events |
| [France](https://fr.pokernews.com/) | 1,803 events (5,842 days) | 1,976 events |
| [España](https://es.pokernews.com/) | 466 events (1,775 days) | 679 events |
| [Portugal](https://pt.pokernews.com/) | 1,960 events (6,144 days) | 2,275 events |
| [Brazil](https://br.pokernews.com/) | 3 events (12 days) | 3 events |

The regional editions mostly repeat the global edition. Of their 13,773 days, 11,411 have the same chip counts as the day at the same URL path on the global edition, and only 921 are not on the global edition at all.

## Instructions

```console
python scrape.py
```

The script walks every edition of the website (tours, years, tournaments, events, and days) and saves every page it fetches under `html/`, gzipped and mirroring its URL. For example, `https://www.pokernews.com/tours/wsop/2024-wsop/event-81-10000-wsop-main-event/day1a/chips.htm` is saved as `html/www.pokernews.com/tours/wsop/2024-wsop/event-81-10000-wsop-main-event/day1a/chips.htm.gz`. Saved pages are read from there on later runs. So, the script can be stopped and rerun at any time. To update the dataset, delete `html/` and rerun.

For each edition (`<site>`, such as `www.pokernews.com`), the script writes:

- `data/<site>/events.csv`: one row per event.
- `data/<site>/chips.csv`: one row per player per day, from `<day_href>chips.htm`.
- `data/<site>/payouts.csv`: one row per paid player, from `<event_href>payouts.htm`.

| Column | Description |
| --- | --- |
| `site` | Edition, such as `www.pokernews.com` (the URL of a page is `https://<site><href>`) |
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
- Names are in the language of the edition. For example, the Main Event of the 2013 WPT Montreal is `Tournoi Principal $3500 + $350 CAD` on the French edition.
- Nothing is deduplicated. For example, the schedule of the 2018 PokerStars EPT Barcelona lists 9 events twice, so they appear twice. The regional editions also repeat the global edition, as described above.
- PokerNews edits its player profiles over time, so players and countries can differ slightly from the old dataset. A few players are shown as `[Removed:<id>]`. When the editions differ for the same day, it is usually because one of them was edited separately, so a player can be spelled differently (for example, with or without accents) or a few players can be missing.
- PokerNews removed some tournaments, such as PokerStars SCOOP 2021. These are only in the old dataset.
