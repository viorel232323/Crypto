"""Week 2: TRANSFORM layer (clean + derive + validate).

Run from the project root to preview the clean data:
    python src/transform.py
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Iterable

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

log = logging.getLogger("transform")

# source field -> clean column name (matches the Week 1 data dictionary)
COLUMN_MAP = {
    "id": "coin_id",
    "symbol": "symbol",
    "name": "name",
    "current_price": "price_usd",
    "market_cap": "market_cap_usd",
    "market_cap_rank": "market_cap_rank",
    "total_volume": "volume_24h_usd",
    "high_24h": "high_24h_usd",
    "low_24h": "low_24h_usd",
    "price_change_percentage_24h": "pct_change_24h",
    "circulating_supply": "circulating_supply",
    "last_updated": "last_updated",
}
NUMERIC_COLS = [
    "price_usd", "market_cap_usd", "market_cap_rank", "volume_24h_usd",
    "high_24h_usd", "low_24h_usd", "pct_change_24h", "circulating_supply",
]


def read_raw_files(paths: Iterable[Path]) -> pd.DataFrame:
    """Read raw snapshot files into one DataFrame, tagging each row with extracted_at."""
    frames = []
    for path in paths:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        df = pd.DataFrame(payload["data"])
        df["extracted_at"] = payload["extracted_at"]
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Apply the cleaning rules from docs/cleaning_rules.md."""
    if raw.empty:
        return raw.copy()

    # 1. select + rename
    keep = [c for c in COLUMN_MAP if c in raw.columns]
    df = raw[keep + ["extracted_at"]].rename(columns=COLUMN_MAP).copy()

    # 2. text tidy-up
    df["coin_id"] = df["coin_id"].astype("string").str.strip()
    df["symbol"] = df["symbol"].astype("string").str.strip().str.upper()
    df["name"] = df["name"].astype("string").str.strip()

    # 3. types
    for col in NUMERIC_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["market_cap_rank"] = df["market_cap_rank"].astype("Int64")
    df["last_updated"] = pd.to_datetime(df["last_updated"], utc=True, errors="coerce")
    df["extracted_at"] = pd.to_datetime(df["extracted_at"], utc=True, errors="coerce")

    # 4. drop invalid rows
    before = len(df)
    df = df.dropna(subset=["coin_id", "price_usd", "extracted_at"])
    df = df[df["price_usd"] > 0]

    # 5. de-duplicate on the natural key
    df = df.drop_duplicates(subset=["coin_id", "extracted_at"], keep="last")
    log.info("clean(): %s -> %s rows (%s removed)", before, len(df), before - len(df))

    return add_derived_columns(df).reset_index(drop=True)


def add_derived_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Business metrics. Zero denominators become NaN rather than inf."""
    df = df.copy()
    low = df["low_24h_usd"].where(df["low_24h_usd"] > 0)
    mcap = df["market_cap_usd"].where(df["market_cap_usd"] > 0)
    df["price_range_24h_pct"] = ((df["high_24h_usd"] - df["low_24h_usd"]) / low * 100).round(4)
    df["volume_to_mcap"] = (df["volume_24h_usd"] / mcap).round(6)
    return df


class ValidationError(Exception):
    """Raised when a critical data-quality check fails."""


def validate(df: pd.DataFrame) -> pd.DataFrame:
    """Data quality gates. Critical failures stop the pipeline; warnings are logged."""
    if df.empty:
        raise ValidationError("No rows to load")

    errors = []
    if df.duplicated(subset=["coin_id", "extracted_at"]).any():
        errors.append("duplicate (coin_id, extracted_at) keys")
    if (df["price_usd"] <= 0).any():
        errors.append("non-positive prices")
    if df["extracted_at"].isna().any():
        errors.append("missing extracted_at")

    # warnings (non-blocking)
    per_snapshot = df.groupby("extracted_at")["coin_id"].nunique()
    small = per_snapshot[per_snapshot < 90]
    if not small.empty:
        log.warning("Snapshots with < 90 coins: %s", small.to_dict())
    if (df["volume_24h_usd"] < 0).any():
        log.warning("Negative volumes found")

    # TODO (Week 2 Day 3): add at least two more checks of your own here.

    #price is not refreshed for more than 1h
    age = df["extracted_at"] - df["last_updated"]
    stale = df[age > pd.Timedelta(hours=1)]
    if not stale.empty:
        coins = ", ".join(sorted(stale["coin_id"]))
        log.warning("%s rows with prices older than 1h (%s)", len(stale), coins)

    # the 24h high below the 24h low is impossible: stop the pipeline
    if (df["high_24h_usd"] < df["low_24h_usd"]).any():
        errors.append("high_24h_usd below low_24h_usd")

    #two coins with the same market_cap_rank in one snapshot is impossible: stop the pipeline
    ranked = df.dropna(subset=["market_cap_rank"])
    duplicated_rank = ranked.duplicated(subset=["extracted_at", "market_cap_rank"])
    if duplicated_rank.any():
        errors.append(f"{duplicated_rank.sum()} duplicate market_cap_rank value(s) within a snapshot")

    if errors:
        raise ValidationError("; ".join(errors))
    log.info("validate(): all critical checks passed (%s rows)", len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    files = sorted(RAW_DIR.glob("markets_*.json"))
    print(f"Found {len(files)} raw files")
    clean_df = validate(clean(read_raw_files(files)))
    print(clean_df.dtypes, "\n")
    print(clean_df.head(10).to_string())
