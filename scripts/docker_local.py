"""Lancer la pile S3 avec Docker Desktop, sans dépendance Python externe.

Depuis la racine : py -3.12 scripts/docker_local.py up
Les archives téléchargées portent leur SHA complet dans .source-commit.
Le fichier .env et les volumes existants ne sont jamais réinitialisés.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DATABASE_KEYS = {"POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"}
SERVICES = {"db", "api", "worker", "web", "kafka", "stream", "simulator"}
COMPOSE_ACTIONS = {
    "up", "down", "start", "stop", "restart", "ps", "logs", "exec", "config",
    "images", "build", "run", "rm", "top", "port",
}


def read_database(root):
    """Lire les trois clés nécessaires, sans exécuter .env ni l'afficher."""
    path = root / ".env"
    if not path.is_file():
        raise RuntimeError(".env absent : copier la configuration privée existante dans ce dossier.")
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        if key not in DATABASE_KEYS:
            continue
        if key in values:
            raise RuntimeError(f"Clé répétée dans .env : {key}.")
        if value[:1] in {"'", '"'}:
            if len(value) < 2 or value[-1] != value[0]:
                raise RuntimeError(f"Guillemets non fermés pour {key} dans .env.")
            value = value[1:-1]
        if not value or value == "CHANGE_ME" or "\0" in value:
            raise RuntimeError(f"Valeur absente ou placeholder pour {key} dans .env.")
        values[key] = value
    if DATABASE_KEYS - values.keys():
        raise RuntimeError(".env doit définir POSTGRES_USER, POSTGRES_DB et POSTGRES_PASSWORD.")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", values["POSTGRES_DB"]):
        raise RuntimeError("POSTGRES_DB doit être un identifiant simple, par exemple campus.")
    if values["POSTGRES_DB"] == "campus_test":
        raise RuntimeError("La pile S3 doit utiliser la base de travail, pas campus_test.")
    return values


def source_version(root, supplied=None, required=False):
    """Choisir un SHA explicite, celui de l'archive, ou celui de ce dépôt Git."""
    value = supplied
    if value is None and (root / ".source-commit").is_file():
        value = (root / ".source-commit").read_text(encoding="utf-8-sig").strip()
    if value is None and (root / ".git").exists():
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True,
            text=True, encoding="utf-8", errors="replace", check=False,
        )
        if result.returncode == 0:
            value = result.stdout.strip()
    if value is not None and not re.fullmatch(r"[0-9a-fA-F]{40}", value):
        raise RuntimeError("La version doit être le SHA Git complet de 40 caractères hexadécimaux.")
    if value is None and required:
        raise RuntimeError(
            "Version source absente : utiliser une archive avec .source-commit, "
            "un clone Git, ou up --version suivi du SHA complet des sources téléchargées."
        )
    return value.lower() if value else None


def docker_environment(values, version=None, inherited=None):
    """Les valeurs du fichier privé remplacent les anciennes variables PowerShell."""
    environment = dict(os.environ if inherited is None else inherited)
    environment.update(values)
    environment["DATABASE_URL"] = (
        f"postgresql+psycopg://{quote(values['POSTGRES_USER'], safe='')}:"
        f"{quote(values['POSTGRES_PASSWORD'], safe='')}@db:5432/{values['POSTGRES_DB']}"
    )
    environment["APP_VERSION"] = version or "dev"
    return environment


def safe_compose_arguments(arguments):
    """Garder la commande sur cette pile et empêcher la suppression des volumes."""
    arguments = list(arguments)
    if arguments[:1] == ["--"]:
        arguments = arguments[1:]
    if not arguments or arguments[0] not in COMPOSE_ACTIONS:
        raise RuntimeError("Indiquer une commande Compose locale : ps, logs, stop, start, exec, up…")
    overrides = {"-f", "--file", "-p", "--project-name", "--env-file", "--project-directory"}
    if any(
        arg.split("=", 1)[0] in overrides
        or (not arg.startswith("--") and arg.startswith(("-p", "-f")))
        for arg in arguments[1:]
    ):
        raise RuntimeError("Le lanceur fixe le projet campusdata et son fichier compose.yaml.")
    if arguments[0] in {"down", "rm"}:
        if any(
            arg.split("=", 1)[0] == "--volumes"
            or (arg.startswith("-") and not arg.startswith("--") and "v" in arg[1:])
            for arg in arguments[1:]
        ):
            raise RuntimeError("Suppression de volumes refusée : utiliser down sans -v.")
    if arguments[0] == "config" and (
        len(arguments) == 1 or any(arg not in {"--quiet", "-q", "--services"} for arg in arguments[1:])
    ):
        raise RuntimeError("Utiliser config --quiet ou config --services pour préserver les secrets.")
    return arguments


