"""Contrats HTTP et persistance PostgreSQL de CampusData.

conftest.py refuse toute base autre que campus_test avant la collecte,
puis isole chaque scénario. Les assertions relisent les données persistées.
"""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from psycopg.errors import CheckViolation
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import SessionLocal, engine
from app.models import Dataset, Ingestion, Measurement

UTC = timezone.utc
T0 = datetime(2026, 10, 5, 8, tzinfo=UTC)
def counts():
    with SessionLocal() as session:
        return {
            model.__tablename__: session.scalar(select(func.count()).select_from(model))
            for model in (Dataset, Ingestion, Measurement)
        }


def create_dataset(client, name="Checkpoint dataset", **fields):
    response = client.post("/api/datasets", json={"name": name, **fields})
    assert response.status_code == 201, response.text
    return response.json()


def test_swagger_schema_exposes_the_new_api_operations(client):
    """The next user-facing step relies on Swagger rendering these routes."""
    response = client.get("/openapi.json")
    assert response.status_code == 200, response.text
    paths = response.json()["paths"]
    expected = {
        "/api/datasets": {"get", "post"},
        "/api/datasets/{dataset_id}": {"get", "delete"},
        "/api/datasets/{dataset_id}/ingestions": {"get", "post"},
        "/api/datasets/{dataset_id}/stats": {"get"},
        "/api/ingestions/{ingestion_id}": {"get"},
        "/api/ingestions/{ingestion_id}/retry": {"post"},
    }
    for path, methods in expected.items():
        assert methods <= paths[path].keys()
    assert "201" in paths["/api/datasets"]["post"]["responses"]


def upload(client, dataset_id, *, content=b"raw CSV bytes", filename="sample.csv", mime="text/csv"):
    return client.post(
        f"/api/datasets/{dataset_id}/ingestions",
        params={} if filename is None else {"filename": filename},
        content=content,
        headers={} if mime is None else {"Content-Type": mime},
    )


def seed_ingestion(dataset_id, *, status="succeeded", created_at=T0, **fields):
    values = {
        "dataset_id": uuid.UUID(str(dataset_id)),
        "filename": "seeded.csv",
        "content": b"controlled fixture; not parsed by a worker",
        "status": status,
        "created_at": created_at,
    }
    values.update(fields)
    with SessionLocal() as session:
        row = Ingestion(**values)
        session.add(row)
        session.commit()
        return row.id


def ingestion_snapshot(ingestion_id):
    # A fresh session proves persisted state, including content excluded by HTTP.
    with SessionLocal() as session:
        row = session.get(Ingestion, uuid.UUID(str(ingestion_id)))
        assert row is not None
        return {column.name: getattr(row, column.name) for column in Ingestion.__table__.columns}


def seed_measurements(client):
    primary = create_dataset(client, "Measured dataset")
    other = create_dataset(client, "Unrelated dataset")
    primary_ingestion = seed_ingestion(
        primary["id"], rows_total=6, rows_accepted=6, rows_rejected=0, rows_duplicate=0
    )
    other_ingestion = seed_ingestion(
        other["id"], rows_total=1, rows_accepted=1, rows_rejected=0, rows_duplicate=0
    )
    samples = [
        ("A101", 0, 400, "19.0", "40.0"),
        ("A101", 1, 700, "20.5", "50.0"),
        ("A101", 2, 1000, "22.0", "60.0"),
        ("A102", 1, 610, "21.2", "47.4"),
        ("B201", 0, 500, "18.0", "45.0"),
        ("B201", 3, 800, "22.0", "55.0"),
    ]
    with SessionLocal() as session:
        for room, hour, co2, temperature, humidity in samples:
            session.add(Measurement(
                dataset_id=uuid.UUID(primary["id"]), ingestion_id=primary_ingestion,
                room=room, measured_at=T0 + timedelta(hours=hour), co2_ppm=co2,
                temperature_c=Decimal(temperature), humidity_pct=Decimal(humidity),
            ))
        # Same room/time in another dataset must not affect the primary stats.
        session.add(Measurement(
            dataset_id=uuid.UUID(other["id"]), ingestion_id=other_ingestion,
            room="A101", measured_at=T0 + timedelta(hours=1), co2_ppm=9999,
            temperature_c=Decimal("25.0"), humidity_pct=Decimal("75.0"),
        ))
        session.commit()
    return primary, other, primary_ingestion, other_ingestion


