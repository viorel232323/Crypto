# Cleaning rules: CoinGecko top-100 market snapshots

Based on profiling 8 raw snapshots (800 rows, 28 columns) 


## 1. Keep only the columns we need, renamed to snake_case with units
| Raw column | Clean column | Type |
|---|---|---|
| id | coin_id | text |
| symbol | symbol | text |
| name | name | text |
| current_price | price_usd | float |
| market_cap | market_cap_usd | float |
| market_cap_rank | market_cap_rank | integer |
| total_volume | volume_24h_usd | float |
| high_24h | high_24h_usd | float |
| low_24h | low_24h_usd | float |
| price_change_percentage_24h | pct_change_24h | float |
| circulating_supply | circulating_supply | float |
| max_supply | max_supply | float (null allowed) |
| last_updated | last_updated | datetime (UTC) |
| extracted_at | extracted_at | datetime (UTC) |

Dropped: `roi` (91% empty and a nested dict), `image`, and the `ath`/`atl` columns
(not needed for the dashboard).

## 2. Text
- `symbol`: trimmed and upper case (`btc` becomes `BTC`), so the format is consistent.
- `name`: trimmed.

## 3. Numbers
- Convert every numeric column with `pd.to_numeric(errors="coerce")`: a bad value becomes
  null instead of crashing the pipeline.
- `market_cap_rank` becomes a whole-number type (`Int64`, which allows nulls).

## 4. Timestamps
- `last_updated` and `extracted_at` arrive as **text**. Parse both with
  `pd.to_datetime(..., utc=True)`, so every time is in UTC.

## 5. Drop rows that can't be used
- Drop rows with no `coin_id`, `price_usd` or `extracted_at`.
- Drop rows where `price_usd <= 0`. None were found in the profile (0 rows), but a
  future snapshot could contain one.
- `max_supply` null is **kept**: it means the coin has no supply limit

## 6. Remove duplicates
- The natural key is `(coin_id, extracted_at)`: one row per coin per snapshot.
- Keep the first row of any duplicate. The profile found 0 duplicates.

## 7. Derived columns
- `price_range_24h_pct = (high_24h_usd - low_24h_usd) / low_24h_usd * 100`
- `volume_to_mcap = volume_24h_usd / market_cap_usd`
- If the bottom of the division is 0 or missing, the result is null, not an error.

## Profiling findings these rules are based on
| Question | Finding |
|---|---|
| Null counts | Only `roi` (728, 91%) and `max_supply` (400, 50%) have nulls |
| Prices <= 0, negative volumes | 0 and 0 |
| Coins per snapshot | Always 100 across all 8 snapshots |
| `last_updated` dtype | Text (`str`), so it must be parsed |
| Rank churn | None yet: the same 100 coins in all 8 snapshots 