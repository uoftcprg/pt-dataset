# Mid-States Poker Tour

A dataset of tournaments on the [Mid-States Poker Tour](https://msptpoker.com/) (MSPT) website. This dataset was last updated on November 28, 2026.

PokerNews does not report these events (it only lists them in its calendar), so they are not in [pokernews2](../pokernews2).

To contribute, please create a pull request or an issue at the accompanying [GitHub repository](https://github.com/uoftcprg/pt-dataset).

Contents:

- Chip counts of 222 events (823 days).
- Payouts of 429 events.

## Instructions

```console
python scrape.py
```

The script walks the website (lists of events, events, and days) and saves every page it fetches under `html/`, gzipped and mirroring its URL, with `?` replaced by `/`. For example, `https://msptpoker.com/Pages/LiveReport.aspx?EventID=665&dayID=878` is saved as `html/Pages/LiveReport.aspx/EventID=665&dayID=878.gz`. Saved pages are read from there on later runs. So, the script can be stopped and rerun at any time. To update the dataset, delete `html/` and rerun.

Events and days are taken from the website's own lists, not found by trying numeric IDs:

1. The home page (`/`) lists the upcoming events, and its "Past Events" menu links to the lists of past events: Main Events (`/pastevents/`), Major Events (`/pastevents/?evtype=1&ism=1`), Regional Events (`/pastevents/?evtype=3`), and Senior Events (`/pastevents/?evtype=4`).
2. Each past event links to its event page, `/pastevents/Eventdetails.aspx?EventID=<event>`, which has its date, entrants, days, and results. An upcoming event only links to its schedule, `/showpdf.ashx?eventID=<event>`, but its event page has the same ID.
3. Each day on the event page links to its live report, `/Pages/LiveReport.aspx?EventID=<event>&dayID=<day>`, whose chip counts tab has the latest chip counts of the day. The live reports also post the counts of some levels, which are not scraped.

The script writes:

- `data/events.csv`: one row per listed event.
- `data/chips.csv`: one row per player per day, from the chip counts of the day's live report.
- `data/payouts.csv`: one row per paid player, from the results on the event page.

| Column | Description |
| --- | --- |
| `listing`, `listing_href` | List of events, such as Main Events |
| `venue` | Venue and its location, such as Grand Falls Casino – Larchwood, Iowa |
| `event`, `event_href` | Event, such as Main Event 330 - MSPT Festival – $200,000 Guarantee |
| `date` | Date, such as October 28 - November 1, 2026 |
| `entrants` | Type and entrants of the event, such as Main Event: 254 Entrants |
| `day`, `day_href` | Day, such as 1A (only in `chips.csv`) |
| `place`, `player`, `player_href`, `city`, `state`, `country` | Player (`place` only in `payouts.csv`, and `country` only in `chips.csv`) |
| `chips`, `progress`, `arrow` | Chips, change since the previous count, and the arrow next to the change (only in `chips.csv`) |
| `amount`, `points` | Payout and MSPT points (only in `payouts.csv`) |

The data is kept as shown on the website:

- Values are not converted (for example, `476,000` and `$85,871`).
- Whether `progress` is a gain or a loss is only shown by its arrow: `up` (gain), `down` (loss), `left` (no change), or `right` (busted).
- Chip counts include busted players, with `0` chips and a `progress` of `Busted`. These are 45,957 of the 70,392 rows.
- Nothing is deduplicated. For example, the 8 Major Events are also in the Main Events, so they appear twice.
- Chip counts start in 2016, and there are none in 2021 and 2022. So, older events only have payouts. 8 days have no chip counts.
- The upcoming events have no chip counts or payouts yet, except for Day 1A of the event in progress (November 2026). Its `event` ends with `Live Updates`, the text of the link to its live report.