def test_dataset_defaults_normalization_and_committed_readback(client):
    before = datetime.now(UTC)
    created = create_dataset(client, "  Salles B  ")
    after = datetime.now(UTC)
    assert uuid.UUID(created["id"]).version == 4
    assert created["name"] == "Salles B"
    assert created["owner"] == "Équipe"
    assert created["description"] is None
    assert created["measurement_count"] == 0
    assert created["created_at"].endswith("Z")
    assert before <= datetime.fromisoformat(created["created_at"].replace("Z", "+00:00")) <= after
    assert client.get(f"/api/datasets/{created['id']}").json() == created
    with SessionLocal() as session:
        row = session.get(Dataset, uuid.UUID(created["id"]))
        assert row.name == "Salles B"
        assert row.owner == "Équipe"


@pytest.mark.parametrize("payload", [
    {}, {"name": None}, {"name": "   "}, {"name": "ab"}, {"name": "x" * 121},
    {"name": "Valid", "owner": None}, {"name": "Valid", "owner": "   "},
    {"name": "Valid", "owner": "a"}, {"name": "Valid", "owner": "x" * 61},
    {"name": "Valid", "description": "x" * 2001},
    {"name": "Valid", "id": str(uuid.UUID(int=1))},
    {"name": "Valid", "created_at": None},
    {"name": "Valid", "measurement_count": 0},
    {"name": "Valid", "status": "pending"},
])
def test_invalid_dataset_input_never_creates_a_row(client, payload):
    response = client.post("/api/datasets", json=payload)
    assert response.status_code == 422, response.text
    assert isinstance(response.json()["detail"], list)
    assert counts() == {"datasets": 0, "ingestions": 0, "measurements": 0}


def test_dataset_valid_boundaries_and_description_preservation(client):
    minimum = create_dataset(client, "  abc  ", owner="  XY  ", description="  ")
    assert minimum["name"] == "abc" and minimum["owner"] == "XY"
    assert minimum["description"] == "  "
    maximum = create_dataset(client, "n" * 120, owner="o" * 60, description="d" * 2000)
    assert len(maximum["name"]) == 120 and len(maximum["description"]) == 2000


def test_duplicate_name_rolls_back_and_next_creation_succeeds(client):
    first = create_dataset(client, "Unique name")
    response = client.post("/api/datasets", json={"name": "  Unique name  "})
    assert response.status_code == 409
    assert response.json() == {"detail": "Dataset name already exists"}
    assert counts()["datasets"] == 1
    assert client.get(f"/api/datasets/{first['id']}").json() == first
    create_dataset(client, "Another name")
    assert counts()["datasets"] == 2


def test_dataset_list_empty_then_newest_first(client):
    response = client.get("/api/datasets")
    assert response.status_code == 200 and response.json() == []
    older = create_dataset(client, "Older dataset")
    newer = create_dataset(client, "Newer dataset")
    with SessionLocal() as session:
        session.get(Dataset, uuid.UUID(older["id"])).created_at = T0
        session.get(Dataset, uuid.UUID(newer["id"])).created_at = T0 + timedelta(hours=1)
        session.commit()
    rows = client.get("/api/datasets").json()
    assert [row["id"] for row in rows] == [newer["id"], older["id"]]
    assert [row["measurement_count"] for row in rows] == [0, 0]


def test_missing_and_malformed_resource_ids(client):
    routes = [
        ("GET", "/api/datasets/{id}", "Dataset not found"),
        ("DELETE", "/api/datasets/{id}", "Dataset not found"),
        ("GET", "/api/datasets/{id}/ingestions", "Dataset not found"),
        ("GET", "/api/datasets/{id}/stats", "Dataset not found"),
        ("GET", "/api/ingestions/{id}", "Ingestion not found"),
        ("POST", "/api/ingestions/{id}/retry", "Ingestion not found"),
    ]
    missing_id = str(uuid.uuid4())
    for method, path, detail in routes:
        missing = client.request(method, path.format(id=missing_id))
        assert missing.status_code == 404, (path, missing.text)
        assert missing.json() == {"detail": detail}
        malformed = client.request(method, path.format(id="not-a-uuid"))
        assert malformed.status_code == 422, (path, malformed.text)
    assert counts() == {"datasets": 0, "ingestions": 0, "measurements": 0}


