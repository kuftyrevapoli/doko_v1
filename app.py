"""Doko local entry point (Python 3.11+; optional ADFS dependencies)."""
import argparse
import os
from pathlib import Path
import threading
import webbrowser
from backend.server import create_server
from backend.access import KEYS

ROOT = Path(__file__).resolve().parent


def config():
    data = {}
    env = ROOT / ".env"
    if env.is_file():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                key, value = key.strip(), value.strip()
                if key in ("PORT", "DOKO_TRANSLATION_URL", "DOKO_TRANSLATION_TOKEN", *KEYS):
                    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                        value = value[1:-1]
                    data[key] = value
    for key in ("PORT", "DOKO_TRANSLATION_URL", "DOKO_TRANSLATION_TOKEN", *KEYS):
        if key in os.environ:
            data[key] = os.environ[key]
    return data


def main():
    settings = config()
    parser = argparse.ArgumentParser(description="Doko 2.5.6 Python Local")
    parser.add_argument("--port", type=int, default=settings.get("PORT", "4173"))
    parser.add_argument("--open", action="store_true", help="Open the browser")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a TCP port from 1024 to 65535.")
    try:
        server = create_server(args.port, config=settings)
    except (ImportError, ValueError) as err:
        print("ADFS configuration error:", err)
        return 1
    except OSError as e:
        print("Could not start Doko. Check the data folder and close any existing Doko process.")
        print("Try: python app.py --port 4174 --open")
        return 1
    print(f"\nDoko 2.5.6 Python Local: {server.origin}")
    print(f"Database: {server.store.path}")
    print("Keep this window open. Press Ctrl+C to stop.\n", flush=True)
    if args.open:
        threading.Thread(target=webbrowser.open, args=(server.origin,), daemon=True).start()
    with server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nDoko stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
