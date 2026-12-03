"""Explicit owner-run reference capture; never imported by the app or tests."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import urlopen

ENDPOINT = "https://ssd.jpl.nasa.gov/api/horizons.api"
# TDB epochs: 8.64 s inside either kernel boundary, J2000, and a recent date.
EPOCHS = ["2396752.5001", "2451545.0", "2460676.5", "2506352.4999"]
TARGETS = [10, 199, 299, 3, 399, 301, 4, 5, 6, 7, 8]


def capture(output: Path, raw_directory: Path) -> None:
    if output.exists():
        raise ValueError("Refusing to overwrite a reference fixture.")
    raw_directory.mkdir(parents=True, exist_ok=False)
    records = []
    for target in TARGETS:
        center = 0 if target == 10 else 10
        params = {
            "format": "json", "COMMAND": f"'{target}'", "CENTER": f"'500@{center}'",
            "EPHEM_TYPE": "'VECTORS'", "MAKE_EPHEM": "'YES'", "OBJ_DATA": "'NO'",
            "TLIST": "'" + ",".join(EPOCHS) + "'", "TLIST_TYPE": "'JD'",
            "TIME_TYPE": "'TDB'", "REF_SYSTEM": "'ICRF'", "REF_PLANE": "'ECLIPTIC'",
            "OUT_UNITS": "'KM-S'", "VEC_CORR": "'NONE'", "VEC_TABLE": "'2'",
            "CSV_FORMAT": "'YES'",
        }
        url = ENDPOINT + "?" + urlencode(params)
        with urlopen(url, timeout=60) as response:
            raw = response.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("Reference response exceeds the expected size limit.")
        (raw_directory / f"{target}.json").write_bytes(raw)
        payload = json.loads(raw)
        if payload.get("error"):
            raise ValueError(payload["error"])
        result = payload["result"]
        headers = [line.strip() for line in result.splitlines() if line.startswith(
            ("Target body name:", "Center body name:", "Reference frame :", "Output units", "Output type"),
        )]
        if not any(f"({target})" in line for line in headers if line.startswith("Target")):
            raise ValueError("Horizons returned the wrong target.")
        if not any(f"({center})" in line for line in headers if line.startswith("Center")):
            raise ValueError("Horizons returned the wrong center.")
        rows = []
        for row in csv.reader(io.StringIO(result.split("$$SOE")[1].split("$$EOE")[0].strip())):
            rows.append({
                "jd_tdb": row[0].strip(),
                "position_km": [float(value) for value in row[2:5]],
                "velocity_km_s": [float(value) for value in row[5:8]],
            })
        if len(rows) != len(EPOCHS):
            raise ValueError("Unexpected number of reference epochs.")
        records.append({
            "target_naif_id": target, "center_naif_id": center, "request_url": url,
            "parameters": params, "signature": payload.get("signature"),
            "source_headers": headers, "raw_sha256": sha256(raw).hexdigest(), "rows": rows,
        })
        print(f"Captured target {target}: {len(rows)} states", flush=True)
        time.sleep(1)  # Small sequential validation batch, never frame-by-frame retrieval.
    artifact = {
        "schema_version": 1, "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": ENDPOINT, "credit": "NASA/JPL Solar System Dynamics, Horizons",
        "timescale": "TDB", "reference_frame": "ECLIPJ2000",
        "position_unit": "kilometer", "velocity_unit": "kilometer per second",
        "corrections": "NONE (simultaneous geometric vectors)",
        "reference_model_note": "Horizons reports DE441; this independently checks DE440s, not identical-model bitwise equality.",
        "records": records,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(artifact, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Explicitly permit 11 JPL API requests.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--raw-directory", type=Path, required=True)
    args = parser.parse_args()
    if not args.fetch:
        parser.error("--fetch is required; no network request made")
    capture(args.output, args.raw_directory)
