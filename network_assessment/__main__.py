import argparse
import json
from pathlib import Path

from .inventory import compare, load_inventory
from .report import markdown


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare two local-lab service snapshots.")
    parser.add_argument("--approved", type=Path, required=True)
    parser.add_argument("--observed", type=Path, required=True)
    parser.add_argument("--fail-on-drift", action="store_true")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    args = parser.parse_args(argv)
    try:
        rows = compare(load_inventory(args.approved), load_inventory(args.observed))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    if args.format == "markdown":
        print(markdown(rows))
    else:
        print(json.dumps({"scope": "local-lab", "services": rows}, indent=2))
    return int(args.fail_on_drift and any(row["status"] != "matched" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