class DockerFailure(RuntimeError):
    def __init__(self, returncode):
        self.returncode = returncode
        super().__init__(f"Docker a terminé avec le code {returncode}. Consulter les messages affichés.")


class Docker:
    def __init__(self, root, environment):
        self.root = root
        self.environment = environment

    def redact(self, text):
        secrets = {
            self.environment["DATABASE_URL"], self.environment["POSTGRES_PASSWORD"],
            quote(self.environment["POSTGRES_PASSWORD"], safe=""),
        }
        for secret in sorted(secrets, key=len, reverse=True):
            text = text.replace(secret, "[secret masqué]")
        return text

    def call(self, arguments, capture=False, check=True):
        command = ["docker", *arguments]
        options = dict(cwd=self.root, env=self.environment, text=True, encoding="utf-8", errors="replace")
        if capture:
            # Conserver les données structurées intactes ; masquer seulement à l'affichage.
            result = subprocess.run(command, capture_output=True, check=False, **options)
        else:
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **options) as process:
                try:
                    for line in process.stdout:
                        print(self.redact(line), end="", flush=True)
                    result = subprocess.CompletedProcess(command, process.wait(), "", "")
                except KeyboardInterrupt:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                    raise
        if check and result.returncode:
            if capture:
                print(self.redact(result.stdout + result.stderr), file=sys.stderr, end="")
            raise DockerFailure(result.returncode)
        return result

    def compose(self, arguments, capture=False, check=True, development=False):
        project = "campusdata-dev" if development else "campusdata"
        filename = "compose.dev.yaml" if development else "compose.yaml"
        return self.call(
            ["compose", "--project-name", project, "--file", str(self.root / filename),
             "--env-file", str(self.root / ".env"), *arguments], capture=capture, check=check,
        )


def json_rows(text):
    """Compose peut produire un tableau JSON ou un objet JSON par ligne."""
    if not text.strip():
        return []
    try:
        value = json.loads(text)
        return value if isinstance(value, list) else [value]
    except json.JSONDecodeError:
        return [json.loads(line) for line in text.splitlines() if line.strip()]


