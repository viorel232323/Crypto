"""Week 1, Day 2: check that the local environment is ready for the project.

Run from the project root with the virtual environment active:
    python verify_setup.py
"""
import importlib
import shutil
import sqlite3
import sys

if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to cp1252, which has no emoji
    sys.stdout.reconfigure(encoding="utf-8")

OK, FAIL = "✅", "❌"
all_good = True


def check(label: str, passed: bool, detail: str = "") -> None:
    global all_good
    all_good &= passed
    print(f"{OK if passed else FAIL} {label} {detail}")


# 1. Python version
v = sys.version_info
check("Python >= 3.10", v >= (3, 10), f"(found {v.major}.{v.minor}.{v.micro})")

# 2. Running inside a virtual environment
check("Virtual environment active", sys.prefix != sys.base_prefix, f"({sys.prefix})")

# 3. Git installed
check("Git installed", shutil.which("git") is not None)

# 4. SQLite available (bundled with Python)
check("SQLite available", True, f"(version {sqlite3.sqlite_version})")

# 5. Required libraries
for pkg in ["requests", "pandas", "dotenv", "streamlit", "plotly"]:
    try:
        mod = importlib.import_module(pkg)
        check(f"Library '{pkg}'", True, f"({getattr(mod, '__version__', 'ok')})")
    except ImportError:
        check(f"Library '{pkg}'", False, "-> run: pip install -r requirements.txt")

# 6. Internet + CoinGecko reachable
try:
    import requests

    r = requests.get("https://api.coingecko.com/api/v3/ping", timeout=15)
    check("CoinGecko API reachable", r.status_code == 200, f"(status {r.status_code})")
except Exception as exc:  # noqa: BLE001 - we want to report any failure
    check("CoinGecko API reachable", False, f"({exc})")

print("\nAll checks passed. You're ready!" if all_good else "\nFix the ❌ items above, then re-run.")
sys.exit(0 if all_good else 1)
