"""Contrats du flux S2 : vrai PostgreSQL dédié, client Kafka simulé pour les pannes.

F32/F33 viennent du cours (étape 6.2) ; les autres scénarios protègent le rejeu,
les transactions et la concurrence. Ces tests ne remplacent pas F34, qui exige
un vrai broker et un passage par le simulateur et le consommateur en processus.
https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/02-developpement/
"""

import json
import signal
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from itertools import islice
from threading import Barrier

import pytest
from confluent_kafka import KafkaException
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from app import simulator, stream, worker
from app.database import SessionLocal
from app.models import Dataset, Ingestion, Measurement

NOW = datetime(2026, 11, 16, 10, 0, tzinfo=timezone.utc)
START = NOW - timedelta(hours=1)
VALID = {
    "room": "A101",
    "measured_at": "2026-11-16T09:59:00+00:00",
    "co2_ppm": 712,
    "temperature_c": 20.8,
    "humidity_pct": 46.3,
}
COUNTERS = ("rows_total", "rows_accepted", "rows_rejected", "rows_duplicate")
EXPECTED_ERRORS = [
    {"line": 5, "reason": "Invalid co2_ppm"},
    {"line": 15, "reason": "Invalid message"},
    {"line": 25, "reason": "Invalid humidity_pct"},
]


def as_bytes(**changes):
    return json.dumps({**VALID, **changes}).encode("utf-8")


def read_stream(client):
    datasets = client.get("/api/datasets")
    assert datasets.status_code == 200
    [dataset] = [item for item in datasets.json() if item["name"] == stream.DATASET_NAME]
    response = client.get(f"/api/datasets/{dataset['id']}/ingestions")
    assert response.status_code == 200
    [ingestion] = response.json()
    return dataset, ingestion


def assert_counters(ingestion, expected):
    assert tuple(ingestion[key] for key in COUNTERS) == expected
    assert ingestion["rows_total"] == sum(ingestion[key] for key in COUNTERS[1:])
    assert ingestion["status"] == "succeeded"
    assert ingestion["error_message"] is None


@pytest.mark.parametrize("raw", [
    None, b"", b"\xff", b"capteur en panne", b"[1, 2, 3]", b"null", b"true",
    b'"A101"', b'{"room":"A101"}', as_bytes(extra="unexpected"),
])
def test_f32_requires_json_object_with_exact_keys(raw):
    with pytest.raises(ValueError, match="^Invalid message$"):
        stream.parse_message(raw, NOW)


@pytest.mark.parametrize("changes, reason", [
    ({"co2_ppm": 99999}, "Invalid co2_ppm"),
    ({"co2_ppm": True}, "Invalid co2_ppm"),
    ({"humidity_pct": 140}, "Invalid humidity_pct"),
    ({"temperature_c": "NaN"}, "Invalid temperature_c"),
    ({"measured_at": "2030-01-01T00:00:00+00:00"}, "measured_at in the future"),
])
def test_f32_reuses_csv_validation_reasons(changes, reason):
    with pytest.raises(ValueError) as error:
        stream.parse_message(as_bytes(**changes), NOW)
    assert str(error.value) == reason


def test_f32_accepts_valid_message_and_normalizes_timestamp_and_room():
    row = stream.parse_message(as_bytes(room=" A101 ", measured_at="2026-11-16T10:59:00+01:00"), NOW)
    assert row == {
        "room": "A101", "measured_at": datetime(2026, 11, 16, 9, 59, tzinfo=timezone.utc),
        "co2_ppm": 712, "temperature_c": 20.8, "humidity_pct": 46.3,
    }


def test_simulator_is_reproducible_and_duplicates_keep_same_key_and_bytes():
    first = list(islice(simulator.messages(START, 10), 30))
    assert first == list(islice(simulator.messages(START, 10), 30))
    assert [number for number, *_ in first] == list(range(1, 31))
    for duplicate_index in (9, 19, 29):
        assert first[duplicate_index][1:3] == first[duplicate_index - 1][1:3]
        assert first[duplicate_index][3] == "duplicate"
    for _number, key, value, kind in first:
        if kind != "invalid (Invalid message)":
            assert json.loads(value)["room"] == key
    assert [first[index][3] for index in (4, 14, 24)] == [
        "invalid (Invalid co2_ppm)", "invalid (Invalid message)", "invalid (Invalid humidity_pct)",
    ]


