import csv
import hashlib
import io
import json
from pathlib import Path
import socket

import pytest

from app.import_gaia_pilot import main
from app.services.gaia_pilot_catalog import (
    MAX_CSV_BYTES, MAX_ROWS, REQUIRED_COLUMNS, build_pilot_catalog,
    pilot_query, read_bounded, write_catalog_new,
)
from app.services.stellar_coordinates import parallax_mas_for_distance_ly

FIXTURE = Path(__file__).parent / "fixtures/gaia_dr3_synthetic.csv"


def row(**changes):
    result = dict(
        source_id="9007199254740993", ref_epoch="2016.0", ra="0", dec="0",
        parallax="100", parallax_error="1", astrometric_params_solved="31",
        ruwe="1", visibility_periods_used="12", duplicated_source="false",
    )
    result.update({key: str(value) for key, value in changes.items()})
    return result


def csv_bytes(*rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=REQUIRED_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def build(raw):
    # Generated rows are test inputs only, never saved as genuine archive data.
    return build_pilot_catalog(
        raw, input_kind="gaia-dr3",
        retrieved_at_utc="2026-09-20T12:00:00Z", query_text=pilot_query(),
    )


def test_explicit_synthetic_fixture_and_rejection_audit():
    result = build_pilot_catalog(FIXTURE.read_bytes(), input_kind="synthetic-fixture")
    assert result["dataset_kind"] == "synthetic-fixture"
    assert result["provenance"]["catalog"] is None
    assert result["provenance"]["source_url"] is None
    assert result["provenance"]["source_retrieved_at_utc"] is None
    assert result["report"]["input_rows"] == 8
    assert result["report"]["accepted_rows"] == 2
    assert result["report"]["rejected_rows"] == 6
    assert result["report"]["rejection_counts"] == {
        "low_parallax_snr": 1, "high_ruwe": 1, "gaia_duplicated_source_flag": 1,
        "outside_nominal_radius": 1, "nonpositive_parallax": 1, "wrong_reference_epoch": 1,
    }
    first, boundary = result["sources"]
    assert first["designation"].startswith("Synthetic test source ")
    assert first["position"]["x_ly"] == pytest.approx(3.261563777167433)
    assert first["position"]["reference_frame"] == "ICRS"
    assert first["position"]["reference_epoch"] == "J2016.0"
    assert first["position"]["origin"] == "solar_system_barycenter"
    assert boundary["distance_ly"] == pytest.approx(100, abs=1e-12)
    assert boundary["formal_interval_crosses_radius"]
    bounds = boundary["formal_parallax_only_distance_interval_ly"]
    assert bounds["lower"] < 100 < bounds["upper"]


def test_deterministic_output_and_lossless_long_identifiers():
    raw = csv_bytes(row(source_id="9007199254740995"), row(source_id="9007199254740993"))
    result = build(raw)
    assert result == build(raw)
    assert [item["source_id"] for item in result["sources"]] == [
        "9007199254740993", "9007199254740995",
    ]
    assert result["provenance"]["input_sha256"] == hashlib.sha256(raw).hexdigest()
    assert result["provenance"]["query_sha256"] == hashlib.sha256(pilot_query().encode()).hexdigest()
    assert result["provenance"]["source_retrieved_at_utc"] == "2026-09-20T12:00:00+00:00"
    assert result["provenance"]["source_verification"] == "caller_declared_local_export"
    assert result["selection"]["completeness"] == "bounded_input_sample_only"
    assert result["sources"][0]["system_membership"] == "not_resolved"
    assert '"source_id": "9007199254740993"' in json.dumps(result, allow_nan=False)
    reordered = build(csv_bytes(row(source_id="9007199254740993"), row(source_id="9007199254740995")))
    assert result["sources"] == reordered["sources"]
    assert result["provenance"]["input_sha256"] != reordered["provenance"]["input_sha256"]


@pytest.mark.parametrize("field,value,reason", [
    ("source_id", "9.007199254740993e15", "invalid_source_id"),
    ("source_id", "9007199254740993.0", "invalid_source_id"),
    ("source_id", "9223372036854775808", "invalid_source_id"),
    ("source_id", "0", "invalid_source_id"),
    ("source_id", "0123", "invalid_source_id"),
    ("parallax", "0", "nonpositive_parallax"),
    ("parallax", "-20", "nonpositive_parallax"),
    ("parallax", "NaN", "nonfinite_parallax"),
    ("parallax", "inf", "nonfinite_parallax"),
    ("parallax", "", "missing_parallax"),
    ("parallax", "not measured", "invalid_parallax"),
    ("parallax_error", "0", "nonpositive_parallax_error"),
    ("parallax_error", "-1", "nonpositive_parallax_error"),
    ("parallax_error", "inf", "nonfinite_parallax_error"),
    ("parallax_error", "", "missing_parallax_error"),
    ("parallax_error", "5.00001", "low_parallax_snr"),
    ("parallax_error", "5e-324", "unrepresentable_parallax_snr"),
    ("ruwe", "1.400001", "high_ruwe"),
    ("ruwe", "0", "nonpositive_ruwe"),
    ("ruwe", "nan", "nonfinite_ruwe"),
    ("ruwe", "", "missing_ruwe"),
    ("visibility_periods_used", "8", "too_few_visibility_periods"),
    ("visibility_periods_used", "9.5", "invalid_visibility_periods_used"),
    ("visibility_periods_used", "", "invalid_visibility_periods_used"),
    ("duplicated_source", "true", "gaia_duplicated_source_flag"),
    ("duplicated_source", "", "invalid_duplicated_source"),
    ("duplicated_source", "no", "invalid_duplicated_source"),
    ("ref_epoch", "2015.5", "wrong_reference_epoch"),
    ("ref_epoch", "2016.00001", "wrong_reference_epoch"),
    ("ref_epoch", "nan", "nonfinite_ref_epoch"),
    ("astrometric_params_solved", "3", "unsupported_astrometric_solution"),
    ("astrometric_params_solved", "31.0", "invalid_astrometric_params_solved"),
    ("ra", "360", "ra_out_of_range"),
    ("ra", "-0.1", "ra_out_of_range"),
    ("ra", "inf", "nonfinite_ra"),
    ("dec", "90.1", "dec_out_of_range"),
    ("dec", "-90.1", "dec_out_of_range"),
    ("dec", "nan", "nonfinite_dec"),
])
def test_quality_rules_fail_closed(field, value, reason):
    result = build(csv_bytes(row(**{field: value})))
    assert result["status"] == "empty"
    assert result["sources"] == []
    assert result["report"]["rejection_counts"] == {reason: 1}
    assert result["report"]["rejected"][0]["csv_line"] == 2


@pytest.mark.parametrize("solution", [31, 95])
@pytest.mark.parametrize("false_value", ["false", "False", "f", "0"])
def test_quality_threshold_equality_and_boolean_encoding(solution, false_value):
    result = build(csv_bytes(row(
        parallax_error=5, ruwe=1.4, visibility_periods_used=9,
        astrometric_params_solved=solution, duplicated_source=false_value,
    )))
    assert len(result["sources"]) == 1
    assert result["sources"][0]["astrometry"]["parallax_signal_to_noise"] == pytest.approx(20)
    assert not result["sources"][0]["formal_interval_crosses_radius"]


def test_converter_is_reused_without_axis_swaps():
    result = build(csv_bytes(row(ra=90, dec=0, parallax=1000)))
    position = result["sources"][0]["position"]
    assert position["x_ly"] == pytest.approx(0, abs=1e-14)
    assert position["y_ly"] == pytest.approx(3.261563777167433)
    assert position["z_ly"] == pytest.approx(0, abs=1e-14)


@pytest.mark.parametrize("distance,expected", [(100, 1), (100 + 0.5e-9, 1), (100.000001, 0)])
def test_radius_cut_and_numerical_slack(distance, expected):
    result = build(csv_bytes(row(parallax=parallax_mas_for_distance_ly(distance), parallax_error=0.1)))
    assert len(result["sources"]) == expected


def test_error_interval_inverts_formal_parallax_not_a_symmetric_distance_error():
    source = build(csv_bytes(row(parallax=100, parallax_error=5)))["sources"][0]
    interval = source["formal_parallax_only_distance_interval_ly"]
    assert interval["lower"] == pytest.approx(1000 / 105 * 3.261563777167433)
    assert interval["upper"] == pytest.approx(1000 / 95 * 3.261563777167433)
    assert source["distance_ly"] - interval["lower"] != pytest.approx(interval["upper"] - source["distance_ly"])


def test_rejections_are_one_per_row_in_fixed_priority_order():
    report = build(csv_bytes(row(parallax=-1, ruwe=8)))["report"]
    assert report["rejection_counts"] == {"nonpositive_parallax": 1}
    assert sum(report["rejection_counts"].values()) == report["rejected_rows"]


@pytest.mark.parametrize("damage", ["missing", "duplicate", "extra-cell", "short-row", "bad-quote", "non-utf8", "no-rows"])
def test_malformed_files_do_not_produce_an_artifact(damage):
    raw = csv_bytes(row())
    if damage == "missing":
        raw = raw.replace(b"parallax_error", b"other")
    elif damage == "duplicate":
        raw = raw.replace(b"parallax_error", b"parallax")
    elif damage == "extra-cell":
        raw = raw.rstrip() + b",extra\n"
    elif damage == "short-row":
        raw = raw.rsplit(b",", 1)[0] + b"\n"
    elif damage == "bad-quote":
        raw = raw.split(b"\n")[0] + b'\n"unterminated'
    elif damage == "non-utf8":
        raw += b"\xff"
    else:
        raw = raw.split(b"\n")[0] + b"\n"
    with pytest.raises(ValueError):
        build(raw)


def test_bom_and_null_values_are_handled_explicitly():
    assert build(b"\xef\xbb\xbf" + csv_bytes(row()))["status"] == "ready"
    assert build(csv_bytes(row(ruwe="null")))["report"]["rejection_counts"] == {"invalid_ruwe": 1}


def test_duplicate_ids_are_not_arbitrarily_merged():
    with pytest.raises(ValueError, match="Duplicate source_id"):
        build(csv_bytes(row(), row(ra=90)))


def test_bounds_prevent_silent_truncation_and_unbounded_input(tmp_path):
    raw = csv_bytes(*(row(source_id=str(9007199254740993 + n)) for n in range(MAX_ROWS + 1)))
    with pytest.raises(ValueError, match="row pilot limit"):
        build(raw)
    with pytest.raises(ValueError, match="byte pilot limit"):
        build(b"x" * (MAX_CSV_BYTES + 1))
    path = tmp_path / "large.csv"
    path.write_bytes(b"x" * (MAX_CSV_BYTES + 1))
    with pytest.raises(ValueError, match="byte import limit"):
        read_bounded(path, MAX_CSV_BYTES)


@pytest.mark.parametrize("timestamp", [None, "", "2026-09-20T12:00:00", "not a date"])
def test_real_import_requires_unambiguous_retrieval_time(timestamp):
    with pytest.raises(ValueError):
        build_pilot_catalog(csv_bytes(row()), input_kind="gaia-dr3",
                            retrieved_at_utc=timestamp, query_text=pilot_query())


def test_retrieval_time_normalizes_to_utc():
    result = build_pilot_catalog(csv_bytes(row()), input_kind="gaia-dr3",
                                retrieved_at_utc="2026-09-20T08:00:00-04:00", query_text=pilot_query())
    assert result["provenance"]["source_retrieved_at_utc"] == "2026-09-20T12:00:00+00:00"


@pytest.mark.parametrize("query", [None, "", "SELECT * FROM gaiadr2.gaia_source", "x" * 16385])
def test_real_import_requires_recorded_dr3_query(query):
    with pytest.raises(ValueError):
        build_pilot_catalog(csv_bytes(row()), input_kind="gaia-dr3",
                            retrieved_at_utc="2026-09-20T12:00:00Z", query_text=query)


def test_synthetic_records_cannot_be_accidentally_relabeled_as_esa_observations():
    with pytest.raises(ValueError, match="synthetic fixture"):
        build(FIXTURE.read_bytes())
    with pytest.raises(ValueError, match="explicitly set"):
        build_pilot_catalog(csv_bytes(row()), input_kind="synthetic-fixture")
    with pytest.raises(ValueError, match="must not claim"):
        build_pilot_catalog(FIXTURE.read_bytes(), input_kind="synthetic-fixture",
                            retrieved_at_utc="2026-09-20T12:00:00Z")
    with pytest.raises(ValueError, match="Declare input_kind"):
        build_pilot_catalog(csv_bytes(row()), input_kind="unknown")


def test_query_is_bounded_and_records_radius_without_hiding_quality_rejections():
    query = pilot_query()
    assert query.startswith("SELECT TOP 256 ")
    assert "FROM gaiadr3.gaia_source" in query
    assert "ORDER BY parallax DESC, source_id ASC" in query
    threshold = float(query.split("WHERE parallax >= ")[1].splitlines()[0])
    assert threshold == pytest.approx(parallax_mas_for_distance_ly(100 + 1e-9), rel=1e-14)
    for column in REQUIRED_COLUMNS:
        assert column in query
    assert "AND ruwe" not in query  # Local report accounts for quality exclusions.


def test_new_artifact_bytes_are_repeatable_and_existing_files_are_protected(tmp_path):
    artifact = build_pilot_catalog(FIXTURE.read_bytes(), input_kind="synthetic-fixture")
    first, second = tmp_path / "one.json", tmp_path / "two.json"
    write_catalog_new(first, artifact)
    write_catalog_new(second, artifact)
    assert first.read_bytes() == second.read_bytes()
    original = first.read_bytes()
    with pytest.raises(FileExistsError):
        write_catalog_new(first, {"different": True})
    assert first.read_bytes() == original
    bad = tmp_path / "nonfinite.json"
    with pytest.raises(ValueError):
        write_catalog_new(bad, {"bad": float("nan")})
    assert not bad.exists()


def test_cli_offline_proof_no_overwrite_and_no_input_mutation(tmp_path, monkeypatch, capsys):
    def no_network(*args, **kwargs):
        raise AssertionError("Offline importer attempted network access")
    monkeypatch.setattr(socket, "socket", no_network)
    before = FIXTURE.read_bytes()
    output = tmp_path / "fixture-artifact.json"
    args = ["import", "--input", str(FIXTURE), "--output", str(output),
            "--input-kind", "synthetic-fixture"]
    assert main(args) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["accepted_rows"] == 2 and not summary["viewer_changed"]
    original = output.read_bytes()
    with pytest.raises(SystemExit) as failure:
        main(args)
    assert failure.value.code == 1
    assert "failed" in capsys.readouterr().err
    assert FIXTURE.read_bytes() == before and output.read_bytes() == original
    assert main(["query"]) == 0
    assert capsys.readouterr().out == pilot_query()


def test_cli_missing_input_or_metadata_never_creates_output(tmp_path):
    output = tmp_path / "out.json"
    with pytest.raises(SystemExit) as error:
        main(["import", "--input", str(tmp_path / "missing.csv"), "--output", str(output),
              "--input-kind", "gaia-dr3"])
    assert error.value.code == 1
    assert not output.exists()


def test_cli_records_real_input_provenance_and_refuses_input_output_alias(tmp_path, capsys):
    # Pure synthetic row in a temporary test file; no production catalog is created.
    csv_path, query_path, output = tmp_path / "input.csv", tmp_path / "query.adql", tmp_path / "out.json"
    csv_path.write_bytes(csv_bytes(row()))
    query_path.write_text(pilot_query(), encoding="utf-8")
    args = ["import", "--input", str(csv_path), "--output", str(output), "--input-kind", "gaia-dr3",
            "--retrieved-at", "2026-09-20T12:00:00Z", "--query-file", str(query_path)]
    assert main(args) == 0
    catalog = json.loads(output.read_text())
    assert catalog["provenance"]["adql_query"] == query_path.read_bytes().decode("utf-8")
    assert catalog["report"]["accepted_rows"] == 1
    assert catalog["sources"][0]["record_type"] == "gaia_dr3_source"
    original = csv_path.read_bytes()
    args[args.index("--output") + 1] = str(csv_path)
    with pytest.raises(SystemExit):
        main(args)
    assert csv_path.read_bytes() == original
    assert "Output must differ" in capsys.readouterr().err


def test_empty_result_remains_explicit_and_cli_returns_failure(tmp_path, capsys):
    path = tmp_path / "rejected.csv"
    raw = FIXTURE.read_text().splitlines()
    path.write_text(raw[0] + "\n" + raw[3] + "\n", encoding="utf-8")
    output = tmp_path / "empty.json"
    assert main(["import", "--input", str(path), "--output", str(output),
                 "--input-kind", "synthetic-fixture"]) == 1
    assert json.loads(output.read_text())["sources"] == []
    assert json.loads(capsys.readouterr().out)["status"] == "empty"
