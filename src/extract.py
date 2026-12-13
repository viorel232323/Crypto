"""Week 1: EXTRACT layer.

Pulls the top-N cryptocurrencies by market cap from the free CoinGecko API
and saves the untouched response as a timestamped raw JSON file.

Run from the project root:
    python src/extract.py
"""
from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
import argparse

import requests

try:  # optional: load COINGECKO_API_KEY from a local .env file
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

BASE_URL = "https://api.coingecko.com/api/v3"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("extract")


def get_session() -> requests.Session:
    """Create one reusable HTTP session; add the API key header if available."""
    session = requests.Session()
    session.headers.update({"accept": "application/json"})
    api_key = os.getenv("COINGECKO_API_KEY")
    if api_key:
        session.headers["x-cg-demo-api-key"] = api_key
    return session


def ping(session: requests.Session) -> None:
    """Fail fast if the API is down."""
    resp = session.get(f"{BASE_URL}/ping", timeout=15)
    resp.raise_for_status()
    log.info("CoinGecko API is reachable")


def fetch_markets(
    session: requests.Session,
    vs_currency: str = "usd",
    per_page: int = 100,
    page: int = 1,
    max_retries: int = 3,
) -> list[dict]:
    """Fetch one page of market data, retrying politely on rate limits (HTTP 429)."""
    params = {
        "vs_currency": vs_currency,
        "order": "market_cap_desc",
        "per_page": per_page,
        "page": page,
        "price_change_percentage": "24h",
    }
    for attempt in range(1, max_retries + 1):
        resp = session.get(f"{BASE_URL}/coins/markets", params=params, timeout=30)
        if resp.status_code == 429:
            wait = 30 * attempt  # exponential-ish backoff
            log.warning("Rate limited (429). Waiting %ss (attempt %s/%s)", wait, attempt, max_retries)
            time.sleep(wait)
            continue
        resp.raise_for_status()
        data = resp.json()
        log.info("Fetched %s records", len(data))
        return data
    raise RuntimeError(f"Gave up after {max_retries} attempts (rate limited)")


def save_raw(data: list[dict], raw_dir: Path = RAW_DIR,vs_currency:str = "usd") -> Path:
    """Save the response exactly as received, wrapped with extraction metadata."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    path = raw_dir / f"markets_{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    payload = {
        "extracted_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": f"{BASE_URL}/coins/markets",
        "vs_currency": vs_currency,
        "record_count": len(data),
        "data": data,
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    log.info("Saved raw snapshot -> %s", path.relative_to(PROJECT_ROOT))
    return path


def run_extraction(vs_currency: str = "usd", per_page: int = 100, pages: int = 1) -> Path:
    """Entry point used by pipeline.py in Week 2."""
    session = get_session()
    ping(session)
    data = []
    for page in range(1, pages + 1):
        if page > 1:
            time.sleep(3)
        data = fetch_markets(session, vs_currency=vs_currency, per_page=per_page)
    expected = per_page * pages    
    if len(data) < per_page * 0.9:
        log.warning("Only %s records returned (expected ~%s)", len(data), per_page)
    return save_raw(data, vs_currency= vs_currency)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract top coins from CoinGecko and save raw JSON.")
    parser.add_argument("--pages", type=int, default=1, help="Pages of 100 coins to fetch (2 = top 200)")
    parser.add_argument("--currency", default="usd", choices=["usd", "gbp", "eur"], help="Price currency")
    args = parser.parse_args()
    if args.pages < 1:
        parser.error("--pages must be 1 or more")
    run_extraction(vs_currency=args.currency, pages=args.pages)