"""Tests sans Docker : protection de la configuration et des volumes S3."""

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch
from urllib.parse import unquote, urlsplit

import docker_local


class DockerConfigurationTests(unittest.TestCase):
    def test_existing_file_wins_over_stale_shell_without_mutating_either(self):
        original = {"DATABASE_URL": "postgresql+psycopg://old:old@127.0.0.1/old", "POSTGRES_PASSWORD": "old"}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            content = 'POSTGRES_USER=campus\nPOSTGRES_DB=campus\nPOSTGRES_PASSWORD="p@ss $&:/?#%"\n'
            (root / ".env").write_text(content, encoding="utf-8-sig")
            before = (root / ".env").read_bytes()
            values = docker_local.read_database(root)
            environment = docker_local.docker_environment(values, "a" * 40, original)
            url = urlsplit(environment["DATABASE_URL"])
            self.assertEqual((url.hostname, url.port, url.path), ("db", 5432, "/campus"))
            self.assertEqual(unquote(url.password), values["POSTGRES_PASSWORD"])
            self.assertEqual(environment["POSTGRES_PASSWORD"], 'p@ss $&:/?#%')
            self.assertEqual(environment["APP_VERSION"], "a" * 40)
            self.assertEqual(original["POSTGRES_PASSWORD"], "old")
            self.assertEqual((root / ".env").read_bytes(), before)

    def test_invalid_configuration_fails_without_exposing_values(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            private = "do-not-print-this-password"
            for extra in ("POSTGRES_PASSWORD=another-secret\n", "POSTGRES_DB=campus_test\n"):
                body = f"POSTGRES_USER=campus\nPOSTGRES_PASSWORD={private}\n"
                body += "POSTGRES_DB=campus\n" + extra if extra.startswith("POSTGRES_PASSWORD") else extra
                (root / ".env").write_text(body, encoding="utf-8")
                with self.assertRaises(RuntimeError) as error:
                    docker_local.read_database(root)
                self.assertNotIn(private, str(error.exception))
                self.assertNotIn("another-secret", str(error.exception))

    def test_redaction_covers_url_and_raw_or_encoded_password(self):
        values = {"POSTGRES_USER": "campus", "POSTGRES_DB": "campus", "POSTGRES_PASSWORD": "p@ss/word"}
        environment = docker_local.docker_environment(values, inherited={})
        docker = docker_local.Docker(Path("."), environment)
        text = f"failed: {environment['DATABASE_URL']}; password p@ss/word; p%40ss%2Fword"
        result = docker.redact(text)
        self.assertNotIn("p@ss", result)
        self.assertNotIn("p%40ss", result)
        self.assertNotIn("postgresql+psycopg", result)


class StatusEvidenceTests(unittest.TestCase):
    def test_short_password_does_not_corrupt_status_data_but_is_masked_in_errors(self):
        version = "a" * 39 + "1"
        services = [
            {
                "Service": name, "Name": f"campusdata-{name}-1", "Image": "example:1",
                "State": "running", "Health": "healthy", "Publishers": [],
                "Command": "private command not needed in a startup observation",
            }
            for name in sorted(docker_local.SERVICES)
        ]
        next(item for item in services if item["Service"] == "web")["Publishers"] = [
            {"URL": "127.0.0.1", "PublishedPort": 8080, "TargetPort": 8080, "Protocol": "tcp"}
        ]
        responses = [
            CompletedProcess([], 0, json.dumps(services), "diagnostic: password=1\n"),
            CompletedProcess([], 0, "10001\n", ""),
        ]
        probes = [
            {"status": 200, "body": {"status": "ok"}},
            {"status": 200, "body": {"status": "ready"}},
            {"status": 200, "body": {"version": version}},
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            values = {"POSTGRES_USER": "campus", "POSTGRES_DB": "campus", "POSTGRES_PASSWORD": "1"}
            docker = docker_local.Docker(root, docker_local.docker_environment(values, version, {}))
            with (
                patch.object(docker_local.subprocess, "run", side_effect=responses),
                patch.object(docker_local, "http_observation", side_effect=probes),
                redirect_stdout(StringIO()),
            ):
                self.assertEqual(docker_local.status(docker, version), 0)
            evidence = next((root / "proofs").glob("s3-demarrage-*.json"))
            report = json.loads(evidence.read_text(encoding="utf-8"))
            self.assertTrue(all(report["checks"].values()))
            self.assertEqual(report["api_uid"], "10001")
            self.assertEqual(report["source_commit"], version)
            self.assertEqual(report["observed_version"], version)
            web = next(item for item in report["services"] if item["Service"] == "web")
            self.assertEqual(web["Publishers"][0]["URL"], "127.0.0.1")
            self.assertEqual(web["Publishers"][0]["PublishedPort"], 8080)
            self.assertNotIn("Command", web)
            self.assertEqual(report["docker_errors"], "diagnostic: password=[secret masqué]\n")


class SourceVersionTests(unittest.TestCase):
    def test_explicit_archive_version_remains_available_to_later_compose_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".env").write_text(
                "POSTGRES_USER=campus\nPOSTGRES_DB=campus\nPOSTGRES_PASSWORD=archive-private\n",
                encoding="utf-8",
            )
            version = "a" * 40
            with (
                patch.object(docker_local, "ROOT", root),
                patch.object(docker_local, "up", return_value=0) as start,
                patch.object(docker_local.Docker, "compose", return_value=CompletedProcess([], 0)) as compose,
            ):
                self.assertEqual(docker_local.main(["up", "--version", version]), 0)
                self.assertEqual(start.call_args.args[1], version)
                self.assertEqual((root / ".source-commit").read_text().strip(), version)
                self.assertEqual(docker_local.main(["compose", "up", "-d", "--wait"]), 0)
                compose.assert_called_once_with(["up", "-d", "--wait"])

    def test_archive_version_and_explicit_version_are_strict_and_do_not_use_parent_git(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(docker_local.subprocess, "run") as process:
                self.assertIsNone(docker_local.source_version(root))
                with self.assertRaises(RuntimeError):
                    docker_local.source_version(root, required=True)
                (root / ".source-commit").write_text("b" * 40 + "\n", encoding="utf-8-sig")
                self.assertEqual(docker_local.source_version(root, required=True), "b" * 40)
                self.assertEqual(docker_local.source_version(root, "A" * 40), "a" * 40)
                process.assert_not_called()
            for invalid in ("dev", "5236c48", "a" * 39, "g" * 40, "a" * 40 + ";echo hi"):
                with self.subTest(invalid=invalid), self.assertRaises(RuntimeError):
                    docker_local.source_version(root, invalid)


class ComposeProtectionTests(unittest.TestCase):
    def test_scope_and_volume_deletion_are_protected(self):
        dangerous = [
            ["down", "-v"], ["down", "--volumes"], ["down", "--volumes=true"],
            ["rm", "-fv"], ["volume", "prune"], ["system", "prune"],
            ["up", "--project-name", "campusdata-dev"], ["ps", "--file=other.yaml"],
            ["ps", "-pcampusdata-dev"], ["up", "-fother.yaml"],
            ["config"], ["config", "--environment"], ["config", "--format", "json"],
        ]
        for arguments in dangerous:
            with self.subTest(arguments=arguments), self.assertRaises(RuntimeError):
                docker_local.safe_compose_arguments(arguments)
        safe = [
            ["down"], ["stop", "db"], ["start", "db"], ["up", "-d", "--wait"],
            ["exec", "-T", "api", "id"], ["logs", "--tail", "20", "worker"],
            ["config", "--quiet"], ["config", "--services"],
        ]
        for arguments in safe:
            with self.subTest(arguments=arguments):
                self.assertEqual(docker_local.safe_compose_arguments(arguments), arguments)


if __name__ == "__main__":
    unittest.main()
