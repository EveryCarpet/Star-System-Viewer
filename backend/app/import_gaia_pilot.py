"""Owner-only, offline Gaia pilot import; never called by server startup."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .services.gaia_pilot_catalog import (
    MAX_CSV_BYTES, MAX_QUERY_BYTES, build_pilot_catalog, pilot_query, read_bounded, write_catalog_new,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("query", help="Print bounded ADQL for a manual ESA export; no request is made.")
    importer = commands.add_parser("import", help="Validate local CSV and write a NEW JSON artifact.")
    importer.add_argument("--input", type=Path, required=True)
    importer.add_argument("--output", type=Path, required=True)
    importer.add_argument("--input-kind", choices=["gaia-dr3", "synthetic-fixture"], required=True)
    importer.add_argument("--retrieved-at", help="Actual archive retrieval time, with Z or numeric UTC offset.")
    importer.add_argument("--query-file", type=Path, help="Original ADQL query used to obtain this CSV.")
    args = parser.parse_args(argv)
    if args.command == "query":
        print(pilot_query(), end="")
        return 0
    try:
        output = args.output.resolve()
        if output == args.input.resolve() or (
            args.query_file and output == args.query_file.resolve()
        ):
            raise ValueError("Output must differ from both input CSV and query file.")
        raw = read_bounded(args.input, MAX_CSV_BYTES)
        query = read_bounded(args.query_file, MAX_QUERY_BYTES).decode("utf-8-sig") if args.query_file else None
        catalog = build_pilot_catalog(
            raw, input_kind=args.input_kind, retrieved_at_utc=args.retrieved_at, query_text=query,
        )
        write_catalog_new(output, catalog)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Gaia pilot import failed: {error}\n")
    report = catalog["report"]
    print(json.dumps({
        "output": str(output), "dataset_kind": catalog["dataset_kind"], "status": catalog["status"],
        "input_rows": report["input_rows"], "accepted_rows": report["accepted_rows"],
        "rejected_rows": report["rejected_rows"], "rejection_counts": report["rejection_counts"],
        "input_sha256": catalog["provenance"]["input_sha256"],
        "viewer_changed": False,
    }, indent=2))
    return 0 if catalog["sources"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