def http_observation(path):
    url = f"http://127.0.0.1:8080{path}"
    try:
        try:
            response = urlopen(url, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            body = response.read(4096).decode("utf-8", errors="replace")
            try:
                body = json.loads(body)
            except json.JSONDecodeError:
                pass
            return {"url": url, "status": response.code, "body": body}
    except (URLError, TimeoutError, OSError):
        return {"url": url, "status": None, "error": "Service inaccessible ou délai dépassé."}


def status(docker, version):
    """Observer le démarrage ; ne pas assimiler ces lectures aux recettes de panne."""
    listing = docker.compose(["ps", "--all", "--format", "json"], capture=True, check=False)
    try:
        services = json_rows(listing.stdout) if listing.returncode == 0 else []
        # Le rapport n'a besoin ni de la commande complète, ni des labels de conteneur.
        services = [
            {key: item.get(key) for key in ("Service", "Name", "Image", "State", "Health", "Publishers")}
            for item in services if isinstance(item, dict)
        ]
    except (json.JSONDecodeError, TypeError):
        services = []
    uid = docker.compose(["exec", "-T", "api", "id", "-u"], capture=True, check=False)
    probes = [http_observation(path) for path in ("/health/live", "/health/ready", "/api/version")]
    body = probes[2].get("body")
    observed_version = body.get("version") if isinstance(body, dict) else None
    published = [
        (service.get("Service"), port.get("URL"), port.get("PublishedPort"), port.get("TargetPort"))
        for service in services for port in service.get("Publishers") or []
        if port.get("PublishedPort")
    ]
    checks = {
        "seven_services_running": (
            {item.get("Service") for item in services} == SERVICES
            and all(item.get("State") == "running" for item in services)
        ),
        "db_api_kafka_healthy": all(
            any(item.get("Service") == name and item.get("Health") == "healthy" for item in services)
            for name in ("db", "api", "kafka")
        ),
        "only_web_published": published == [("web", "127.0.0.1", 8080, 8080)],
        "api_uid_10001": uid.returncode == 0 and uid.stdout.strip() == "10001",
        "three_http_200": all(item.get("status") == 200 for item in probes),
        "built_version": (
            isinstance(observed_version, str) and bool(re.fullmatch(r"[0-9a-f]{40}", observed_version))
            and (version is None or observed_version == version)
        ),
    }
    now = datetime.now().astimezone()
    report = {
        "recorded_at": now.isoformat(timespec="seconds"), "compose_project": "campusdata",
        "source_commit": version, "observed_version": observed_version, "checks": checks,
        "services": services, "http": probes, "api_uid": uid.stdout.strip(),
        "docker_errors": docker.redact(listing.stderr + uid.stderr),
        "scope": "Démarrage S3 uniquement ; persistance, panne DB et rattrapage Kafka à tester séparément.",
    }
    target = docker.root / "proofs" / f"s3-demarrage-{now:%Y%m%d-%H%M%S}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, passed in checks.items():
        print(f"{'OK' if passed else 'ECHEC'} : {name}")
    print(f"Observation enregistrée : {target}")
    return 0 if all(checks.values()) else 1


def up(docker, version):
    print("Vérification de Docker et de la configuration (sans afficher les secrets).", flush=True)
    docker.call(["info", "--format", "{{.ServerVersion}}"])
    docker.compose(["config", "--quiet"])
    print(f"Construction des deux images — version {version}.", flush=True)
    docker.compose(["build", "api", "web"])
    print("Arrêt de la pile de développement ; ses volumes sont conservés.", flush=True)
    docker.compose(["stop"], development=True)
    print("Démarrage PostgreSQL/Kafka S3, puis création explicite des tables manquantes.", flush=True)
    docker.compose(["up", "-d", "--wait", "--wait-timeout", "180", "db", "kafka"])
    docker.compose(["run", "--rm", "--no-deps", "api", "python", "-m", "app.init_db"])
    print("Démarrage des sept services. Interface : http://127.0.0.1:8080", flush=True)
    docker.compose(["up", "-d", "--wait", "--wait-timeout", "180"])
    docker.compose(["ps"])
    return status(docker, version)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pile Docker locale CampusData — séance 3.")
    actions = parser.add_subparsers(dest="action", required=True)
    start = actions.add_parser("up", help="Construire, initialiser et démarrer les sept services")
    start.add_argument("--version", help="SHA Git complet des sources téléchargées")
    actions.add_parser("status", help="Lire l'état S3 et enregistrer une observation sans mutation métier")
    compose = actions.add_parser("compose", help="Commande sur la pile S3 avec la bonne configuration")
    compose.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    arguments = safe_compose_arguments(args.arguments) if args.action == "compose" else []
    needs_version = args.action == "up" or (arguments and arguments[0] in {"up", "build", "run"})
    version = source_version(ROOT, getattr(args, "version", None), required=needs_version)
    docker = Docker(ROOT, docker_environment(read_database(ROOT), version))
    if args.action == "up":
        if args.version and not (ROOT / ".git").exists():
            # Une archive n'a pas Git : conserver le SHA fourni pour les commandes suivantes.
            (ROOT / ".source-commit").write_text(version + "\n", encoding="ascii")
        return up(docker, version)
    if args.action == "status":
        return status(docker, version)
    return docker.compose(arguments).returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nCommande interrompue ; relire status avant de reprendre.", file=sys.stderr)
        raise SystemExit(130) from None
    except DockerFailure as error:
        print(f"Erreur : {error}", file=sys.stderr)
        raise SystemExit(error.returncode) from None
    except (OSError, RuntimeError) as error:
        print(f"Erreur : {error}", file=sys.stderr)
        raise SystemExit(1) from None
