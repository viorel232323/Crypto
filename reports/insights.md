# Insights: top-100 cryptocurrencies

Data: 30 snapshots of the top 100 coins by market cap from the CoinGecko API, collected
automatically by GitHub Actions (3,000 rows).

> Analysis only. This is **not** financial advice.

## 1. Two coins are almost two-thirds of the market
- **Question:** How concentrated is the crypto market?
- **Method:** Each coin's share of the total top-100 market cap in the latest snapshot
  (`reports/dominance_top10.csv`, SQL Q3).
- **Finding:** Bitcoin holds **52.8%** and Ethereum **10.6%**, together **63%**. Tether (9.9%)
  and USDC (4.0%) follow, so the top 4 coins make up **77%** of the value.
- **So what:** the "crypto market" mostly moves with Bitcoin. A portfolio of many small coins
  is still driven by BTC's direction.

## 2. Small coins moved +34% to -36% while the market was flat
- **Question:** Which coins gained or lost the most, and did the whole market move?
- **Method:** First vs last price for each coin (`reports/window_movers.csv`, SQL Q5) and total
  market cap per snapshot (`reports/market_trend.csv`, SQL Q4).
- **Finding:** total market cap barely changed: **$1.75T to $1.73T (-1.3%)**. But individual
  coins swung hard: MORPHO **+34%**, ENA +33%, VVV +33%; BTW **-36%**, KCS -36%, MNT -29%.
  BTW also fell **31 places** in the ranking (26th to 57th, SQL Q10).
- **So what:** a flat market can hide big winners and losers. Coin-level risk matters more
  than the market average.

## 3. The most volatile coins were also falling
- **Question:** Which coins are the riskiest to hold?
- **Method:** Average daily price range, `(high - low) / low` (`reports/volatility.csv`, SQL Q7).
- **Finding:** BTW (34% average daily range) and RAIN (28%) are the most volatile coins with a
  full history, and both are among the 5 biggest losers. STRK is higher (52%), but from only
  4 observations.
- **So what:** for these coins, high volatility came with losses, not gains.

## 4. Stablecoins are stable, and they are where the trading happens
- **Question:** Are USDT and USDC really pegged at $1, and who trades most?
- **Method:** Min and max price (SQL Q8); average 24 h volume and volume ÷ market cap (SQL Q11).
- **Finding:** USDT stayed between **$0.9988 and $0.9996**, USDC between $0.9994 and $0.9998.
  USDT trades **$41.8B a day**, more than Bitcoin ($27.9B), and turns over 24% of its size
  daily, against 3% for Bitcoin.
- **So what:** stablecoins work as the market's "cash": traders move in and out of them,
  rather than holding them as investments.

