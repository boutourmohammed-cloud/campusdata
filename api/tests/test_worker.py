"""Contrats CSV et worker sur PostgreSQL dédié et fichiers de data/.

Le temps est injecté pour les règles métier. Le test CLI utilise des dates
anciennes et le même interpréteur avec DATABASE_URL vers campus_test.
"""

import os
import subprocess
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from sqlalchemy.sql.dml import Insert

from app import worker
from app.database import SessionLocal
from app.ingestion import FileRejected, check_line, parse_csv
from app.models import Dataset, Ingestion, Measurement

UTC = timezone.utc
NOW = datetime(2026, 11, 16, tzinfo=UTC)
PAST = datetime(2026, 10, 5, 8, tzinfo=UTC)
HEADER = "room,measured_at,co2_ppm,temperature_c,humidity_pct\n"
DATA_DIR = Path(__file__).resolve().parents[2] / "data"
MIXED_ERRORS = [
    {"line": 5, "reason": "Invalid co2_ppm"},
    {"line": 6, "reason": "Invalid humidity_pct"},
    {"line": 7, "reason": "Invalid measured_at"},
    {"line": 8, "reason": "Invalid room"},
    {"line": 9, "reason": "measured_at in the future"},
    {"line": 10, "reason": "Invalid temperature_c"},
    {"line": 12, "reason": "Expected 5 columns"},
]


def fixture_bytes(name):
    path = DATA_DIR / name
    assert path.is_file(), f"Missing course CSV fixture: {path}"
    return path.read_bytes()


