"""Configuración común de los tests.

Los tests corren contra un PostgreSQL descartable (Docker local o el service
container de GitHub Actions), nunca contra Neon.

Las variables de entorno se fijan ANTES de importar la app: load_dotenv() no
sobreescribe variables ya definidas, así que el backend/.env local no se usa.
"""
import os
from urllib.parse import urlparse

import pytest

# --- Entorno de test: debe fijarse antes de importar main/database/auth ---
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    pytest.exit(
        "Falta TEST_DATABASE_URL. Apuntá a un PostgreSQL local descartable "
        "(por ejemplo postgresql://postgres:test@127.0.0.1:55432/agenda_test).",
        returncode=1,
    )

host = (urlparse(TEST_DATABASE_URL).hostname or "").lower()
if host not in ("localhost", "127.0.0.1", "::1"):
    pytest.exit(
        f"TEST_DATABASE_URL apunta a {host!r}, que no es local. "
        "Los tests solo pueden correr contra una base descartable local.",
        returncode=1,
    )

os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["JWT_SECRET"] = "clave-solo-para-tests-" + "x" * 32
os.environ["CORS_ORIGINS"] = "http://localhost:5173"

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from database import engine  # noqa: E402
from main import app  # noqa: E402

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PASSWORD_VALIDO = "contrasena-segura-123"


@pytest.fixture(scope="session", autouse=True)
def migrar_base():
    """Aplica las migraciones de Alembic; si fallan, la sesión de tests falla."""
    cfg = Config(os.path.join(BACKEND_DIR, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(BACKEND_DIR, "alembic"))
    command.upgrade(cfg, "head")
    yield


@pytest.fixture(autouse=True)
def base_limpia(migrar_base):
    """Deja las tablas de negocio vacías antes de cada test."""
    with engine.begin() as conn:
        conn.execute(
            text("TRUNCATE password_reset_tokens, contactos, usuarios RESTART IDENTITY CASCADE")
        )
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def registrarse(client):
    """Registra un usuario único y devuelve (token, datos)."""
    contador = {"n": 0}

    def _registrarse(nombre="Usuario Prueba", email=None, password=PASSWORD_VALIDO):
        contador["n"] += 1
        if email is None:
            email = f"user{contador['n']}@example.com"
        resp = client.post(
            "/auth/registro",
            json={"nombre": nombre, "email": email, "password": password},
        )
        assert resp.status_code == 201, resp.text
        token = resp.json()["access_token"]
        return token, {"nombre": nombre, "email": email, "password": password}

    return _registrarse


@pytest.fixture
def auth_headers():
    """Convierte un token en header Authorization Bearer."""

    def _headers(token):
        return {"Authorization": f"Bearer {token}"}

    return _headers