def test_upload_stores_raw_bytes_and_exposes_only_public_pending_fields(client):
    dataset = create_dataset(client)
    raw = b"\xff\xfe\x00raw non-UTF-8 bytes are the worker's responsibility"
    response = upload(client, dataset["id"], content=raw)
    assert response.status_code == 202, response.text
    data = response.json()
    assert response.headers["Location"] == f"/api/ingestions/{data['id']}"
    assert data["dataset_id"] == dataset["id"] and data["filename"] == "sample.csv"
    assert data["status"] == "pending" and data["errors"] == []
    for field in ("rows_total", "rows_accepted", "rows_rejected", "rows_duplicate",
                  "error_message", "started_at", "finished_at"):
        assert data[field] is None
    assert "content" not in data
    assert data["created_at"].endswith("Z")
    assert client.get(response.headers["Location"]).json() == data
    assert client.get(f"/api/datasets/{dataset['id']}/ingestions").json() == [data]
    assert ingestion_snapshot(data["id"])["content"] == raw
    assert counts() == {"datasets": 1, "ingestions": 1, "measurements": 0}


@pytest.mark.parametrize("mime", ["text/csv", "text/csv; charset=utf-8", "TEXT/CSV"])
def test_csv_media_type_accepts_parameters_and_case_variation(client, mime):
    dataset = create_dataset(client)
    assert upload(client, dataset["id"], mime=mime).status_code == 202
    assert counts()["ingestions"] == 1


@pytest.mark.parametrize("options,expected", [
    ({"mime": "application/json"}, 415),
    ({"mime": "text/csvx"}, 415),
    ({"mime": None}, 415),
    ({"content": b""}, 422),
    ({"content": b"x" * 1_048_577}, 413),
    ({"filename": None}, 422),
    ({"filename": ""}, 422),
    ({"filename": "folder/file.csv"}, 422),
    ({"filename": "folder\\file.csv"}, 422),
    ({"filename": "f" * 256}, 422),
])
def test_invalid_upload_never_creates_an_ingestion(client, options, expected):
    dataset = create_dataset(client)
    response = upload(client, dataset["id"], **options)
    assert response.status_code == expected, response.text
    assert counts() == {"datasets": 1, "ingestions": 0, "measurements": 0}


def test_upload_size_and_filename_upper_boundaries(client):
    dataset = create_dataset(client)
    response = upload(client, dataset["id"], content=b"x" * 1_048_576, filename="f" * 255)
    assert response.status_code == 202, response.text
    assert len(ingestion_snapshot(response.json()["id"])["content"]) == 1_048_576


def test_upload_missing_dataset_and_validation_precedes_lookup(client):
    missing_id = str(uuid.uuid4())
    assert upload(client, missing_id).status_code == 404
    assert upload(client, "not-a-uuid").status_code == 422
    assert upload(client, missing_id, mime="application/json").status_code == 415
    assert upload(client, missing_id, content=b"").status_code == 422
    assert counts() == {"datasets": 0, "ingestions": 0, "measurements": 0}


def test_ingestion_list_is_scoped_sorted_and_status_validated(client):
    dataset = create_dataset(client)
    other = create_dataset(client, "Other dataset")
    identifiers = []
    for index, status in enumerate(("pending", "running", "succeeded", "failed")):
        identifiers.append(seed_ingestion(dataset["id"], status=status,
                                          created_at=T0 + timedelta(minutes=index)))
    seed_ingestion(other["id"], status="failed")
    url = f"/api/datasets/{dataset['id']}/ingestions"
    rows = client.get(url).json()
    assert [row["id"] for row in rows] == [str(value) for value in reversed(identifiers)]
    assert all("content" not in row for row in rows)
    filtered = client.get(url, params={"status": "failed"})
    assert filtered.status_code == 200
    assert [row["id"] for row in filtered.json()] == [str(identifiers[-1])]
    assert client.get(url, params={"status": "unknown"}).status_code == 422


