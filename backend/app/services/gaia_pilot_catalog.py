"""Offline, bounded Gaia DR3 CSV ingestion. No database, renderer or network access."""
from __future__ import annotations

from collections import Counter
import csv
from dataclasses import asdict
import hashlib
import io
import json
from math import isfinite
from pathlib import Path
import re

from ..simulation_time import parse_utc_timestamp
from .stellar_coordinates import gaia_dr3_to_icrs_cartesian, parallax_mas_for_distance_ly

POLICY_ID = "ssv-gaia-dr3-pilot-v1"
RADIUS_LY = 100.0
MIN_PARALLAX_SNR = 20.0
MAX_RUWE = 1.4
MIN_VISIBILITY_PERIODS = 9
MAX_ROWS = 256
MAX_CSV_BYTES = 1024 * 1024
MAX_QUERY_BYTES = 16 * 1024
REQUIRED_COLUMNS = (
    "source_id", "ref_epoch", "ra", "dec", "parallax", "parallax_error",
    "astrometric_params_solved", "ruwe", "visibility_periods_used", "duplicated_source",
)
ARCHIVE_URL = "https://gea.esac.esa.int/archive/"
CREDITS_URL = "https://www.cosmos.esa.int/web/gaia/dr3-papers"
LIMITATIONS = [
    "Pilot source sample, not a complete 100-light-year census or consolidated stellar systems.",
    "Positions are at J2016.0 TCB; proper motion and radial velocity are not propagated.",
    "Raw inverse parallax; no zero-point correction, covariance or statistical distance inference.",
    "Formal parallax uncertainty excludes systematics; quality cuts do not guarantee accurate astrometry.",
    "Point-estimate radius selection can include sources whose formal uncertainty crosses the boundary.",
    "Quality cuts can preferentially exclude binaries, crowded sources and other real nearby objects.",
    "CSV/query origin is caller-declared, not independently authenticated by this offline importer.",
]


class RowRejected(ValueError):
    """A machine-readable first failing row-quality rule."""


def pilot_query() -> str:
    # Match the converter's 1e-9 ly numerical boundary slack, not an uncertainty cut.
    threshold = parallax_mas_for_distance_ly(RADIUS_LY + 1e-9)
    columns = ", ".join(REQUIRED_COLUMNS)
    return (
        f"SELECT TOP {MAX_ROWS} {columns}\n"
        "FROM gaiadr3.gaia_source\n"
        f"WHERE parallax >= {threshold:.17g}\n"
        "ORDER BY parallax DESC, source_id ASC\n"
    )


def _source_id(text: str) -> str:
    value = text.strip()
    # Never parse a 64-bit catalog ID through float/JavaScript Number.
    if not re.fullmatch(r"[1-9][0-9]{0,18}", value) or int(value) > 2**63 - 1:
        raise RowRejected("invalid_source_id")
    return value


def _number(row: dict, field: str) -> float:
    if not row[field].strip():
        raise RowRejected(f"missing_{field}")
    try:
        value = float(row[field])
    except ValueError as error:
        raise RowRejected(f"invalid_{field}") from error
    if not isfinite(value):
        raise RowRejected(f"nonfinite_{field}")
    return value


def _integer(row: dict, field: str) -> int:
    text = row[field].strip()
    if not re.fullmatch(r"[0-9]{1,5}", text):
        raise RowRejected(f"invalid_{field}")
    return int(text)


def _boolean(text: str, field: str) -> bool:
    value = text.strip().lower()
    if value in {"true", "t", "1"}:
        return True
    if value in {"false", "f", "0"}:
        return False
    raise RowRejected(f"invalid_{field}")


