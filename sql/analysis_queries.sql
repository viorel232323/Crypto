-- Week 3, Day 1: analytical SQL on data/crypto.db (SQLite 3.25+ for window functions)
-- Under each query, write: (a) the business question, (b) what the result told you.

------------------------------------------------------------------------------
-- Q1. Data coverage: how many snapshots and coins do we have?
------------------------------------------------------------------------------
SELECT COUNT(DISTINCT extracted_at) AS snapshots,
       COUNT(DISTINCT coin_id)      AS coins,
       MIN(extracted_at)            AS first_snapshot,
       MAX(extracted_at)            AS last_snapshot,
       COUNT(*)                     AS total_rows
FROM crypto_prices;

------------------------------------------------------------------------------
-- Q2. Latest snapshot: top 10 coins by market cap
------------------------------------------------------------------------------
SELECT market_cap_rank, symbol, name, price_usd, market_cap_usd, pct_change_24h
FROM crypto_prices
WHERE extracted_at = (SELECT MAX(extracted_at) FROM crypto_prices)
ORDER BY market_cap_rank
LIMIT 10;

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

------------------------------------------------------------------------------
-- Q4. Total market cap over time (trend)
------------------------------------------------------------------------------
SELECT extracted_at,
       ROUND(SUM(market_cap_usd) / 1e12, 4) AS total_mcap_trillion_usd,
       ROUND(SUM(volume_24h_usd) / 1e9, 2)  AS total_volume_billion_usd
FROM crypto_prices
GROUP BY extracted_at
ORDER BY extracted_at;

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

------------------------------------------------------------------------------
-- Q8. Stablecoin check: are they really pegged at $1?
------------------------------------------------------------------------------
SELECT coin_id, symbol,
       MIN(price_usd) AS min_price, MAX(price_usd) AS max_price,
       ROUND(MAX(price_usd) - MIN(price_usd), 5) AS spread
FROM crypto_prices
WHERE coin_id IN ('tether', 'usd-coin', 'dai', 'first-digital-usd')
GROUP BY coin_id, symbol;

------------------------------------------------------------------------------
-- Q9. Reusable VIEW: the latest snapshot (handy for the dashboard)
------------------------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_latest_snapshot AS
SELECT * FROM crypto_prices
WHERE extracted_at = (SELECT MAX(extracted_at) FROM crypto_prices);

-- Q10, Q11: YOUR OWN QUERIES HERE
