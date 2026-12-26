"""SpendFlow local launcher. Uses only Python's standard library."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import sqlite3
import threading
import webbrowser

from spendflow.server import create_server

ROOT = Path(__file__).resolve().parent

def main() -> int:
    parser = argparse.ArgumentParser(description="Run SpendFlow Enterprise locally.")
    parser.add_argument("--port", type=int, default=8080, help="HTTP port (default: 8080)")
    parser.add_argument("--db", type=Path, default=ROOT / "data" / "spendflow.db",
                        help="SQLite file (default: data/spendflow.db)")
    parser.add_argument("--open", action="store_true", help="Open the dashboard in your browser")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    try:
        server = create_server(ROOT / "dist", args.db.resolve(), port=args.port)
    except (OSError, sqlite3.Error) as exc:
        print(f"Unable to start SpendFlow: {exc}", file=sys.stderr)
        print("If port 8080 is busy, try: python app.py --port 8081", file=sys.stderr)
        return 1
    url = f"http://127.0.0.1:{server.server_port}/"
    print("\nSpendFlow Enterprise — Local MVP")
    print(f"Dashboard : {url}")
    print(f"Database  : {args.db.resolve()}")
    print("Press Ctrl+C to stop. Keep this terminal open.\n", flush=True)
    if args.open:
        threading.Timer(0.25, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSpendFlow stopped.")
    finally:
        server.server_close()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
