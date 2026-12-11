"""Consommer les mesures Kafka avec les mêmes contrôles que les fichiers CSV.

Depuis api/ : python -m app.stream (arrêt avec Ctrl+C).
Le jeu « Flux capteurs (Kafka) » et son dépôt permanent « kafka:<topic> » sont
créés au premier message. Le dépôt reste succeeded et ses compteurs s'ajoutent.

Adaptation du code fourni pour la séance 2, étapes 5b.2 et 5b.3 :
https://mtbinds.github.io/AIVANCITY-PROJECT/projet/seances/02-developpement/
Ajouts : arrêt interruptible, fermeture garantie et tests de concurrence/rejeu.
"""

import json
import logging
import os
import signal
from datetime import datetime, timezone
from threading import Event

from confluent_kafka import Consumer, KafkaException, TopicPartition
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.ingestion import EXPECTED_HEADER, MAX_DETAILED_ERRORS, check_line
from app.models import Dataset, Ingestion, Measurement

TOPIC = os.environ.get("KAFKA_TOPIC", "campus.measurements")
DATASET_NAME = os.environ.get("STREAM_DATASET_NAME", "Flux capteurs (Kafka)")
STREAM_FILENAME = f"kafka:{TOPIC}"
RETRY_SECONDS = 5

log = logging.getLogger("stream")


def parse_message(raw: bytes | None, now: datetime) -> dict:
    """Exiger un objet JSON avec exactement les cinq champs, puis contrôler la mesure."""
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        # Inclut None, un texte non JSON et des octets qui ne sont pas de l'UTF-8.
        raise ValueError("Invalid message") from None
    if not isinstance(data, dict) or set(data) != set(EXPECTED_HEADER):
        raise ValueError("Invalid message")
    # Contrat du cours : mêmes conversions et mêmes raisons de rejet qu'une ligne CSV.
    return check_line([str(data[key]) for key in EXPECTED_HEADER], now)


def stream_ingestion(session: Session) -> Ingestion:
    """Trouver ou créer le dépôt du flux, en tenant le verrou jusqu'au COMMIT."""
    query = select(Dataset).where(Dataset.name == DATASET_NAME).with_for_update()
    dataset = session.scalars(query).first()
    if dataset is None:
        # Deux consommateurs peuvent recevoir leur premier message en même temps.
        # Le nom unique évite deux jeux ; le verrou du jeu protège ensuite le rapport.
        session.execute(
            insert(Dataset)
            .values(name=DATASET_NAME, owner="Capteurs", description=f"Mesures reçues du topic {TOPIC}")
            .on_conflict_do_nothing(index_elements=["name"])
        )
        dataset = session.scalars(query).one()
    ingestion = session.scalars(
        select(Ingestion)
        .where(Ingestion.dataset_id == dataset.id, Ingestion.filename == STREAM_FILENAME)
        .with_for_update()
    ).first()
    if ingestion is None:
        ingestion = Ingestion(
            dataset_id=dataset.id,
            filename=STREAM_FILENAME,
            content=b"",  # Pas de fichier : le flux arrive message par message.
            status="succeeded",  # Le worker CSV et la route retry l'ignorent.
            rows_total=0,
            rows_accepted=0,
            rows_rejected=0,
            rows_duplicate=0,
            errors=[],
            started_at=datetime.now(timezone.utc),
        )
        session.add(ingestion)
        session.flush()
    return ingestion


def handle(raw: bytes | None, now: datetime | None = None) -> str:
    """Valider mesure et compteurs dans une transaction ; renvoyer le résultat métier.

    Un rejet est traité et compté. Une erreur SQL sort de cette fonction : la
    fermeture de la session annule alors toute la transaction, compteurs compris.
    """
    now = now or datetime.now(timezone.utc)
    with SessionLocal() as session:
        ingestion = stream_ingestion(session)
        ingestion.rows_total += 1
        try:
            row = parse_message(raw, now)
        except ValueError as error:
            outcome = str(error)
            ingestion.rows_rejected += 1
            if len(ingestion.errors) < MAX_DETAILED_ERRORS:
                # Dans un flux, line désigne le numéro reçu, en commençant à 1.
                ingestion.errors = [*ingestion.errors, {"line": ingestion.rows_total, "reason": outcome}]
        else:
            inserted = session.execute(
                insert(Measurement)
                .values(**row, dataset_id=ingestion.dataset_id, ingestion_id=ingestion.id)
                .on_conflict_do_nothing(index_elements=["dataset_id", "room", "measured_at"])
                .returning(Measurement.id)
            ).first()
            if inserted is None:
                outcome = "duplicate"
                ingestion.rows_duplicate += 1
            else:
                outcome = "accepted"
                ingestion.rows_accepted += 1
        ingestion.finished_at = datetime.now(timezone.utc)
        session.commit()
    return outcome


def consume(consumer: Consumer, stopping: Event) -> None:
    """Lire jusqu'à l'arrêt demandé ; aucun offset n'est validé avant le COMMIT SQL."""
    while not stopping.is_set():
        message = consumer.poll(1.0)
        if message is None:
            continue
        if message.error():
            log.warning("kafka : %s", message.error())
            continue
        try:
            outcome = handle(message.value())
        except (OperationalError, ProgrammingError):
            log.error("base indisponible ou tables absentes, message relu dans %s s", RETRY_SECONDS)
            # Ne pas passer au message suivant : il validerait indirectement celui-ci.
            # Si seek échoue (réattribution de partition), main ferme le consommateur.
            # Le groupe repartira alors du dernier offset effectivement validé.
            consumer.seek(TopicPartition(message.topic(), message.partition(), message.offset()))
            stopping.wait(RETRY_SECONDS)
            continue
        try:
            consumer.commit(message=message, asynchronous=False)
        except KafkaException as error:
            # SQL est déjà validé. Un redémarrage peut relire ce message : la contrainte
            # UNIQUE évite une seconde mesure et le rapport compte ce rejeu en doublon.
            log.warning("offset non validé (%s)", error)
        log.info("message partition %s offset %s : %s", message.partition(), message.offset(), outcome)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    servers = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "127.0.0.1:9092")
    stopping = Event()
    consumer = None
    previous_handlers = {}
    try:
        consumer = Consumer({
            "bootstrap.servers": servers,
            "group.id": os.environ.get("KAFKA_GROUP_ID", "campus-stream"),
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
            "enable.auto.offset.store": False,
            "allow.auto.create.topics": True,
        })
        for signum in (signal.SIGTERM, signal.SIGINT):
            previous_handlers[signum] = signal.signal(signum, lambda *_: stopping.set())
        consumer.subscribe([TOPIC])
        log.info("lecture du topic %s sur %s", TOPIC, servers)
        consume(consumer, stopping)
    except KeyboardInterrupt:
        pass
    except KafkaException as error:
        log.error("consommateur arrêté sans valider le message en attente : %s", error)
        return 1
    finally:
        try:
            if consumer is not None:
                consumer.close()
        finally:
            for signum, previous in previous_handlers.items():
                signal.signal(signum, previous)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
