"""Santé du processus : les contrats métier sont couverts dans les autres modules."""

import socket

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import main
from app.database import engine, get_session


def test_liveness(client):
    """Le contrat minimal de santé du processus reste disponible sans SQL."""
    assert client.get("/health/live").json() == {"status": "ok"}


def test_version(client):
    """La route de version expose la clé attendue par la vérification release."""
    assert "version" in client.get("/api/version").json()


def test_unreachable_database_keeps_liveness_but_returns_generic_503(client, monkeypatch):
    """Connexion PostgreSQL réellement refusée ; aucun détail du DSN dans HTTP."""
    # Réserver un port local sans écouter empêche une autre application de
    # s'y installer pendant ce test, sans arrêter la vraie base des tests.
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        unavailable = create_engine(
            engine.url.set(host="127.0.0.1", port=reserved.getsockname()[1]),
            connect_args={"connect_timeout": 1},
        )

        def disconnected_session():
            with Session(unavailable) as session:
                yield session

        monkeypatch.setattr(main, "engine", unavailable)
        main.app.dependency_overrides[get_session] = disconnected_session
        try:
            assert client.get("/health/live").json() == {"status": "ok"}
            assert client.get("/api/version").status_code == 200
            for path in ("/health/ready", "/api/datasets"):
                response = client.get(path)
                assert response.status_code == 503
                assert response.json() == {"detail": "Database unavailable"}
        finally:
            main.app.dependency_overrides.pop(get_session, None)
            unavailable.dispose()

