# World Poker Tour

Tournament data from the [World Poker Tour](https://www.worldpokertour.com/) (WPT), last updated on December 14, 2026.

- 965 event URLs, including two untitled listings without results.
- 216,395 chip counts from 574 events across 2,878 days and starting flights.
- 61,380 payout places from 835 events.

## Instructions

Install the [requirements](../requirements.txt) and run the scraper from this directory.

```console
python scrape.py
```

The script uses WPT’s [event sitemap](https://www.worldpokertour.com/event-sitemap.xml) because the season results pages omit some events, especially in 2019–21. It reads the tour and season from [WPT’s archive](https://cms.worldpokertour.com/), and the event details, payouts and list of days from the current site. When the full event page fails, it requests the individual tabs. Three WPTDeepStacks payout tables were available only in the archive.

WPT’s archive still serves chip counts from earlier seasons and includes eliminated players. The script requests the chip table for each day and starting flight. For example, [Day 1A of WPT National Philippines](https://cms.worldpokertour.com/booster?action=get_event_tab&data=chip_count&post=49489&day=1A) has 41 players with chips and 18 eliminated players in the archive. The [current chip counts page](https://www.worldpokertour.com/event/wpt-national-philippines-season-2014-2015/chip-counts/day-1A) has no stacks for this day.

Responses are saved under `html/`, gzipped. Archive pages use the `html/cms/` subdirectory. The cache follows URL paths, replacing `?` with `/` and storing tab responses under their event. The scraper reuses these files on later runs, so you can stop and restart it. To refresh the dataset, remove `html/` and rerun.

## Files

- `data/events.csv` has one row per event URL in the sitemap.
- `data/chips.csv` has one row per player listed in a day’s chip counts.
- `data/payouts.csv` has one row per place in a payout table.

| Column | Description |
| --- | --- |
| `season`, `tour` | Season and tour listed by WPT |
| `event`, `event_href` | Event name and path on `www.worldpokertour.com` |
| `date`, `start`, `venue` | Dates, start time and venue |
| `buy_in`, `guarantee`, `entries`, `prize_pool` | Event details |
| `day`, `day_href` | Day or flight and chip table path on `cms.worldpokertour.com` |
| `player`, `player_href` | Player and profile path, with the trailing slash removed for matching across sites |
| `chips`, `busted` | Chips and whether WPT marked the player as eliminated |
| `place`, `amount`, `points` | Finishing position, payout and WPT Player of the Year points |

## Reading the data

- Dates, chip counts, currencies and amounts are kept as shown. The 2,996 day and flight tabs included 118 empty tables. Live events can change before the day ends.
- WPT sometimes tracks only part of the field. Of the chip rows, 107,496 represent eliminated players with zero chips. The other 108,899 rows cover 2,717 days in 571 events.
- WPT sometimes lists only the winner. Of the payout rows, 6,218 say `TBD` and 105 have a blank player name.
- Some player profiles are missing or have changed. The paths `/player` and `/player/null` can represent many different players. We keep repeated rows, including those for unnamed players.
