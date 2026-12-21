"""Week 3, Day 2: run key analyses from Python and save the results to reports/.

Run from the project root:
    python src/analysis.py
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "crypto.db"
REPORTS_DIR = PROJECT_ROOT / "reports"


def load_prices() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql_query("SELECT * FROM crypto_prices", conn)
    df["extracted_at"] = pd.to_datetime(df["extracted_at"], utc=True)
    return df.sort_values(["coin_id", "extracted_at"])


def dominance(latest: pd.DataFrame) -> pd.DataFrame:
    total = latest["market_cap_usd"].sum()
    out = latest[["symbol", "name", "market_cap_usd"]].copy()
    out["dominance_pct"] = (out["market_cap_usd"] / total * 100).round(2)
    return out.sort_values("dominance_pct", ascending=False).head(10)


def window_movers(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["coin_id", "symbol"])["price_usd"]
    out = pd.DataFrame({"first_price": g.first(), "last_price": g.last()}).reset_index()
    out["pct_change_window"] = ((out["last_price"] / out["first_price"] - 1) * 100).round(2)
    return out.sort_values("pct_change_window", ascending=False)


def volatility(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby(["coin_id", "symbol"])
        .agg(avg_range_24h_pct=("price_range_24h_pct", "mean"),
             avg_volume_to_mcap=("volume_to_mcap", "mean"),
             observations=("price_usd", "size"))
        .round(4)
        .sort_values("avg_range_24h_pct", ascending=False)
        .reset_index()
    )


def market_trend(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("extracted_at")
        .agg(total_mcap_usd=("market_cap_usd", "sum"), total_volume_usd=("volume_24h_usd", "sum"))
        .reset_index()
    )


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found at {DB_PATH}. Run src/pipeline.py first.")
    REPORTS_DIR.mkdir(exist_ok=True)

    df = load_prices()
    latest = df[df["extracted_at"] == df["extracted_at"].max()]
    print(f"Rows: {len(df):,} | snapshots: {df['extracted_at'].nunique()} | coins: {df['coin_id'].nunique()}")
    print(f"Window: {df['extracted_at'].min()} -> {df['extracted_at'].max()}\n")

    results = {
        "dominance_top10": dominance(latest),
        "window_movers": window_movers(df),
        "volatility": volatility(df),
        "market_trend": market_trend(df),
    }
    for name, table in results.items():
        path = REPORTS_DIR / f"{name}.csv"
        table.to_csv(path, index=False)
        print(f"== {name} (saved to reports/{path.name}) ==")
        print(table.head(5).to_string(index=False), "\n")

    movers = results["window_movers"]
    print("Top gainers:", ", ".join(movers.head(5)["symbol"]))
    print("Top losers: ", ", ".join(movers.tail(5)["symbol"]))


if __name__ == "__main__":
    main()
