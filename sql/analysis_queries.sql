-- Week 3, Day 1: analytical SQL on data/crypto.db (SQLite 3.25+ for window functions)
-- Data: 30 hourly-to-daily snapshots of the top 100 coins, 6 Dec to 21 Dec 2026 (UTC),
-- collected by GitHub Actions. 4 test snapshots priced in GBP/EUR were removed.

------------------------------------------------------------------------------
-- Q1. Data coverage: how many snapshots and coins do we have?
------------------------------------------------------------------------------
SELECT COUNT(DISTINCT extracted_at) AS snapshots,
       COUNT(DISTINCT coin_id)      AS coins,
       MIN(extracted_at)            AS first_snapshot,
       MAX(extracted_at)            AS last_snapshot,
       COUNT(*)                     AS total_rows
FROM crypto_prices;
-- Question: is there enough history to analyse trends?
-- Result: 30 snapshots, 3,000 rows (100 per snapshot), 6 to 21 Dec. 104 distinct coins:
-- 4 coins entered or left the top 100 during the window.

------------------------------------------------------------------------------
-- Q2. Latest snapshot: top 10 coins by market cap
------------------------------------------------------------------------------
SELECT market_cap_rank, symbol, name, price_usd, market_cap_usd, pct_change_24h
FROM crypto_prices
WHERE extracted_at = (SELECT MAX(extracted_at) FROM crypto_prices)
ORDER BY market_cap_rank
LIMIT 10;
-- Question: what does the market look like right now?
-- Result: BTC ($45,350), ETH, USDT, USDC, BNB, XRP, SOL, FIGR_HELOC, TRX, HYPE.
-- 8 of the top 10 fell over 24 h (BTC -2.4%, ETH -3.4%); HYPE was the only riser (+0.4%).

------------------------------------------------------------------------------
-- Q3. Market dominance (BTC and ETH share of top-100 market cap), latest snapshot
------------------------------------------------------------------------------
WITH latest AS (
    SELECT * FROM crypto_prices
    WHERE extracted_at = (SELECT MAX(extracted_at) FROM crypto_prices)
)
SELECT symbol,
       ROUND(100.0 * market_cap_usd / (SELECT SUM(market_cap_usd) FROM latest), 2) AS dominance_pct
FROM latest
WHERE coin_id IN ('bitcoin', 'ethereum');
-- Question: how concentrated is the crypto market?
-- Result: Bitcoin holds 52.8% and Ethereum 10.6%: two coins are 63% of the top-100 value.
-- So what: the "crypto market" mostly moves with Bitcoin.

------------------------------------------------------------------------------
-- Q4. Total market cap over time (trend)
------------------------------------------------------------------------------
SELECT extracted_at,
       ROUND(SUM(market_cap_usd) / 1e12, 4) AS total_mcap_trillion_usd,
       ROUND(SUM(volume_24h_usd) / 1e9, 2)  AS total_volume_billion_usd
FROM crypto_prices
GROUP BY extracted_at
ORDER BY extracted_at;
-- Question: is the market growing or shrinking?
-- Result: broadly flat, between $1.73T and $1.78T. 24 h volume fell from about $165B
-- (6 Dec) to $60-77B from 13 Dec onwards: much less trading in the second week.