def _read_rows(raw_csv: bytes) -> tuple[list[str], list[tuple[int, dict]]]:
    if len(raw_csv) > MAX_CSV_BYTES:
        raise ValueError(f"CSV exceeds the {MAX_CSV_BYTES}-byte pilot limit.")
    try:
        reader = csv.DictReader(io.StringIO(raw_csv.decode("utf-8-sig"), newline=""), strict=True)
        columns = reader.fieldnames or []
        if len(columns) != len(set(columns)):
            raise ValueError("CSV has duplicate column names.")
        missing = set(REQUIRED_COLUMNS) - set(columns)
        if missing:
            raise ValueError("CSV is missing required columns: " + ", ".join(sorted(missing)))
        rows = []
        identifiers = set()
        for row in reader:
            if len(rows) == MAX_ROWS:
                raise ValueError(f"CSV exceeds the {MAX_ROWS}-row pilot limit; no rows were silently truncated.")
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"CSV column count differs at line {reader.line_num}.")
            try:
                identifier = _source_id(row["source_id"])
            except RowRejected:
                identifier = None
            if identifier is not None:
                if identifier in identifiers:
                    raise ValueError(f"Duplicate source_id {identifier}; refusing ambiguous input.")
                identifiers.add(identifier)
            rows.append((reader.line_num, row))
    except (UnicodeDecodeError, csv.Error) as error:
        raise ValueError("Expected a plain UTF-8 CSV export with a header and valid quoting.") from error
    if not rows:
        raise ValueError("CSV contains no data rows.")
    return columns, rows


def _convert_row(row: dict, *, synthetic: bool) -> dict:
    identifier = _source_id(row["source_id"])
    epoch = _number(row, "ref_epoch")
    if epoch != 2016.0:
        raise RowRejected("wrong_reference_epoch")
    solution = _integer(row, "astrometric_params_solved")
    if solution not in {31, 95}:
        raise RowRejected("unsupported_astrometric_solution")
    ra, dec = _number(row, "ra"), _number(row, "dec")
    if not 0 <= ra < 360:
        raise RowRejected("ra_out_of_range")
    if not -90 <= dec <= 90:
        raise RowRejected("dec_out_of_range")
    parallax, error = _number(row, "parallax"), _number(row, "parallax_error")
    if parallax <= 0:
        raise RowRejected("nonpositive_parallax")
    if error <= 0:
        raise RowRejected("nonpositive_parallax_error")
    snr = parallax / error
    if not isfinite(snr):
        raise RowRejected("unrepresentable_parallax_snr")
    if snr < MIN_PARALLAX_SNR:
        raise RowRejected("low_parallax_snr")
    ruwe = _number(row, "ruwe")
    if ruwe <= 0:
        raise RowRejected("nonpositive_ruwe")
    if ruwe > MAX_RUWE:
        raise RowRejected("high_ruwe")
    periods = _integer(row, "visibility_periods_used")
    if periods < MIN_VISIBILITY_PERIODS:
        raise RowRejected("too_few_visibility_periods")
    if _boolean(row["duplicated_source"], "duplicated_source"):
        raise RowRejected("gaia_duplicated_source_flag")
    try:
        position = gaia_dr3_to_icrs_cartesian(ra_deg=ra, dec_deg=dec, parallax_mas=parallax)
        # Invert p +/- formal sigma only; this is NOT a posterior confidence interval.
        lower = gaia_dr3_to_icrs_cartesian(
            ra_deg=ra, dec_deg=dec, parallax_mas=parallax + error,
        ).distance_ly
        upper = gaia_dr3_to_icrs_cartesian(
            ra_deg=ra, dec_deg=dec, parallax_mas=parallax - error,
        ).distance_ly
    except ValueError as failure:
        raise RowRejected("unrepresentable_position") from failure
    if not position.is_within(RADIUS_LY):
        raise RowRejected("outside_nominal_radius")
    return {
        "source_id": identifier,
        "designation": f"Synthetic test source {identifier}" if synthetic else f"Gaia DR3 {identifier}",
        "record_type": "synthetic_test_source" if synthetic else "gaia_dr3_source",
        "system_membership": "not_resolved",
        "astrometry": {
            "ra_deg": ra, "dec_deg": dec, "parallax_mas": parallax,
            "parallax_error_mas": error, "parallax_signal_to_noise": snr,
            "ruwe": ruwe, "visibility_periods_used": periods,
            "astrometric_params_solved": solution, "duplicated_source": False,
            "ref_epoch_julian_year_tcb": epoch,
        },
        "position": asdict(position),
        "distance_ly": position.distance_ly,
        "formal_parallax_only_distance_interval_ly": {"lower": lower, "upper": upper},
        "formal_interval_crosses_radius": lower <= RADIUS_LY <= upper,
        "data_quality": "synthetic_fixture" if synthetic else "quality_screened_inverse_parallax_estimate",
    }


