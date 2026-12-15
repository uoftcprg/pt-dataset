# World Series of Poker

Tournament schedules, results and chip counts from [WSOP.com](https://www.wsop.com/), collected on December 14, 2026. The [old WSOP dataset](../wsop.com) is still available, including its day-by-day chip counts.

- 10,571 events and scheduled flights across 680 series.
- 28,635 chip counts from 10,371 distinct reports across 153 events.
- 742,864 results from 10,101 events, including the players' payouts.

## Instructions

Install the dependencies from [requirements.txt](../requirements.txt). In this directory, run

```console
python scrape.py
```

The [tournament sitemap](https://www.wsop.com/sitemap/tournaments.xml) lists 683 series. It includes WSOP Asia Pacific in 2013 and 2014 and WSOP China in 2017, which are missing from the year-by-year archive. Three series have empty schedules.

The script reads the same JSON as the website. It saves each response under `raw/`, gzipped and with `?` replaced by `/`. For example, the first page of the [2026 Main Event results](https://www.wsop.com/tournaments/result/619/) is saved as `raw/api/tournaments/events/619/itms/page=1&limit=50.gz`. Rerun the script to resume a download or rebuild the CSVs from the saved responses. To fetch a fresh copy, move or delete `raw/` and rerun.

## Files

| File | One row per |
| --- | --- |
| `data/events.csv` | Event or scheduled flight on a series page |
| `data/payouts.csv` | Finisher in the Final Result table, including all pages of up to 50 players |
| `data/chips.csv` | Player in a chip-count table in the Stories tab |

Each player row includes its event details. Join the files on `event_id`. Add `https://www.wsop.com` to a path ending in `_href` to visit the page.

| Columns | Meaning |
| --- | --- |
| `year`, `series`, `series_href`, `venue`, `location` | Series start year, name, page and venue |
| `number`, `event`, `event_id`, `event_href` | Event number, title, WSOP identifier and results page, if available |
| `start`, `end` | Local times as listed on the schedule |
| `buy_in`, `currency`, `entries`, `itm`, `prize_pool` | Buy-in, currency, entries, players in the money and total prize pool |
| `has_story` | Whether WSOP links to a story feed for the event |
| `place`, `player`, `player_href`, `country`, `payout` | Finish, displayed name, profile, country code and prize |
| `story_id`, `posted`, `flight` | Report identifier, publication time and flight name from the report |
| `level`, `small_blind`, `big_blind`, `ante` | Level and stakes when the chips were reported |
| `player`, `chips`, `progress` | Player, chip count and change since the previous count |

## Reading the data

- The 10,571 event rows include 470 schedule entries without results. Some are upcoming flights. The remaining 10,101 have a results page. Places can be tied or skipped, and WSOP lists some players under screen names or as `Unknown Player`.
- The redesigned website publishes chip counts in live reports. A report often covers just the players involved in a hand. A player can appear many times in a day, and these rows do not represent the whole field at the end of a day.
- WSOP links 799 of the reports with chip counts to more than one event. For example, some 2026 event pages show 2025 reports. These associations are preserved. Check `posted` and `flight` before joining chip counts to payouts, and use `story_id` to recognize repeated reports.
