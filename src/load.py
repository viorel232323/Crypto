"""Week 2: LOAD layer. Idempotent, append-only load into SQLite.

Run from the project root to backfill every raw file:
    python src/load.py
"""
from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "crypto.db"

log = logging.getLogger("load")

TABLE_COLUMNS = [
    "coin_id", "symbol", "name", "price_usd", "market_cap_usd", "market_cap_rank",
    "volume_24h_usd", "high_24h_usd", "low_24h_usd", "pct_change_24h",
    "circulating_supply", "price_range_24h_pct", "volume_to_mcap",
    "last_updated", "extracted_at",
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS crypto_prices (
    coin_id             TEXT    NOT NULL,
    symbol              TEXT,
    name                TEXT,
    price_usd           REAL    NOT NULL,
    market_cap_usd      REAL,
    market_cap_rank     INTEGER,
    volume_24h_usd      REAL,
    high_24h_usd        REAL,
    low_24h_usd         REAL,
    pct_change_24h      REAL,
    circulating_supply  REAL,
    price_range_24h_pct REAL,
    volume_to_mcap      REAL,
    last_updated        TEXT,
    extracted_at        TEXT    NOT NULL,
    PRIMARY KEY (coin_id, extracted_at)
);
CREATE INDEX IF NOT EXISTS idx_prices_extracted_at ON crypto_prices (extracted_at);
"""


def _to_python(value):
    """Convert pandas/numpy scalars to plain Python types that sqlite3 accepts."""
    if value is None or pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%dT%H:%M:%SZ")
    return value.item() if hasattr(value, "item") else value


def init_db(db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)


def load(df: pd.DataFrame, db_path: Path = DB_PATH) -> int:
    """Insert rows; existing (coin_id, extracted_at) keys are skipped. Returns new-row count."""
    init_db(db_path)
    rows = [tuple(_to_python(v) for v in row) for row in df[TABLE_COLUMNS].itertuples(index=False)]
    placeholders = ", ".join("?" for _ in TABLE_COLUMNS)
    sql = f"INSERT OR IGNORE INTO crypto_prices ({', '.join(TABLE_COLUMNS)}) VALUES ({placeholders})"

    with sqlite3.connect(db_path) as conn:
        before = conn.total_changes
        conn.executemany(sql, rows)
        inserted = conn.total_changes - before
    log.info("load(): %s rows offered, %s new rows inserted -> %s", len(rows), inserted, db_path.name)
    return inserted


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    from transform import RAW_DIR, clean, read_raw_files, validate

    data = validate(clean(read_raw_files(sorted(RAW_DIR.glob("markets_*.json")))))
    new_rows = load(data)
    print(f"{new_rows} new rows")
