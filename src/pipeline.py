"""Week 2: ETL orchestrator. Extract -> Transform -> Validate -> Load.

Usage (from the project root):
    python src/pipeline.py                            # new snapshot only
    python src/pipeline.py --backfill                 # new snapshot + reprocess all raw files
    python src/pipeline.py --skip-extract --backfill  # reload without calling the API
"""
from __future__ import annotations

import argparse
import logging
import sys
import time

from extract import RAW_DIR, run_extraction
from load import load
from transform import ValidationError, clean, read_raw_files, validate

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
log = logging.getLogger("pipeline")


def main(backfill: bool = False, skip_extract: bool = False) -> int:
    started = time.perf_counter()
    try:
        # EXTRACT
        new_file = None
        if not skip_extract:
            t = time.perf_counter()
            new_file = run_extraction()
            log.info("Extract finished in %.1fs", time.perf_counter() - t)

        files = sorted(RAW_DIR.glob("markets_*.json")) if backfill else ([new_file] if new_file else [])
        if not files:
            log.error("Nothing to process: use --backfill with --skip-extract")
            return 1

        # TRANSFORM + VALIDATE
        t = time.perf_counter()
        clean_df = validate(clean(read_raw_files(files)))
        log.info("Transform finished in %.1fs (%s files)", time.perf_counter() - t, len(files))

        # LOAD
        t = time.perf_counter()
        inserted = load(clean_df)
        log.info("Load finished in %.1fs", time.perf_counter() - t)

    except ValidationError as exc:
        log.error("Data validation failed, nothing loaded: %s", exc)
        return 2
    except Exception:  # noqa: BLE001 - log any unexpected failure with traceback
        log.exception("Pipeline failed")
        return 1

    log.info("Pipeline succeeded: %s new rows in %.1fs", inserted, time.perf_counter() - started)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LSA crypto ETL pipeline")
    parser.add_argument("--backfill", action="store_true", help="reprocess every raw file")
    parser.add_argument("--skip-extract", action="store_true", help="don't call the API")
    args = parser.parse_args()
    sys.exit(main(backfill=args.backfill, skip_extract=args.skip_extract))