------------------------------------------------------------------------------
-- Q5. Biggest movers across the whole collection window (first vs last price)
------------------------------------------------------------------------------
WITH bounds AS (
    SELECT coin_id, symbol,
           FIRST_VALUE(price_usd) OVER w AS first_price,
           LAST_VALUE(price_usd)  OVER w AS last_price,
           ROW_NUMBER() OVER (PARTITION BY coin_id ORDER BY extracted_at) AS rn
    FROM crypto_prices
    WINDOW w AS (PARTITION BY coin_id ORDER BY extracted_at
                 ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
)
SELECT coin_id, symbol, first_price, last_price,
       ROUND(100.0 * (last_price - first_price) / first_price, 2) AS pct_change_window
FROM bounds
WHERE rn = 1
ORDER BY pct_change_window DESC;      -- flip to ASC for the biggest losers
-- Question: which coins gained or lost the most over the window?
-- Result: top gainers MORPHO +34%, ENA +33%, VVV +33%, XMR +25%, LTC +23%.
-- Top losers BTW -36%, KCS -36%, MNT -29%, RAIN -25%, NEAR -23%.

------------------------------------------------------------------------------
-- Q6. Snapshot-to-snapshot price change with LAG()
------------------------------------------------------------------------------
SELECT coin_id, extracted_at, price_usd,
       LAG(price_usd) OVER (PARTITION BY coin_id ORDER BY extracted_at) AS prev_price,
       ROUND(100.0 * (price_usd - LAG(price_usd) OVER (PARTITION BY coin_id ORDER BY extracted_at))
             / LAG(price_usd) OVER (PARTITION BY coin_id ORDER BY extracted_at), 3) AS pct_change
FROM crypto_prices
WHERE coin_id IN ('bitcoin', 'ethereum', 'solana')
ORDER BY coin_id, extracted_at;
-- Question: how much do the big coins move between two snapshots?
-- Result: usually under 1-2% between snapshots a few hours apart. Before cleaning, this

------------------------------------------------------------------------------
-- Q7. Most volatile coins (average intraday range)
------------------------------------------------------------------------------
SELECT coin_id, symbol,
       ROUND(AVG(price_range_24h_pct), 2) AS avg_range_24h_pct,
       COUNT(*) AS observations
FROM crypto_prices
GROUP BY coin_id, symbol
HAVING COUNT(*) >= 3
ORDER BY avg_range_24h_pct DESC
LIMIT 10;
-- Question: which coins are the riskiest to hold?
-- Result: STRK (52% average daily range, but only 4 observations), BTW 34%, RAIN 28%,
-- PIEVERSE 17%. BTW and RAIN are also among the biggest losers: high risk, falling.

------------------------------------------------------------------------------
-- Q8. Stablecoin check: are they really pegged at $1?
------------------------------------------------------------------------------
SELECT coin_id, symbol,
       MIN(price_usd) AS min_price, MAX(price_usd) AS max_price,
       ROUND(MAX(price_usd) - MIN(price_usd), 5) AS spread
FROM crypto_prices
WHERE coin_id IN ('tether', 'usd-coin', 'dai', 'first-digital-usd')
GROUP BY coin_id, symbol;
-- Question: do stablecoins keep their $1 peg?
-- Result: yes. USDT 0.9988-0.9996, USDC 0.9994-0.9998, DAI 0.9997-1.0000: a spread under

------------------------------------------------------------------------------
-- Q9. Reusable VIEW: the latest snapshot (handy for the dashboard)
------------------------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_latest_snapshot AS
SELECT * FROM crypto_prices
WHERE extracted_at = (SELECT MAX(extracted_at) FROM crypto_prices);
-- Purpose: a saved query that acts like a table: SELECT * FROM v_latest_snapshot;

------------------------------------------------------------------------------
-- Q10 (my own). Which coins moved up or down the most ranks, first vs last snapshot?
------------------------------------------------------------------------------
WITH ranked AS (
    SELECT coin_id, symbol, market_cap_rank,
           ROW_NUMBER() OVER (PARTITION BY coin_id ORDER BY extracted_at ASC)  AS first_rn,
           ROW_NUMBER() OVER (PARTITION BY coin_id ORDER BY extracted_at DESC) AS last_rn
    FROM crypto_prices
),
first_last AS (
    SELECT coin_id, symbol,
           MAX(CASE WHEN first_rn = 1 THEN market_cap_rank END) AS first_rank,
           MAX(CASE WHEN last_rn  = 1 THEN market_cap_rank END) AS last_rank
    FROM ranked
    GROUP BY coin_id, symbol
)
SELECT coin_id, symbol, first_rank, last_rank,
       first_rank - last_rank AS places_gained
FROM first_last
ORDER BY ABS(first_rank - last_rank) DESC, places_gained DESC
LIMIT 10;
-- Question: whose position in the market changed the most?
-- Result: BTW fell 31 places (26 -> 57), KCS 18 (82 -> 100), MNT 14. BlackRock's BUIDL fund
-- rose 11 places (45 -> 34); ENA, MORPHO and VVV each rose 10.

------------------------------------------------------------------------------
-- Q11 (my own). Which coins trade the most, on average, across all snapshots?
------------------------------------------------------------------------------
SELECT coin_id, symbol,
       ROUND(AVG(volume_24h_usd) / 1e9, 2) AS avg_volume_billion_usd,
       ROUND(AVG(volume_to_mcap), 3)       AS avg_volume_to_mcap,
       COUNT(*)                            AS observations
FROM crypto_prices
GROUP BY coin_id, symbol
ORDER BY avg_volume_billion_usd DESC
LIMIT 10;
-- Question: where does the trading actually happen?
-- Result: USDT trades $41.8B a day, more than Bitcoin ($27.9B); USDC is 3rd ($11.1B).
-- Stablecoins turn over 16-24% of their size daily vs 3% for BTC: they are the "cash"
-- traders move in and out of, not investments.