def build_pilot_catalog(
    raw_csv: bytes, *, input_kind: str,
    retrieved_at_utc: str | None = None, query_text: str | None = None,
) -> dict:
    """Deterministic for identical input bytes, metadata and implementation."""
    if input_kind not in {"gaia-dr3", "synthetic-fixture"}:
        raise ValueError("Declare input_kind as gaia-dr3 or synthetic-fixture.")
    synthetic = input_kind == "synthetic-fixture"
    if synthetic:
        if retrieved_at_utc is not None or query_text is not None:
            raise ValueError("Synthetic fixtures must not claim archive retrieval/query provenance.")
        retrieved = None
    else:
        if not retrieved_at_utc:
            raise ValueError("Gaia imports require the actual source retrieval timestamp with UTC offset.")
        retrieved = parse_utc_timestamp(retrieved_at_utc).isoformat()
        if not query_text or len(query_text.encode("utf-8")) > MAX_QUERY_BYTES:
            raise ValueError("Gaia imports require the original bounded ADQL query (at most 16 KiB).")
        if not re.search(r"\bgaiadr3\.gaia_source\b", query_text, re.IGNORECASE):
            raise ValueError("The recorded query must identify gaiadr3.gaia_source.")
    columns, rows = _read_rows(raw_csv)
    if not synthetic and "ssv_test_fixture" in columns:
        raise ValueError("A marked synthetic fixture cannot be imported as genuine Gaia data.")
    if synthetic:
        if "ssv_test_fixture" not in columns or any(
            not _boolean(row["ssv_test_fixture"], "ssv_test_fixture") for _, row in rows
        ):
            raise ValueError("Synthetic CSV rows must explicitly set ssv_test_fixture=true.")

    sources, rejected = [], []
    for line, row in rows:
        try:
            sources.append(_convert_row(row, synthetic=synthetic))
        except RowRejected as error:
            try:
                identifier = _source_id(row["source_id"])
            except RowRejected:
                identifier = None
            rejected.append({"csv_line": line, "source_id": identifier, "reason": str(error)})
    sources.sort(key=lambda source: int(source["source_id"]))
    return {
        "schema_version": 1, "importer_version": POLICY_ID,
        "status": "ready" if sources else "empty",
        "dataset_kind": input_kind,
        "provenance": {
            "catalog": None if synthetic else "gaiadr3.gaia_source",
            "source_url": None if synthetic else ARCHIVE_URL,
            "source_retrieved_at_utc": retrieved,
            "source_verification": "synthetic_test_data" if synthetic else "caller_declared_local_export",
            "input_sha256": hashlib.sha256(raw_csv).hexdigest(),
            "input_bytes": len(raw_csv), "input_columns": columns,
            "adql_query": query_text,
            "query_sha256": hashlib.sha256(query_text.encode("utf-8")).hexdigest() if query_text else None,
            "credit": "SSV synthetic test fixture; not ESA observations" if synthetic else "ESA/Gaia/DPAC",
            "credits_and_citations_url": None if synthetic else CREDITS_URL,
        },
        "selection": {
            "policy_id": POLICY_ID, "radius_ly": RADIUS_LY,
            "radius_basis": "inverse_parallax_point_estimate", "numerical_slack_ly": 1e-9,
            "min_parallax_signal_to_noise": MIN_PARALLAX_SNR,
            "max_ruwe": MAX_RUWE, "min_visibility_periods_used": MIN_VISIBILITY_PERIODS,
            "accepted_astrometric_params_solved": [31, 95],
            "duplicated_source_must_be_false": True,
            "parallax_zero_point_correction": "not_applied",
            "maximum_input_rows": MAX_ROWS,
            "completeness": "bounded_input_sample_only",
        },
        "report": {
            "input_rows": len(rows), "accepted_rows": len(sources), "rejected_rows": len(rejected),
            "rejection_counts": dict(sorted(Counter(row["reason"] for row in rejected).items())),
            "rejection_rule": "first_failing_rule_per_row",
            "rejected": rejected,
        },
        "limitations": list(LIMITATIONS), "sources": sources,
    }


def read_bounded(path: Path, limit: int) -> bytes:
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{path.name} exceeds its {limit}-byte import limit.")
    return data


def write_catalog_new(path: Path, catalog: dict) -> None:
    """Never replace a previous artifact, including on validation/write failures."""
    payload = json.dumps(catalog, indent=2, sort_keys=True, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive create also protects against another process choosing this filename.
    stream = path.open("x", encoding="utf-8", newline="\n")
    try:
        with stream:
            stream.write(payload)
    except BaseException:
        path.unlink()  # Only the new artifact successfully created by this call.
        raise
