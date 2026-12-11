"""Publier des mesures fictives et des anomalies reproductibles dans Kafka.

Depuis api/ : python -m app.simulator --count 30 --interval 1
Sans --count, le simulateur tourne jusqu'à Ctrl+C. La clé Kafka est la salle.
Chaque bloc de dix contient un rejet au rang 5 et une copie du rang 9 au rang 10.
Trente messages donnent donc 24 mesures acceptées, 3 rejetées et 3 doublons.

Générateur repris du kit pédagogique officiel, avec validation des arguments et
arrêt propre ajoutés ; données fictives, aucune mesure réelle d'un bâtiment.
https://mtbinds.github.io/AIVANCITY-PROJECT/projet/kit/campusdata-starter.zip
"""

import argparse
import json
import logging
import os
import random
import signal
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from threading import Event

from confluent_kafka import KafkaException, Producer

ROOMS = ["A101", "A102", "B201"]
log = logging.getLogger("simulator")


def _reading(room: str, measured_at: datetime, rng: random.Random, **changes) -> bytes:
    """Une mesure JSON ; changes permet de remplacer un champ pour une anomalie."""
    values = {
        "room": room,
        "measured_at": measured_at.isoformat(),
        "co2_ppm": rng.randint(420, 1400),
        "temperature_c": round(rng.uniform(19, 24), 1),
        "humidity_pct": round(rng.uniform(35, 55), 1),
    }
    values.update(changes)
    return json.dumps(values).encode("utf-8")


ANOMALIES = [
    ("Invalid co2_ppm", lambda room, at, rng: _reading(room, at, rng, co2_ppm=99999)),
    ("Invalid message", lambda room, at, rng: b"capteur en panne"),
    ("Invalid humidity_pct", lambda room, at, rng: _reading(room, at, rng, humidity_pct=140.0)),
]


def messages(start: datetime, interval: int, seed: int = 42) -> Iterator[tuple[int, str, bytes, str]]:
    """Produire sans réseau (numéro, clé, valeur, nature), avec une graine fixe.

    Un tour contient une mesure par salle ; measured_at avance d'interval secondes
    à chaque tour. Les trois anomalies tournent aux positions 5, 15, 25, 35, etc.
    """
    rng = random.Random(seed)
    previous: tuple[str, bytes] = ("", b"")
    number = 0
    while True:
        number += 1
        tick, index = divmod(number - 1, len(ROOMS))
        room = ROOMS[index]
        measured_at = start + timedelta(seconds=tick * interval)
        if number % 10 == 0:
            key, value, kind = *previous, "duplicate"
        elif number % 10 == 5:
            reason, build = ANOMALIES[(number // 10) % len(ANOMALIES)]
            key, value, kind = room, build(room, measured_at, rng), f"invalid ({reason})"
        else:
            key, value, kind = room, _reading(room, measured_at, rng), "valid"
        previous = (key, value)
        yield number, key, value, kind


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Simulateur de capteurs CampusData")
    parser.add_argument("--count", type=int, default=0, help="nombre de messages (0 = en continu)")
    parser.add_argument(
        "--interval", type=int, default=os.environ.get("SIMULATOR_INTERVAL_SECONDS", "10"),
        help="secondes entre deux tours (une mesure par salle et par tour, minimum 1)",
    )
    args = parser.parse_args(argv)
    if args.count < 0:
        parser.error("--count doit être positif ou nul (0 = en continu)")
    if args.interval < 1:
        parser.error("--interval doit être au moins 1 seconde")
    topic = os.environ.get("KAFKA_TOPIC", "campus.measurements")
    servers = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "127.0.0.1:9092")
    stopping = Event()
    previous_handlers = {}
    failure_count = 0

    def delivered(error, message) -> None:
        nonlocal failure_count
        if error is not None:
            failure_count += 1
            log.error("message non livré : %s", error)

    producer = None
    failed = False
    try:
        producer = Producer({"bootstrap.servers": servers, "client.id": "campus-simulator"})
        for signum in (signal.SIGTERM, signal.SIGINT):
            previous_handlers[signum] = signal.signal(signum, lambda *_: stopping.set())
        start = datetime.now(timezone.utc).replace(microsecond=0)
        log.info("envoi vers %s, topic %s, un tour toutes les %s s", servers, topic, args.interval)
        for number, key, value, kind in messages(start, args.interval):
            if stopping.is_set():
                break
            producer.produce(topic, key=key.encode("utf-8"), value=value, on_delivery=delivered)
            producer.poll(0)
            log.info("message %s -> %s : %s", number, key, kind)
            if number == args.count:
                break
            if number % len(ROOMS) == 0:
                stopping.wait(args.interval)
    except KeyboardInterrupt:
        pass
    except (KafkaException, BufferError) as error:
        log.error("envoi interrompu : %s", error)
        failed = True
    finally:
        try:
            # Une ligne de log « envoi » ne prouve pas une livraison : attendre les accusés.
            if producer is not None:
                remaining = producer.flush(30)
                if remaining or failure_count:
                    log.error("%s message(s) sans confirmation, %s échec(s)", remaining, failure_count)
                    failed = True
        except KafkaException as error:
            log.error("confirmation impossible : %s", error)
            failed = True
        finally:
            for signum, previous in previous_handlers.items():
                signal.signal(signum, previous)
    if failed:
        return 1
    log.info("tous les messages envoyés sont confirmés par Kafka")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