def test_retry_failed_resets_result_but_preserves_identity_content_and_creation(client):
    dataset = create_dataset(client)
    ingestion_id = seed_ingestion(
        dataset["id"], status="failed", rows_total=3, rows_accepted=0,
        rows_rejected=3, rows_duplicate=0, errors=[{"line": 2, "reason": "Bad row"}],
        error_message="Invalid header", started_at=T0 + timedelta(seconds=1),
        finished_at=T0 + timedelta(seconds=2),
    )
    before = ingestion_snapshot(ingestion_id)
    response = client.post(f"/api/ingestions/{ingestion_id}/retry")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "pending"
    after = ingestion_snapshot(ingestion_id)
    for field in ("id", "dataset_id", "filename", "content", "created_at"):
        assert after[field] == before[field]
    for field in ("rows_total", "rows_accepted", "rows_rejected", "rows_duplicate",
                  "error_message", "started_at", "finished_at"):
        assert after[field] is None
        assert response.json()[field] is None
    assert after["errors"] == [] and after["status"] == "pending"
    assert "content" not in response.json()
    assert client.get(f"/api/ingestions/{ingestion_id}").json() == response.json()


@pytest.mark.parametrize("status", ["pending", "running", "succeeded"])
def test_retry_non_failed_is_conflict_without_any_mutation(client, status):
    dataset = create_dataset(client)
    ingestion_id = seed_ingestion(dataset["id"], status=status)
    before = ingestion_snapshot(ingestion_id)
    response = client.post(f"/api/ingestions/{ingestion_id}/retry")
    assert response.status_code == 409
    assert response.json() == {"detail": "Ingestion cannot be retried"}
    assert ingestion_snapshot(ingestion_id) == before


def test_stats_aggregate_sort_and_scope_persisted_measurements(client):
    dataset, other, _, _ = seed_measurements(client)
    response = client.get(f"/api/datasets/{dataset['id']}/stats")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["dataset_id"] == dataset["id"]
    assert data["room"] is None and data["from"] is None and data["to"] is None
    assert "from_" not in data
    assert [row["room"] for row in data["rooms"]] == ["A101", "A102", "B201"]
    assert data["rooms"][0] == {
        "room": "A101", "measurements": 3, "co2_avg": 700.0, "co2_min": 400,
        "co2_max": 1000, "temperature_avg": 20.5, "humidity_avg": 50.0,
        "last_measured_at": "2026-10-05T10:00:00Z",
    }
    assert data["rooms"][1]["co2_avg"] == 610.0
    assert data["rooms"][2]["co2_avg"] == 650.0
    assert client.get(f"/api/datasets/{dataset['id']}").json()["measurement_count"] == 6
    assert client.get(f"/api/datasets/{other['id']}").json()["measurement_count"] == 1