def create_worker_dataset(client, name="Worker dataset"):
    response = client.post("/api/datasets", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def enqueue(client, dataset_id, content, filename="sample.csv"):
    response = client.post(
        f"/api/datasets/{dataset_id}/ingestions", params={"filename": filename},
        content=content, headers={"Content-Type": "text/csv"},
    )
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "pending"
    return response.json()["id"]


def report(client, ingestion_id):
    response = client.get(f"/api/ingestions/{ingestion_id}")
    assert response.status_code == 200, response.text
    return response.json()


def measurement_count(dataset_id):
    with SessionLocal() as session:
        return session.scalar(select(func.count()).select_from(Measurement).where(
            Measurement.dataset_id == uuid.UUID(str(dataset_id))
        ))


def assert_success(data, *, total, accepted, rejected, duplicate):
    assert data["status"] == "succeeded"
    assert (data["rows_total"], data["rows_accepted"], data["rows_rejected"],
            data["rows_duplicate"]) == (total, accepted, rejected, duplicate)
    assert total == accepted + rejected + duplicate
    assert data["error_message"] is None
    assert data["started_at"].endswith("Z") and data["finished_at"].endswith("Z")
    started = datetime.fromisoformat(data["started_at"].replace("Z", "+00:00"))
    finished = datetime.fromisoformat(data["finished_at"].replace("Z", "+00:00"))
    assert started <= finished


def valid_csv(row_count, *, room="A101", start=PAST):
    rows = [HEADER]
    for index in range(row_count):
        stamp = (start + timedelta(seconds=index)).isoformat()
        rows.append(f"{room},{stamp},500,20.0,50.0\n")
    return "".join(rows).encode("utf-8")


def test_reference_file_is_persisted_and_second_deposit_is_idempotent(client):
    dataset_id = create_worker_dataset(client)
    content = fixture_bytes("mesures-salles-2026-10-05.csv")
    first = enqueue(client, dataset_id, content)
    assert worker.run_once(now=NOW) == 1
    assert_success(report(client, first), total=63, accepted=63, rejected=0, duplicate=0)
    assert measurement_count(dataset_id) == 63
    with SessionLocal() as session:
        total_co2 = session.scalar(select(func.sum(Measurement.co2_ppm)).where(
            Measurement.dataset_id == uuid.UUID(dataset_id)
        ))
        assert total_co2 == 46_504
        assert session.get(Ingestion, uuid.UUID(first)).status == "succeeded"
    assert client.get(f"/api/datasets/{dataset_id}").json()["measurement_count"] == 63
    rooms = client.get(f"/api/datasets/{dataset_id}/stats").json()["rooms"]
    assert [room["room"] for room in rooms] == ["A101", "A102", "B201"]
    assert [room["measurements"] for room in rooms] == [21, 21, 21]
    assert (rooms[0]["co2_avg"], rooms[0]["co2_min"], rooms[0]["co2_max"]) == (636.1, 430, 1092)
    assert rooms[1]["co2_max"] == 1304 and rooms[2]["co2_max"] == 1572

    second = enqueue(client, dataset_id, content, "second.csv")
    assert worker.run_once(now=NOW) == 1
    assert_success(report(client, second), total=63, accepted=0, rejected=0, duplicate=63)
    assert measurement_count(dataset_id) == 63
    with SessionLocal() as session:
        assert session.scalar(select(func.count()).select_from(Measurement).where(
            Measurement.ingestion_id == uuid.UUID(second)
        )) == 0
    assert worker.run_once(now=NOW) == 0


def test_mixed_file_has_exact_persisted_counters_and_error_locations(client):
    dataset_id = create_worker_dataset(client)
    ingestion_id = enqueue(client, dataset_id, fixture_bytes("mesures-avec-erreurs.csv"))
    assert worker.run_once(now=NOW) == 1
    result = report(client, ingestion_id)
    assert_success(result, total=12, accepted=4, rejected=7, duplicate=1)
    assert result["errors"] == MIXED_ERRORS
    assert measurement_count(dataset_id) == 4


@pytest.mark.parametrize("kind,reason", [
    ("bad-header", "Invalid header"),
    ("non-utf8", "File is not valid UTF-8"),
    ("no-data", "No data rows"),
    ("too-many", "Too many rows"),
])
def test_whole_file_rejection_adds_no_measurements(client, kind, reason):
    content = {
        "bad-header": lambda: fixture_bytes("en-tete-invalide.csv"),
        "non-utf8": lambda: b"\xff\xfe\x00",
        "no-data": lambda: (HEADER + "\n,, , ,\n").encode(),
        "too-many": lambda: valid_csv(10_001),
    }[kind]()
    with pytest.raises(FileRejected, match=f"^{reason}$"):
        parse_csv(content, now=NOW)
    dataset_id = create_worker_dataset(client)
    ingestion_id = enqueue(client, dataset_id, content)
    assert worker.run_once(now=NOW) == 1
    result = report(client, ingestion_id)
    assert result["status"] == "failed" and result["error_message"] == reason
    assert result["started_at"] is not None and result["finished_at"] is not None
    assert datetime.fromisoformat(result["started_at"].replace("Z", "+00:00")) <= (
        datetime.fromisoformat(result["finished_at"].replace("Z", "+00:00"))
    )
    assert measurement_count(dataset_id) == 0


def test_all_rejected_rows_are_counted_but_only_first_twenty_errors_are_saved(client):
    content = (HEADER + "A101,2026-10-05T08:00:00Z,1,20.0,50.0\n" * 30).encode()
    dataset_id = create_worker_dataset(client)
    ingestion_id = enqueue(client, dataset_id, content)
    assert worker.run_once(now=NOW) == 1
    result = report(client, ingestion_id)
    assert_success(result, total=30, accepted=0, rejected=30, duplicate=0)
    assert result["errors"] == [
        {"line": line, "reason": "Invalid co2_ppm"} for line in range(2, 22)
    ]
    assert measurement_count(dataset_id) == 0


def test_future_rule_uses_injected_time_and_includes_exact_five_minute_boundary():
    row = [" A101 ", "2030-01-01T00:00:00Z", "500", "20", "50"]
    with pytest.raises(ValueError, match="^measured_at in the future$"):
        check_line(row, now=NOW)
    accepted = check_line(row, now=datetime(2031, 1, 1, tzinfo=UTC))
    assert accepted["room"] == "A101"
    row[1] = (NOW + timedelta(minutes=5)).isoformat()
    assert check_line(row, now=NOW)["measured_at"] == NOW + timedelta(minutes=5)
    row[1] = (NOW + timedelta(minutes=5, microseconds=1)).isoformat()
    with pytest.raises(ValueError, match="^measured_at in the future$"):
        check_line(row, now=NOW)
    historical = parse_csv(fixture_bytes("mesures-salles-2026-10-05.csv"), now=NOW)
    assert historical.rows_total == 63 and historical.rows_rejected == 0


@pytest.mark.parametrize("values,reason", [
    (["A101", "bad-date"], "Expected 5 columns"),
    (["   ", "bad-date", "bad", "bad", "bad"], "Invalid room"),
    (["A101", "2026-10-05T08:00:00", "bad", "bad", "bad"], "Invalid measured_at"),
    (["A101", "2030-01-01T00:00:00Z", "bad", "bad", "bad"], "measured_at in the future"),
    (["A101", "2026-10-05T08:00:00Z", "612.5", "bad", "bad"], "Invalid co2_ppm"),
    (["A101", "2026-10-05T08:00:00Z", "500", "NaN", "bad"], "Invalid temperature_c"),
    (["A101", "2026-10-05T08:00:00Z", "500", "20", "inf"], "Invalid humidity_pct"),
])
def test_first_violated_quality_rule_produces_the_contract_reason(values, reason):
    with pytest.raises(ValueError, match=f"^{reason}$"):
        check_line(values, now=NOW)


@pytest.mark.parametrize("co2,temperature,humidity", [("250", "-30", "0"), ("10000", "60", "100")])
def test_numeric_limits_are_inclusive_and_timestamps_preserve_the_instant(co2, temperature, humidity):
    row = check_line([" A101 ", "2026-10-05T09:00:00+02:00", co2, temperature, humidity], now=NOW)
    assert row["room"] == "A101"
    assert row["measured_at"] == datetime(2026, 10, 5, 7, tzinfo=UTC)
    assert row["measured_at"].utcoffset() == timedelta(0)
    assert row["co2_ppm"] == int(co2)
    assert row["temperature_c"] == float(temperature) and row["humidity_pct"] == float(humidity)


def test_blank_records_are_ignored_without_renumbering_following_errors():
    content = (HEADER + "\n,, , ,\n"
               "A101,2026-10-05T08:00:00Z,500,20,50\n"
               "\nA102,2026-10-05T08:00:00Z,1,20,50\n").encode()
    result = parse_csv(content, now=NOW)
    assert result.rows_total == 2 and len(result.rows) == 1 and result.rows_rejected == 1
    assert result.errors == [{"line": 6, "reason": "Invalid co2_ppm"}]


def test_multiline_quoted_record_keeps_physical_error_line_numbers():
    content = (HEADER + '"A\n101",2026-10-05T08:00:00Z,500,20,50\n'
               "A102,2026-10-05T08:00:00Z,1,20,50\n").encode()
    result = parse_csv(content, now=NOW)
    assert result.rows_total == 2 and len(result.rows) == 1 and result.rows_rejected == 1
    assert result.rows[0]["room"] == "A\n101"
    assert result.errors == [{"line": 4, "reason": "Invalid co2_ppm"}]


def test_ten_thousand_rows_are_accepted_and_persisted(client):
    dataset_id = create_worker_dataset(client)
    content = valid_csv(10_000)
    assert len(content) < 1_048_576
    ingestion_id = enqueue(client, dataset_id, content)
    assert worker.run_once(now=NOW) == 1
    assert_success(report(client, ingestion_id), total=10_000, accepted=10_000,
                   rejected=0, duplicate=0)
    assert measurement_count(dataset_id) == 10_000


def test_failure_in_later_insert_chunk_rolls_back_earlier_chunk(client, monkeypatch):
    dataset_id = create_worker_dataset(client)
    ingestion_id = enqueue(client, dataset_id, valid_csv(1501))
    claimed = worker.claim_next()
    assert str(claimed.id) == ingestion_id
    original_execute = Session.execute
    observed = {"insert_calls": 0, "uncommitted_rows": 0}

    def fail_second_insert(session, statement, *args, **kwargs):
        if isinstance(statement, Insert) and statement.table.name == "measurements":
            observed["insert_calls"] += 1
            if observed["insert_calls"] == 2:
                observed["uncommitted_rows"] = original_execute(
                    session, select(func.count()).select_from(Measurement)
                ).scalar_one()
                raise RuntimeError("synthetic internal processing failure")
        return original_execute(session, statement, *args, **kwargs)

    monkeypatch.setattr(Session, "execute", fail_second_insert)
    worker.process(claimed, now=NOW)
    assert observed["insert_calls"] == 2 and observed["uncommitted_rows"] > 0
    result = report(client, ingestion_id)
    assert result["status"] == "failed" and result["error_message"] == "Processing error"
    assert "synthetic internal" not in str(result)
    assert measurement_count(dataset_id) == 0


def test_claim_skips_locked_oldest_row_and_never_reclaims_running_rows(client, monkeypatch):
    dataset_id = create_worker_dataset(client)
    oldest = enqueue(client, dataset_id, valid_csv(1), "oldest.csv")
    newer = enqueue(client, dataset_id, valid_csv(1), "newer.csv")
    with SessionLocal() as session:
        session.get(Ingestion, uuid.UUID(oldest)).created_at = PAST
        session.get(Ingestion, uuid.UUID(newer)).created_at = PAST + timedelta(seconds=1)
        session.commit()

    def bounded_session():
        session = SessionLocal()
        # A broken implementation must fail quickly instead of waiting on our lock.
        session.execute(text("SET LOCAL lock_timeout = '750ms'"))
        session.execute(text("SET LOCAL statement_timeout = '2s'"))
        return session

    monkeypatch.setattr(worker, "SessionLocal", bounded_session)
    with SessionLocal() as owner_session:
        owned = owner_session.scalars(select(Ingestion).where(
            Ingestion.id == uuid.UUID(oldest)
        ).with_for_update()).one()
        claimed = worker.claim_next()
        assert claimed is not None and str(claimed.id) == newer
        assert claimed.status == "running" and claimed.started_at is not None
        assert worker.claim_next() is None  # oldest locked; newer already running
        owned.status = "running"
        owned.started_at = datetime.now(UTC)
        owner_session.commit()
    assert worker.claim_next() is None
    assert report(client, oldest)["status"] == "running"
    assert report(client, newer)["status"] == "running"


def test_deletion_after_claim_does_not_crash_processing(client):
    dataset_id = create_worker_dataset(client)
    ingestion_id = enqueue(client, dataset_id, valid_csv(1))
    claimed = worker.claim_next()
    assert str(claimed.id) == ingestion_id
    assert client.delete(f"/api/datasets/{dataset_id}").status_code == 204
    worker.process(claimed, now=NOW)
    assert client.get(f"/api/ingestions/{ingestion_id}").status_code == 404
    assert measurement_count(dataset_id) == 0
    assert worker.run_once(now=NOW) == 0


def test_deletion_before_failure_report_does_not_crash_processing(client, monkeypatch):
    dataset_id = create_worker_dataset(client)
    ingestion_id = enqueue(client, dataset_id, valid_csv(1))
    claimed = worker.claim_next()

    def delete_then_reject(content, now):
        with SessionLocal() as session:
            session.delete(session.get(Dataset, uuid.UUID(dataset_id)))
            session.commit()
        raise FileRejected("Invalid header")

    monkeypatch.setattr(worker, "parse_csv", delete_then_reject)
    worker.process(claimed, now=NOW)
    assert client.get(f"/api/ingestions/{ingestion_id}").status_code == 404
    assert measurement_count(dataset_id) == 0


def test_retry_failed_file_is_reprocessed_with_a_new_result(client):
    dataset_id = create_worker_dataset(client)
    ingestion_id = enqueue(client, dataset_id, fixture_bytes("en-tete-invalide.csv"))
    assert worker.run_once(now=NOW) == 1
    assert report(client, ingestion_id)["status"] == "failed"
    retried = client.post(f"/api/ingestions/{ingestion_id}/retry")
    assert retried.status_code == 200 and retried.json()["status"] == "pending"
    assert retried.json()["started_at"] is None and retried.json()["error_message"] is None
    assert worker.run_once(now=NOW) == 1
    result = report(client, ingestion_id)
    assert result["status"] == "failed" and result["error_message"] == "Invalid header"
    assert result["started_at"] is not None and result["finished_at"] is not None
    assert measurement_count(dataset_id) == 0


def test_cli_once_drains_pending_queue_and_terminates_successfully(client):
    dataset_id = create_worker_dataset(client)
    # Dates far in the past make this real CLI test independent of the host clock.
    first = enqueue(client, dataset_id, valid_csv(1, room="A101",
                    start=datetime(2000, 1, 1, tzinfo=UTC)), "first.csv")
    failed = enqueue(client, dataset_id, b"\xff\xfe", "invalid.csv")
    last = enqueue(client, dataset_id, valid_csv(1, room="A102",
                   start=datetime(2000, 1, 1, tzinfo=UTC)), "last.csv")
    completed = subprocess.run(
        [sys.executable, "-m", "app.worker", "--once"],
        cwd=Path(worker.__file__).resolve().parents[1], env=os.environ.copy(),
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr[-2000:]
    assert report(client, first)["status"] == "succeeded"
    assert report(client, failed)["status"] == "failed"
    assert report(client, last)["status"] == "succeeded"
    assert measurement_count(dataset_id) == 2
    with SessionLocal() as session:
        assert session.scalar(select(func.count()).select_from(Ingestion).where(
            Ingestion.status.in_(("pending", "running"))
        )) == 0
