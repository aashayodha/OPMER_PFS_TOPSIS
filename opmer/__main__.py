"""Permite executar com:  python -m opmer  [--porta 8000]"""

import argparse

from opmer.web.app import app

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="OPMER PFS-TOPSIS")
    ap.add_argument("--porta", type=int, default=8000)
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    app.run(host=args.host, port=args.porta, debug=False)
