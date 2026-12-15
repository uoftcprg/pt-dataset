# SoMuchPoker

Tournament data from [SoMuchPoker](https://somuchpoker.com/), last updated on December 14, 2026.

- 13,497 event URLs from 269 series, with 19,923 scheduled days and flights.
- 5,885 chip counts from 1,601 live updates covering 16 events (37 days and flights).
- 207,457 payouts from 8,549 events.

## Instructions

Run this command from this directory with the repository's dependencies installed.

```console
python scrape.py
```

The script reads the [event calendar sitemap](https://somuchpoker.com/sitemap/events-calendar.xml) and the schedule for each series. It saves the pages under `html/`, gzipped and mirroring their URL paths. It saves an empty page for a 404. You can stop and rerun the script at any time. To fetch fresh data, delete the corresponding cached pages or the entire `html/` directory and rerun.

## Files

- `data/schedule.csv` has one row per day or starting flight. Of the 616 series in the sitemap, 269 have event schedules.
- `data/events.csv` has one row per event URL. The script combines days and flights sharing a URL and keeps the first buy-in, the first and last dates, and the last available results. SoMuchPoker sometimes reuses a URL for separate events. For example, several Main Event Satellites at APL Manila 2025 share a URL. The schedule retains all of them.
- `data/payouts.csv` has one row per player listed on `<event_href>/payouts`. The script reads the complete list embedded in the page, including the rows after the first page of the table. It checks all 8,676 events linked from the schedules. Of those, 127 had no payout page. The site leaves 1,748 player names blank and sometimes repeats an unnamed place. Those rows are kept. The other calendar entries include satellites and social events.
- `data/chips.csv` has one row per player per chip count table in `<series_href>/live-updates`. A post may list only the players in a particular hand. A player can appear many times on one day, including with zero chips after elimination. Use `update_href` to find the original post.

Only four series link to live updates in the [current archive](https://somuchpoker.com/live). APT Championship Taipei 2026 serves the same 1,000 updates on the series, event and available day pages. Earlier posts may be missing.

| Column | Description |
| --- | --- |
| `series`, `series_href` | Series name and path on [SoMuchPoker](https://somuchpoker.com/) |
| `number`, `event`, `event_href` | Event number, name and path |
| `start`, `end` | First and last scheduled dates |
| `buy_in`, `currency` | Buy-in and its unit from the calendar, sometimes tickets |
| `linked` | Whether the schedule links to an event page |
| `prize_pool`, `entries`, `itm` | Prize pool, entries and places in the money, as listed in the schedule |
| `player`, `country` | Player name and country or region, when listed |
| `place`, `winning` | Finishing place and the site's US dollar payout |
| `date`, `time`, `flight` | Scheduled date, time and flight |
| `winner`, `first_prize` | Winner and top prize from the schedule |
| `day` | Day or flight named in a live update |
| `published`, `title`, `update_href` | Live update timestamp, title and path |
| `chips`, `big_blinds`, `seat`, `table` | Chip count, big blinds, seat and table, when listed |

The schedule's `itm` can differ from the number of payouts. For example, the [2026 Aussie Millions Teams Event](https://somuchpoker.com/events-calendar/am/2026/aussie-millions-poker-championship-2026/13-teams-event-nlhe-and-plo/payouts) lists eight paid teams and sixteen player payouts. The script keeps both figures as published.