def test_f33_thirty_messages_create_permanent_report_and_twenty_four_measurements(client):
    for _number, _key, value, _kind in islice(simulator.messages(START, 10), 30):
        stream.handle(value, NOW)
    dataset, ingestion = read_stream(client)
    assert dataset["measurement_count"] == 24
    assert_counters(ingestion, (30, 24, 3, 3))
    assert ingestion["filename"] == stream.STREAM_FILENAME
    assert ingestion["errors"] == EXPECTED_ERRORS
    assert ingestion["started_at"] is not None and ingestion["finished_at"] is not None
    assert datetime.fromisoformat(ingestion["started_at"]) <= datetime.fromisoformat(ingestion["finished_at"])
    assert worker.run_once(now=NOW) == 0
    assert client.post(f"/api/ingestions/{ingestion['id']}/retry").status_code == 409
    assert read_stream(client)[1] == ingestion


def test_replaying_thirty_messages_does_not_duplicate_measurements(client):
    for _attempt in range(2):
        for _number, _key, value, _kind in islice(simulator.messages(START, 10), 30):
            stream.handle(value, NOW)
    dataset, ingestion = read_stream(client)
    assert dataset["measurement_count"] == 24
    # Les 27 messages valides du second passage existent déjà ; les trois rejets restent des rejets.
    assert_counters(ingestion, (60, 24, 6, 30))
    assert ingestion["errors"] == EXPECTED_ERRORS + [
        {"line": item["line"] + 30, "reason": item["reason"]} for item in EXPECTED_ERRORS
    ]


def test_rejections_are_counted_but_only_twenty_details_are_saved(client):
    for _index in range(30):
        assert stream.handle(None, NOW) == "Invalid message"
    assert stream.handle(as_bytes(), NOW) == "accepted"
    dataset, ingestion = read_stream(client)
    assert dataset["measurement_count"] == 1
    assert_counters(ingestion, (31, 1, 30, 0))
    assert ingestion["errors"] == [{"line": number, "reason": "Invalid message"} for number in range(1, 21)]


def test_concurrent_first_messages_create_one_report_and_keep_all_counters(client):
    # Huit sessions indépendantes, quatre clés uniques reçues deux fois.
    payloads = [as_bytes(measured_at=(START + timedelta(seconds=index)).isoformat()) for index in range(4)] * 2
    barrier = Barrier(len(payloads))

    def receive(raw):
        barrier.wait(timeout=10)
        return stream.handle(raw, NOW)

    with ThreadPoolExecutor(max_workers=len(payloads)) as pool:
        outcomes = list(pool.map(receive, payloads))
    assert outcomes.count("accepted") == 4 and outcomes.count("duplicate") == 4
    dataset, ingestion = read_stream(client)
    assert dataset["measurement_count"] == 4
    assert_counters(ingestion, (8, 4, 0, 4))
    with SessionLocal() as session:
        assert session.scalar(select(func.count()).select_from(Dataset)) == 1
        assert session.scalar(select(func.count()).select_from(Ingestion)) == 1


@pytest.mark.parametrize("existing", [False, True])
def test_failed_sql_commit_rolls_back_measurement_and_report_together(client, monkeypatch, existing):
    if existing:
        stream.handle(as_bytes(), NOW)
    second = as_bytes(measured_at=START.isoformat())
    observed = []

    def fail_commit(session):
        session.flush()
        observed.append(session.scalar(select(func.count()).select_from(Measurement)))
        raise OperationalError("COMMIT", {}, RuntimeError("synthetic database outage"))

    with monkeypatch.context() as patch:
        patch.setattr(Session, "commit", fail_commit)
        with pytest.raises(OperationalError):
            stream.handle(second, NOW)
    assert observed == [2 if existing else 1]
    with SessionLocal() as session:
        assert session.scalar(select(func.count()).select_from(Measurement)) == int(existing)
        assert session.scalar(select(func.count()).select_from(Ingestion)) == int(existing)
        assert session.scalar(select(func.count()).select_from(Dataset)) == int(existing)
    if existing:
        assert_counters(read_stream(client)[1], (1, 1, 0, 0))
    assert stream.handle(second, NOW) == "accepted"
    assert_counters(read_stream(client)[1], (1 + int(existing), 1 + int(existing), 0, 0))