def test_stats_filters_are_exact_half_open_and_return_utc(client):
    dataset, _, _, _ = seed_measurements(client)
    url = f"/api/datasets/{dataset['id']}/stats"
    response = client.get(url, params={
        "room": "A101", "from": "2026-10-05T11:00:00+02:00",
        "to": "2026-10-05T12:00:00+02:00",
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["from"] == "2026-10-05T09:00:00Z"
    assert data["to"] == "2026-10-05T10:00:00Z"
    assert len(data["rooms"]) == 1
    assert data["rooms"][0]["measurements"] == 1
    assert data["rooms"][0]["co2_avg"] == 700.0
    assert client.get(url, params={"room": "a101"}).json()["rooms"] == []
    empty = create_dataset(client, "Empty dataset")
    assert client.get(f"/api/datasets/{empty['id']}/stats").json()["rooms"] == []


@pytest.mark.parametrize("params", [
    {"from": "2026-10-05T09:00:00"},
    {"to": "2026-10-05T10:00:00"},
    {"from": "2026-10-05T09:00:00", "to": "2026-10-05T10:00:00Z"},
    {"from": "2026-10-05T09:00:00Z", "to": "2026-10-05T10:00:00"},
    {"from": "1791190800"}, {"to": "1791194400"}, {"from": "2026-10-05"},
])
def test_stats_require_iso_timestamps_with_timezone(client, params):
    dataset = create_dataset(client)
    response = client.get(f"/api/datasets/{dataset['id']}/stats", params=params)
    assert response.status_code == 422, response.text


@pytest.mark.parametrize("end", ["2026-10-05T09:00:00Z", "2026-10-05T08:00:00Z"])
def test_stats_reject_equal_or_reversed_period_before_resource_lookup(client, end):
    dataset = create_dataset(client)
    for identifier in (dataset["id"], str(uuid.uuid4())):
        response = client.get(f"/api/datasets/{identifier}/stats", params={
            "from": "2026-10-05T09:00:00Z", "to": end,
        })
        assert response.status_code == 422, response.text
        assert isinstance(response.json()["detail"], str)


def test_delete_has_empty_204_and_cascades_only_the_selected_dataset(client):
    dataset, other, ingestion_id, other_ingestion = seed_measurements(client)
    response = client.delete(f"/api/datasets/{dataset['id']}")
    assert response.status_code == 204 and response.content == b""
    assert client.get(f"/api/datasets/{dataset['id']}").status_code == 404
    assert client.get(f"/api/ingestions/{ingestion_id}").status_code == 404
    assert client.get(f"/api/datasets/{other['id']}").json()["measurement_count"] == 1
    assert client.get(f"/api/ingestions/{other_ingestion}").status_code == 200
    assert counts() == {"datasets": 1, "ingestions": 1, "measurements": 1}


def test_readiness_accepts_empty_tables_and_detects_a_missing_table(client):
    assert counts() == {"datasets": 0, "ingestions": 0, "measurements": 0}
    assert client.get("/health/ready").status_code == 200
    assert client.get("/health/live").status_code == 200
    assert engine.url.database == "campus_test"
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE measurements RENAME TO checkpoint_hidden_measurements"))
    try:
        response = client.get("/health/ready")
        assert response.status_code == 503, response.text
        assert response.json() == {"detail": "Database unavailable"}
        assert client.get("/health/live").status_code == 200
        version = client.get("/api/version")
        assert version.status_code == 200 and isinstance(version.json()["version"], str)
    finally:
        assert engine.url.database == "campus_test"
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE checkpoint_hidden_measurements RENAME TO measurements"))
    assert client.get("/health/ready").status_code == 200


def test_unexpected_integrity_failure_is_not_reported_as_duplicate_name(client, monkeypatch):
    def fail_commit(self):
        raise IntegrityError("test-only statement", {}, CheckViolation("unexpected constraint"))

    monkeypatch.setattr(Session, "commit", fail_commit)
    response = client.post("/api/datasets", json={"name": "Not a duplicate"})
    assert response.status_code == 500, response.text
    assert "unexpected constraint" not in response.text
    assert "Dataset name already exists" not in response.text
    assert counts() == {"datasets": 0, "ingestions": 0, "measurements": 0}


def test_sql_looking_user_values_are_data_and_do_not_change_other_rows(client):
    """Les paramètres de filtre et les textes ne deviennent jamais du SQL."""
    dataset, other, _, _ = seed_measurements(client)
    before = counts()
    malicious_room = "A101' OR 1=1 --"
    response = client.get(f"/api/datasets/{dataset['id']}/stats", params={"room": malicious_room})
    assert response.status_code == 200
    assert response.json()["rooms"] == []
    assert counts() == before
    name = "Salle'); DROP TABLE datasets; --"
    created = create_dataset(client, name)
    assert client.get(f"/api/datasets/{created['id']}").json()["name"] == name
    assert client.get(f"/api/datasets/{other['id']}").json()["measurement_count"] == 1


@pytest.mark.parametrize("field,value,constraint", [
    ("co2_ppm", 249, "ck_co2"),
    ("temperature_c", Decimal("60.1"), "ck_temperature"),
    ("humidity_pct", Decimal("-0.1"), "ck_humidity"),
    ("dataset_id", uuid.UUID(int=42), "measurements_dataset_id_fkey"),
    ("ingestion_id", uuid.UUID(int=42), "measurements_ingestion_id_fkey"),
])
def test_database_constraints_reject_invalid_direct_writes(client, field, value, constraint):
    """Les règles SQL tiennent aussi lorsqu'un appel contourne la validation HTTP."""
    dataset = create_dataset(client)
    ingestion_id = seed_ingestion(dataset["id"])
    values = {
        "dataset_id": uuid.UUID(dataset["id"]), "ingestion_id": ingestion_id,
        "room": "A101", "measured_at": T0, "co2_ppm": 500,
        "temperature_c": Decimal("20.0"), "humidity_pct": Decimal("50.0"),
    }
    values[field] = value
    with SessionLocal() as session:
        session.add(Measurement(**values))
        with pytest.raises(IntegrityError) as failure:
            session.commit()
        assert failure.value.orig.diag.constraint_name == constraint
        session.rollback()
    assert counts() == {"datasets": 1, "ingestions": 1, "measurements": 0}
