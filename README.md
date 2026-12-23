# LSA Crypto Market Pipeline

![ETL](https://github.com/viorel232323/Crypto/actions/workflows/etl.yml/badge.svg)
[![Dashboard](https://img.shields.io/badge/Streamlit-live%20dashboard-FF4B4B?logo=streamlit)](https://lsa-crypto-viorel.streamlit.app/)

**Live dashboard:** https://lsa-crypto-viorel.streamlit.app/

## The problem

Crypto prices change every minute, but an exchange screen only shows *now*. To answer questions
like *"How concentrated is the market?"*, *"Which coins are the riskiest?"* or *"Are stablecoins
really stable?"*, you need **history**: the same data, collected the same way, over time.

This project is an automated ETL pipeline that collects the **top 100 cryptocurrencies** by
market cap from the free CoinGecko API every 3 hours, cleans and validates them, keeps every
snapshot in SQLite, and serves the results in a public Streamlit dashboard. It runs end to end
in the cloud for free, with no manual steps.

**Who would use it:** analysts and investors who want a clean history of the crypto market,
and anyone learning how a production-style data pipeline fits together.

## Architecture

```
 ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
 │ CoinGecko API│ -> │  extract.py  │ -> │ transform.py │ -> │   load.py    │ -> │ Streamlit    │
 │  (free, JSON)│    │ raw JSON     │    │ pandas clean │    │ SQLite DB    │    │ dashboard    │
 └──────────────┘    │ data/raw/    │    │ + validate   │    │ data/*.db    │    │ (public URL) │
                     └──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
                              ▲                                                          ▲
                              └──── GitHub Actions runs pipeline.py every 3 hours ───────┘
                                    and commits the new database, so the dashboard redeploys
```

## Tech stack

| Layer | Tool | Why |
|---|---|---|
| Source | CoinGecko API (free Demo plan) | Free, no credit card, top-100 market data in one call |
| Language | Python 3.11+ | One language for extract, transform, analysis and dashboard |
| HTTP | `requests` | Simple API calls, with retries on HTTP 429 (rate limit) |
| Transform | `pandas` | Cleaning, type conversion, derived columns, validation |
| Storage | SQLite (`data/crypto.db`) | A single file: no server, easy to commit for the dashboard |
| Analysis | SQL window functions + pandas | Trends, movers, dominance, volatility |
| Dashboard | Streamlit + Plotly | Interactive charts in pure Python, free hosting |
| Automation | GitHub Actions (cron) | Free scheduled runs for public repos |
| Secrets | `python-dotenv` + GitHub Secrets | The API key never goes into the code or Git |

## Dashboard

![Market overview](docs/screenshots/overview.png)
![Coin detail](docs/screenshots/coin_detail.png)

Tabs: **Market overview**, **Price trends**, **Movers**, **Volatility**, **Coin detail**,
**Insights** and **Data**, plus sidebar filters (coins, date range, Top N).

Enhancements added on top of the starter:
1. **Data freshness indicator**: green when the last snapshot is under 6 hours old, red when
   it isn't (the scheduled pipeline may have stopped).
2. **Coin detail view**: choose any coin to see its price, market cap, rank and volume over time.
3. **Insights tab**: the written findings from `reports/insights.md`.

## Key insights 

- **Bitcoin is 52.8% of the top-100 market**, and with Ethereum (10.6%) it makes up 63%: the
  market mostly moves with BTC.
- **A flat market hid big moves**: total market cap changed only -1.3% ($1.75T → $1.73T),
  but MORPHO rose 34% and BTW fell 36% (and 31 places in the ranking).
- **Stablecoins held their $1 peg** (USDT $0.9988 to $0.9996) and are where the trading
  happens: USDT trades $41.8B a day, more than Bitcoin ($27.9B).

Full analysis: [reports/insights.md](reports/insights.md) · SQL: [sql/analysis_queries.sql](sql/analysis_queries.sql)

> For education only. **Not financial advice.**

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
python src/analysis.py                            # analysis tables saved to reports/
streamlit run app/streamlit_app.py                # dashboard at http://localhost:8501
```

Exit codes: `0` success, `1` unexpected error, `2` data validation failed (nothing loaded).

## Project layout

```
.github/workflows/etl.yml   scheduled pipeline (every 3 hours) + commit of the new database
src/extract.py              CoinGecko API -> data/raw/*.json (unchanged)
src/transform.py            clean, derive columns, validate
src/load.py                 idempotent load into SQLite
src/pipeline.py             runs Extract -> Transform -> Validate -> Load
src/analysis.py             analysis tables -> reports/*.csv
sql/analysis_queries.sql    11 analytical queries (window functions, CTEs, a view)
app/streamlit_app.py        the dashboard
reports/insights.md         written insights
docs/cleaning_rules.md      cleaning rules
data/crypto.db              the database (committed, so the dashboard can read it)
```

## Data model: `crypto_prices`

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
pipeline (exit code 2, nothing loaded) if any of these fail:
- duplicate `(coin_id, extracted_at)` keys
- prices ≤ 0 or a missing `extracted_at`
- the same `market_cap_rank` twice in one snapshot
- a 24 h high below the 24 h low

It logs a warning for snapshots with fewer than 90 coins, negative volumes, or prices not
refreshed for over 1 hour.

**A bug the analysis caught:** 4 Week 1 test snapshots had been requested in GBP and EUR but
were saved as `price_usd`. They showed USDT at $0.77, and Bitcoin "falling" 23% in minutes.
They were removed from the database.

## Limitations and future improvements

| Limitation | Improvement |
|---|---|
| The pipeline doesn't record the currency, which allowed the GBP/EUR bug | Store `vs_currency`, and fail validation if USDT is not close to $1 |
| SQLite in Git: one writer, and the file grows with every commit | A cloud warehouse (BigQuery, Snowflake or Postgres), or DuckDB with Parquet files |
| GitHub cron can be delayed and has no alerting | Airflow or Prefect for retries and a failure alert (email or Slack) |
| SQL transformations live in one file | dbt models with tests and documentation |
| Only 30 snapshots (about 2 weeks) | Keep collecting for months to see real trends and seasonality |
| Only the top 100 coins | More pages, or more endpoints (exchanges, on-chain data) |

## Credits

Inspired by [clamytoe/de_capstone](https://github.com/clamytoe/de_capstone).
Market data from the [CoinGecko API](https://www.coingecko.com/en/api).
Built by Viorel Grozea, LSA Data Engineering Internship, December 2026.