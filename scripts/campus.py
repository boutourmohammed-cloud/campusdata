"""Commandes locales S1-S2, depuis un terminal Windows, Linux ou macOS.

Le fichier .env reste sur le poste. Chaque processus reçoit son URL locale sans
l'afficher. La commande test utilise exclusivement la base jetable campus_test.
Les conteneurs Compose utilisent leur propre configuration, avec l'hôte db.
Kafka : variables du terminal, puis .env, puis valeurs locales par défaut.
"""

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
TEST_DATABASE = "campus_test"
DATABASE_KEYS = {"POSTGRES_USER", "POSTGRES_DB", "POSTGRES_PASSWORD"}
KAFKA_DEFAULTS = {
    "KAFKA_BOOTSTRAP_SERVERS": "127.0.0.1:9092",
    "KAFKA_TOPIC": "campus.measurements",
    "KAFKA_GROUP_ID": "campus-stream",
    "STREAM_DATASET_NAME": "Flux capteurs (Kafka)",
}


def create_environment():
    """Créer .env une seule fois ; préserver tout fichier et mot de passe existant."""
    path = ROOT / ".env"
    password = secrets.token_hex(24)
    content = (
        "# Configuration locale privée, générée par scripts/campus.py env.\n"
        "POSTGRES_USER=campus\nPOSTGRES_DB=campus\n"
        f"POSTGRES_PASSWORD={password}\n"
        f"DATABASE_URL=postgresql+psycopg://campus:{password}@db:5432/campus\n"
        + "".join(f"{key}={value}\n" for key, value in KAFKA_DEFAULTS.items())
    )
    try:
        # Le mode x refuse d'écraser une configuration existante, même après un second lancement.
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        print(".env existe deja : configuration conservee.")
        return 0
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(content)
    print(".env cree. Le mot de passe reste dans ce fichier prive.")
    return 0


def file_configuration(missing_ok=False):
    """Lire uniquement les clés utiles, sans exécuter le contenu du fichier."""
    path = ROOT / ".env"
    if not path.is_file():
        if missing_ok:
            return {}
        raise RuntimeError(".env absent : lancer d'abord scripts/campus.py env.")
    values = {}
    accepted = DATABASE_KEYS | KAFKA_DEFAULTS.keys()
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key, value = key.strip(), value.strip()
        if key not in accepted:
            continue
        if key in values:
            raise RuntimeError(f"Cle repetee dans .env : {key}.")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if not value or value == "CHANGE_ME":
            raise RuntimeError(f"Valeur manquante ou placeholder pour {key} dans .env.")
        values[key] = value
    return values


def database_configuration():
    """Vérifier la base de travail sans consulter ni modifier les données."""
    values = file_configuration()
    if DATABASE_KEYS - values.keys():
        raise RuntimeError(".env doit definir POSTGRES_USER, POSTGRES_DB et POSTGRES_PASSWORD.")
    # Le composant database d'une URL SQLAlchemy n'est pas décodé comme le
    # mot de passe. Limiter le nom aux identifiants simples évite toute ambiguïté.
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", values["POSTGRES_DB"]):
        raise RuntimeError(
            "POSTGRES_DB doit contenir 1 a 63 caracteres ASCII : lettres, chiffres "
            "ou underscore, avec une lettre ou un underscore en premier. Exemple : campus."
        )
    if values["POSTGRES_DB"] == TEST_DATABASE:
        raise RuntimeError("POSTGRES_DB doit designer la base de travail, pas campus_test.")
    return values


def kafka_environment(values):
    """Permettre une recette isolée en surchargeant topic/groupe/jeu par terminal."""
    environment = os.environ.copy()
    for key, default in KAFKA_DEFAULTS.items():
        value = environment.get(key, values.get(key, default)).strip()
        if not value:
            raise RuntimeError(f"La variable Kafka {key} est vide.")
        environment[key] = value
    return environment


def local_environment(values, database=None):
    """Ignorer une ancienne DATABASE_URL du terminal et viser explicitement le poste."""
    database = database or values["POSTGRES_DB"]
    user = quote(values["POSTGRES_USER"], safe="")
    password = quote(values["POSTGRES_PASSWORD"], safe="")
    environment = kafka_environment(values)
    environment["DATABASE_URL"] = (
        f"postgresql+psycopg://{user}:{password}@127.0.0.1:5432/{quote(database, safe='')}"
    )
    environment["PYTHONUNBUFFERED"] = "1"
    return environment


def run_module(module, arguments, environment, cwd=ROOT / "api"):
    process = subprocess.Popen([sys.executable, "-m", module, *arguments], cwd=cwd, env=environment)
    try:
        return process.wait()
    except KeyboardInterrupt:
        # Ctrl+C atteint aussi l'enfant dans la console. Laisser le simulateur
        # confirmer ses messages et le consommateur fermer proprement son groupe.
        print("\nArret en cours (35 s maximum). Ctrl+C a nouveau pour forcer.", flush=True)
        try:
            process.wait(timeout=35)
        except (KeyboardInterrupt, subprocess.TimeoutExpired):
            process.kill()
            process.wait()
            print("Arret force : consulter le rapport avant de reprendre.", flush=True)
        return 130