class FakeMessage:
    """Les méthodes utilisées par le consommateur, sans réseau Kafka."""

    def __init__(self, value=None, offset=7):
        self.payload = as_bytes() if value is None else value
        self.position = offset

    def value(self):
        return self.payload

    def error(self):
        return None

    def topic(self):
        return stream.TOPIC

    def partition(self):
        return 2

    def offset(self):
        return self.position


class FakeConsumer:
    def __init__(self, messages):
        self.messages = iter(messages)
        self.committed = []
        self.seeked = []
        self.closed = False
        self.before_commit = lambda: None

    def subscribe(self, topics):
        self.topics = topics

    def poll(self, timeout):
        try:
            return next(self.messages)
        except StopIteration:
            raise KeyboardInterrupt from None

    def commit(self, *, message, asynchronous):
        assert asynchronous is False
        self.before_commit()
        self.committed.append(message.offset())

    def seek(self, partition):
        self.seeked.append((partition.topic, partition.partition, partition.offset))

    def close(self):
        self.closed = True


def install_consumer(monkeypatch, consumer):
    configurations = []

    def create(configuration):
        configurations.append(configuration)
        return consumer

    monkeypatch.setattr(stream, "Consumer", create)
    monkeypatch.setattr(stream, "RETRY_SECONDS", 0)
    real_handle = stream.handle
    monkeypatch.setattr(stream, "handle", lambda raw: real_handle(raw, NOW))
    return configurations


def test_sql_is_visible_in_another_session_before_kafka_offset_commit(monkeypatch):
    consumer = FakeConsumer([FakeMessage()])
    configuration = install_consumer(monkeypatch, consumer)

    def check_database_commit():
        with SessionLocal() as session:
            assert session.scalar(select(func.count()).select_from(Measurement)) == 1
            ingestion = session.scalars(select(Ingestion)).one()
            assert (ingestion.rows_total, ingestion.rows_accepted) == (1, 1)

    consumer.before_commit = check_database_commit
    assert stream.main() == 0
    assert configuration[0]["enable.auto.commit"] is False
    assert configuration[0]["enable.auto.offset.store"] is False
    assert consumer.committed == [7] and consumer.closed


@pytest.mark.parametrize("error_type", [OperationalError, ProgrammingError])
def test_database_failure_seeks_same_offset_before_retry(client, monkeypatch, error_type):
    message = FakeMessage()
    consumer = FakeConsumer([message, message])
    install_consumer(monkeypatch, consumer)
    real_handle = stream.handle
    attempts = []

    def first_unavailable(raw):
        attempts.append(raw)
        if len(attempts) == 1:
            raise error_type("SELECT", {}, RuntimeError("synthetic database unavailable"))
        assert consumer.seeked == [(stream.TOPIC, 2, 7)]
        assert consumer.committed == []
        return real_handle(raw)

    monkeypatch.setattr(stream, "handle", first_unavailable)
    assert stream.main() == 0
    assert len(attempts) == 2 and consumer.committed == [7] and consumer.closed
    assert_counters(read_stream(client)[1], (1, 1, 0, 0))


def test_failed_offset_commit_can_be_replayed_without_second_measurement(client, monkeypatch):
    message = FakeMessage()
    consumer = FakeConsumer([message, message])
    install_consumer(monkeypatch, consumer)
    attempts = []

    def unavailable_once():
        attempts.append(True)
        if len(attempts) == 1:
            raise KafkaException("synthetic offset confirmation failure")

    consumer.before_commit = unavailable_once
    assert stream.main() == 0
    dataset, ingestion = read_stream(client)
    assert dataset["measurement_count"] == 1
    assert_counters(ingestion, (2, 1, 0, 1))
    assert len(attempts) == 2 and consumer.committed == [7] and consumer.closed


