# Data Dictionary: `/coins/markets` (CoinGecko)

Fill in the empty columns. The first rows are done as examples. You'll rename columns in Week 2, so record the new name now.

| Source field | Clean name (Week 2) | Type | Nullable? | Example | Description | Keep? |
|---|---|---|---|---|---|---|
| `id` | `coin_id` | string | No | `bitcoin` | CoinGecko's unique coin identifier | ✅ |
| `symbol` | `symbol` | string | No | `btc` | Ticker symbol (convert to upper case) | ✅ |
| `name` | `name` | string | No | `Bitcoin` | Display name | ✅ |
| `current_price` | `price_usd` | float |No | 42829.0 | Latest price of one coin | ✅ |
| `market_cap` | `market_cap_usd` | float |No |861716751676 |Price × circulating supply | ✅ |
| `market_cap_rank` | `market_cap_rank` | int |No |1 | Position by market cap|✅  |
| `total_volume` | `volume_24h_usd` | float |No |44105338425.0 | total value traded in the last 24 hours|✅  |
| `high_24h` | `high_24h_usd` | float | No|43543.0 | Highest price in the last 24 hours|✅  |
| `low_24h` | `low_24h_usd` | float |No |39285.0 | Lowest price in the last 24 hours| ✅ |
| `price_change_percentage_24h` | `pct_change_24h` | float |No |5.60901 |How much the price changed in the last 24 hours, in %. | ✅ |
| `circulating_supply` | `circulating_supply` | float |No | 20119925.0|Number of coins on the market right now |✅  |
| `max_supply` | — | float | Yes| 21000000.0| The most coins that can ever exist. Null means there's no limit|  |
| `roi` | — | object (nested) |Yes | None| Return on investment since the coin's first sale (ICO). A nested dict, mostly null|  |
| `last_updated` | `last_updated` | ISO timestamp |No | 2026-12-06T18:17:54.000Z|When CoinGecko last updated this coin's data, in UTC. | ✅ |
| *(added by us)* `extracted_at` | `extracted_at` | ISO timestamp | No | `2026-12-01T10:00:00Z` | When our pipeline captured the snapshot | ✅ |

**Questions to answer:**
1. What is the **grain** of the data (what does one row represent)?

One row = one coin in one snapshot.

2. Which combination of columns uniquely identifies a row across many snapshots?

id (later coin_id) + extracted_at.

3. Which fields would you drop, and why?


roi: nested and mostly null, and no question needs it \
max_supply: many nulls, and no question needs it \
image: only a link to a logo picture \
all-time high and low, not needed