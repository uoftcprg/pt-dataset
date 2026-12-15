# LivePoker

A dataset of tournaments on [LivePoker](https://live-poker.com/), last updated on December 14, 2026.

- 13,898 events.
- Chip counts for 1,847 events (3,800 days and flights, 242,681 rows).
- Payouts for 10,313 events (292,337 rows).

## Instructions

From this directory, run

```console
python scrape.py
```

The script reads the tournament listings of every venue in the [casino directory](https://live-poker.com/casinos.html). It visits each numbered tournament page up to the highest number listed. This also finds older tournaments missing from the listings, such as [the 2024 Italian Poker Open](https://live-poker.com/tournoi.308.html). If the details tab is empty, the script reads the game and buy-in from the page description. It also fills in missing fields from the casino listing. The numbered pages yielded 725 additional events.

Pages are saved under `html/`. For example, [the 2024 WSOP Main Event](https://live-poker.com/tournoi.1172.html) is saved as `html/tournoi.1172.html.gz`. Rerun the script to resume from the saved pages. To refresh a page, remove its cached file. To update everything, remove `html/` and rerun.

- `data/events.csv` has one row per event, including events with no results.
- `data/chips.csv` has one row per player per day or flight in the Chipcount tab.
- `data/payouts.csv` has one row per place in the Payout tab. LivePoker lists 614 places without player names.

| Column | Description |
| --- | --- |
| `festival`, `festival_href` | Festival and link, if any |
| `casino`, `city` | Venue |
| `event`, `event_href`, `date` | Event name, link and date in the page header or casino listing |
| `game`, `buy_in`, `bounty`, `starting_stack` | Tournament details |
| `entries`, `prize_pool` | Participants and total prize pool |
| `place`, `player`, `player_id`, `country` | Rank, player name, LivePoker ID and country code |
| `day`, `official` | Day or flight and whether LivePoker marks the count as official |
| `chips`, `big_blinds` | Stack in chips and big blinds |
| `amount` | Prize and currency, excluding any conversion shown in parentheses |

The script keeps the site's formatting, including periods as thousands separators (`385.000` chips or `1.375.000 MAD`). It keeps live counts as well as official counts. Live counts can cover only a few players. One chip count lacks a player name and nine lack a big-blind count. In the event details, `en cours` means the value is still pending.

LivePoker repeats the 22 chip counts for Day 2 of [UDSO 550 in Paris](https://live-poker.com/tournoi.11717.html). The CSV keeps both copies. Day totals count each combination of `event_href` and `day` once.

The [Casino d’Hendaye listing](https://live-poker.com/casino.14.html) supplies the details for Poker Room Reveal. The event page returned an empty HTTP 500 response on repeated requests. The script leaves such errors out of the cache so the next run can retry them.
