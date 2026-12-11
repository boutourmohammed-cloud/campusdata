"""Isolation des tests : seule la base PostgreSQL campus_test peut être modifiée.

La vérification s'exécute avant la collecte des modules qui importent app.
Chaque scénario repart avec des tables vides. Ne pas utiliser cette base
pour conserver des données : les tests en effacent les lignes métier.
"""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url

TEST_DATABASE = "campus_test"


def require_test_database():
    """Échouer avant tout accès SQL si la cible n'est pas la base dédiée."""
    try:
        url = make_url(os.environ.get("DATABASE_URL", ""))
    except Exception:
        raise pytest.UsageError(
            "Tests refuses : definir DATABASE_URL vers PostgreSQL /campus_test."
        ) from None
    if url.drivername != "postgresql+psycopg" or url.database != TEST_DATABASE:
        raise pytest.UsageError(
            "Tests refuses : DATABASE_URL doit cibler postgresql+psycopg et "
            "la base campus_test exactement. La base campus ne sera pas touchee."
        )
    return url


# Ne jamais importer l'application au-dessus de cette barrière : son engine
# est configuré dès l'import à partir de DATABASE_URL.
require_test_database()


@pytest.fixture(scope="session", autouse=True)
def isolated_schema():
    from app import models  # noqa: F401
    from app.database import Base, engine

    require_test_database()
    if engine.url.database != TEST_DATABASE:
        raise pytest.UsageError("L'engine importe ne cible pas campus_test.")
    with engine.connect() as connection:
        actual = connection.scalar(text("SELECT current_database()"))
        if actual != TEST_DATABASE:
            raise pytest.UsageError("La connexion effective ne cible pas campus_test.")
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def empty_database(isolated_schema):
    from app.database import engine

    def clear():
        require_test_database()
        if engine.url.database != TEST_DATABASE:
            raise pytest.UsageError("Nettoyage refuse hors campus_test.")
        with engine.begin() as connection:
            connection.execute(text("TRUNCATE TABLE datasets CASCADE"))

    clear()
    yield
    clear()


@pytest.fixture
def client():
    from app.main import app

    # Lire la vraie réponse HTTP 500, sans confondre une exception Python
    # renvoyée par TestClient avec une réponse métier attendue.
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