def run_tests(values):
    """Créer la base dédiée si nécessaire puis lancer les vrais tests destructifs dedans."""
    import psycopg
    from psycopg import sql

    try:
        # Connexion administrative locale, hors transaction pour CREATE DATABASE.
        with psycopg.connect(
            host="127.0.0.1", port=5432, user=values["POSTGRES_USER"],
            password=values["POSTGRES_PASSWORD"], dbname="postgres",
            connect_timeout=3, autocommit=True,
        ) as connection:
            exists = connection.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DATABASE,)
            ).fetchone()
            if not exists:
                connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(TEST_DATABASE)))
    except psycopg.Error as error:
        raise RuntimeError(
            "Preparation de campus_test impossible : verifier Docker, les droits du role "
            "et le mot de passe existant dans .env. "
            f"Type d'erreur : {type(error).__name__}."
        ) from None
    environment = local_environment(values, TEST_DATABASE)
    print("Tests sur campus_test uniquement : ses tables de test seront reinitialisees.", flush=True)
    result = run_module("ruff", ["check", "api", "scripts"], environment, ROOT)
    if result:
        return result
    return run_module("pytest", ["-q", "-ra"], environment, ROOT)


def status():
    """Sonder HTTP et les métadonnées Kafka, sans créer de topic ni modifier la DB."""
    failures = 0
    for port in (8000, 8080):
        for path in ("/health/live", "/health/ready", "/api/version"):
            url = f"http://127.0.0.1:{port}{path}"
            try:
                with urlopen(url, timeout=5) as response:
                    payload = json.loads(response.read(4096))
                    print(f"{url} -> HTTP {response.status} {json.dumps(payload, ensure_ascii=True)}")
            except HTTPError as error:
                failures += 1
                print(f"{url} -> HTTP {error.code}")
            except (URLError, TimeoutError, ValueError, OSError):
                failures += 1
                print(f"{url} -> indisponible ou reponse illisible")
    try:
        from confluent_kafka import KafkaException
        from confluent_kafka.admin import AdminClient
    except ImportError:
        print("Kafka -> client absent ; installer api/requirements-dev.lock.")
        return 1
    environment = kafka_environment(file_configuration(missing_ok=True))
    bootstrap = environment["KAFKA_BOOTSTRAP_SERVERS"]
    try:
        client = AdminClient({"bootstrap.servers": bootstrap, "socket.timeout.ms": 5000,
                              "log_level": 0})
        metadata = client.list_topics(timeout=5)
        if not metadata.brokers:
            raise RuntimeError("Aucun broker dans les metadonnees.")
        print(f"Kafka {bootstrap} -> {len(metadata.brokers)} broker(s) accessible(s)")
    except (KafkaException, RuntimeError, ValueError):
        failures += 1
        print(f"Kafka {bootstrap} -> indisponible ; verifier le service kafka et ses logs")
    return int(failures > 0)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Demarrage local CampusData (seances 1 et 2).")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("env", help="Creer .env sans remplacer un fichier existant")
    actions.add_parser("init", help="Creer les tables manquantes, sans supprimer les donnees")
    api = actions.add_parser("api", help="Lancer l'API, terminal a laisser ouvert")
    api.add_argument("--host", choices=("0.0.0.0", "127.0.0.1"), default="0.0.0.0")
    worker = actions.add_parser("worker", help="Traiter les CSV, terminal a laisser ouvert")
    worker.add_argument("--once", action="store_true", help="Vider la file pending puis terminer")
    actions.add_parser("stream", help="Consommer Kafka vers PostgreSQL, terminal a laisser ouvert")
    simulate = actions.add_parser("simulate", help="Publier un nombre fini de messages Kafka")
    simulate.add_argument("--count", type=int, default=30, help="Nombre de messages, 30 par defaut")
    simulate.add_argument("--interval", type=int, default=1,
                          help="Secondes entre tours des trois salles, au moins 1")
    actions.add_parser("test", help="Ruff et pytest, exclusivement dans campus_test")
    actions.add_parser("status", help="Verifier API, interface et broker Kafka, sans modification")
    args = parser.parse_args(argv)
    if args.action == "env":
        return create_environment()
    if args.action == "status":
        return status()
    if args.action == "simulate":
        if args.count < 1 or args.interval < 1:
            parser.error("simulate exige --count >= 1 et --interval >= 1 (secondes).")
        environment = kafka_environment(file_configuration(missing_ok=True))
        return run_module(
            "app.simulator", ["--count", str(args.count), "--interval", str(args.interval)], environment
        )
    values = database_configuration()
    if args.action == "test":
        return run_tests(values)
    environment = local_environment(values)
    if args.action == "init":
        return run_module("app.init_db", [], environment)
    if args.action == "api":
        print("API : http://127.0.0.1:8000/docs ; garder ce terminal ouvert.", flush=True)
        return run_module(
            "uvicorn", ["app.main:app", "--host", args.host, "--port", "8000", "--reload"], environment
        )
    if args.action == "worker":
        return run_module("app.worker", ["--once"] if args.once else [], environment)
    if args.action == "stream":
        print(
            f"Kafka : {environment['KAFKA_TOPIC']} ; groupe : {environment['KAFKA_GROUP_ID']} ; "
            f"jeu : {environment['STREAM_DATASET_NAME']}. Garder ce terminal ouvert.", flush=True,
        )
        return run_module("app.stream", [], environment)
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nCommande interrompue.")
        raise SystemExit(130) from None
    except (RuntimeError, OSError, ImportError) as error:
        print(f"Erreur : {error}", file=sys.stderr)
        raise SystemExit(1) from None