def test_failed_seek_closes_consumer_without_committing_offset(monkeypatch):
    consumer = FakeConsumer([FakeMessage()])
    install_consumer(monkeypatch, consumer)

    def unavailable(raw):
        raise OperationalError("SELECT", {}, RuntimeError("synthetic database unavailable"))

    def cannot_seek(partition):
        raise KafkaException("synthetic partition reassignment")

    monkeypatch.setattr(stream, "handle", unavailable)
    monkeypatch.setattr(consumer, "seek", cannot_seek)
    assert stream.main() == 1
    assert consumer.committed == [] and consumer.closed


def test_sigterm_stops_consumer_and_restores_previous_handlers(monkeypatch):
    consumer = FakeConsumer([])
    install_consumer(monkeypatch, consumer)
    previous = signal.getsignal(signal.SIGTERM)

    def stop_on_poll(timeout):
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
        return None

    monkeypatch.setattr(consumer, "poll", stop_on_poll)
    assert stream.main() == 0
    assert consumer.closed and consumer.committed == []
    assert signal.getsignal(signal.SIGTERM) is previous


class FakeProducer:
    def __init__(self, *, remaining=0, delivery_error=None):
        self.sent = []
        self.remaining = remaining
        self.delivery_error = delivery_error
        self.flushed = False

    def produce(self, topic, *, key, value, on_delivery):
        self.sent.append((topic, key, value))
        on_delivery(self.delivery_error, None)

    def poll(self, timeout):
        return 0

    def flush(self, timeout):
        self.flushed = True
        return self.remaining


@pytest.mark.parametrize("remaining, delivery_error, expected", [(0, None, 0), (1, None, 1), (0, "refused", 1)])
def test_simulator_exit_status_requires_confirmed_delivery(monkeypatch, remaining, delivery_error, expected):
    producer = FakeProducer(remaining=remaining, delivery_error=delivery_error)
    monkeypatch.setattr(simulator, "Producer", lambda config: producer)
    assert simulator.main(["--count", "3", "--interval", "1"]) == expected
    assert len(producer.sent) == 3 and producer.flushed
    for _topic, key, value in producer.sent:
        assert key.decode("utf-8") == json.loads(value)["room"]


def test_sigterm_stops_simulator_and_flushes_queued_messages(monkeypatch):
    producer = FakeProducer()
    original_produce = producer.produce
    previous = signal.getsignal(signal.SIGTERM)

    def stop_after_send(*args, **kwargs):
        original_produce(*args, **kwargs)
        signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)

    monkeypatch.setattr(producer, "produce", stop_after_send)
    monkeypatch.setattr(simulator, "Producer", lambda config: producer)
    assert simulator.main(["--count", "0", "--interval", "1"]) == 0
    assert len(producer.sent) == 1 and producer.flushed
    assert signal.getsignal(signal.SIGTERM) is previous


def test_simulator_queue_failure_returns_failure_but_flushes_existing_messages(monkeypatch):
    producer = FakeProducer()
    original_produce = producer.produce

    def full_queue_after_one(*args, **kwargs):
        if producer.sent:
            raise BufferError("synthetic full producer queue")
        original_produce(*args, **kwargs)

    monkeypatch.setattr(producer, "produce", full_queue_after_one)
    monkeypatch.setattr(simulator, "Producer", lambda config: producer)
    assert simulator.main(["--count", "3", "--interval", "1"]) == 1
    assert len(producer.sent) == 1 and producer.flushed


@pytest.mark.parametrize("arguments", [["--count", "-1"], ["--interval", "0"]])
def test_simulator_rejects_arguments_that_would_not_make_a_valid_finite_demo(arguments):
    with pytest.raises(SystemExit) as error:
        simulator.main(arguments)
    assert error.value.code == 2
