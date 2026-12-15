# LSA Crypto Pipeline

![ETL](https://github.com/viorel232323/Crypto/actions/workflows/etl.yml/badge.svg)

An ETL pipeline that collects the top 100 cryptocurrencies by market cap from the free
CoinGecko API, cleans and validates them with pandas, and loads every snapshot into a
SQLite database. GitHub Actions runs it automatically on a schedule.

## Architecture

```
 ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
 │ CoinGecko API│ -> │  extract.py  │ -> │ transform.py │ -> │   load.py    │ -> │ Streamlit    │
 │  (free, JSON)│    │ raw JSON     │    │ pandas clean │    │ SQLite DB    │    │ dashboard    │
 └──────────────┘    │ data/raw/    │    │ + validate   │    │ data/*.db    │    │ (public URL) │
                     └──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
                              ▲                                                          ▲
                              └──────── GitHub Actions runs pipeline.py on a schedule ───┘
```

## Setup (Windows)

```powershell
git clone https://github.com/viorel232323/Crypto.git
cd Crypto
python -m venv .cryptoenv
.\.cryptoenv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env          # optional: add your free CoinGecko Demo API key
python verify_setup.py               # checks the environment is ready
```

## Run

```powershell
python src/pipeline.py                            # extract a new snapshot and load it
python src/pipeline.py --backfill                 # re-process every raw file (safe to repeat)
python src/pipeline.py --skip-extract --backfill  # reload without calling the API
```

Exit codes: `0` success, `1` unexpected error, `2` data validation failed (nothing loaded).

## Table schema: `crypto_prices`

Grain: one row per coin per snapshot. Primary key: `(coin_id, extracted_at)`.

| Column | Type | Description |
|---|---|---|
| coin_id | TEXT, not null | CoinGecko coin id, e.g. `bitcoin` |
| symbol | TEXT | Ticker in upper case, e.g. `BTC` |
| name | TEXT | Coin name |
| price_usd | REAL, not null | Price in US dollars |
| market_cap_usd | REAL | Market capitalisation in USD |
| market_cap_rank | INTEGER | Rank by market cap (1 = largest) |
| volume_24h_usd | REAL | Traded volume over 24 hours, USD |
| high_24h_usd | REAL | Highest price in the last 24 hours |
| low_24h_usd | REAL | Lowest price in the last 24 hours |
| pct_change_24h | REAL | Price change over 24 hours, % |
| circulating_supply | REAL | Coins in circulation |
| price_range_24h_pct | REAL | `(high − low) / low × 100` |
| volume_to_mcap | REAL | `volume_24h_usd / market_cap_usd` (trading activity) |
| last_updated | TEXT (UTC) | When CoinGecko last updated the price |
| extracted_at | TEXT, not null (UTC) | When our snapshot was taken |

**Idempotent load:** `INSERT OR IGNORE` on the primary key means running the pipeline again
adds 0 new rows for snapshots that are already loaded.

## Data quality

Cleaning rules are in [docs/cleaning_rules.md](docs/cleaning_rules.md). `validate()` stops the
pipeline if any of these fail:
- duplicate `(coin_id, extracted_at)` keys
- prices ≤ 0 or a missing `extracted_at`
- the same `market_cap_rank` twice in one snapshot
- a 24 h high below the 24 h low

and logs a warning for snapshots with fewer than 90 coins, negative volumes, or prices
not refreshed for over 1 hour.

## Data source

Market data from the [CoinGecko API](https://www.coingecko.com/en/api) (free Demo plan).