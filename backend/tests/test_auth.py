"""Tests de registro, login y /auth/me."""
import threading
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

import auth_routes
from conftest import PASSWORD_VALIDO
from main import app


def test_registro_valido_devuelve_token(client):
    resp = client.post(
        "/auth/registro",
        json={"nombre": "Ana", "email": "ana@example.com", "password": PASSWORD_VALIDO},
    )
    assert resp.status_code == 201
    cuerpo = resp.json()
    assert cuerpo["token_type"] == "bearer"
    assert cuerpo["access_token"]


def test_registro_email_duplicado_409(client):
    datos = {"nombre": "Ana", "email": "ana@example.com", "password": PASSWORD_VALIDO}
    assert client.post("/auth/registro", json=datos).status_code == 201
    resp = client.post("/auth/registro", json={**datos, "nombre": "Otra Ana"})
    assert resp.status_code == 409


def test_registro_normaliza_email_y_detecta_duplicado_por_variantes(client):
    datos = {"nombre": "Ana", "email": "  Ana@Example.COM ", "password": PASSWORD_VALIDO}
    assert client.post("/auth/registro", json=datos).status_code == 201
    for variante in ("ana@example.com", "ANA@EXAMPLE.COM", " ana@example.com "):
        resp = client.post(
            "/auth/registro",
            json={**datos, "email": variante},
        )
        assert resp.status_code == 409, variante


def test_registro_concurrente_con_mismo_email_no_da_500(monkeypatch):
    barrera = threading.Barrier(2, timeout=5)
    hashear_original = auth_routes.hashear_password

    def hashear_coordinado(password):
        barrera.wait()
        return hashear_original(password)

    monkeypatch.setattr(auth_routes, "hashear_password", hashear_coordinado)
    datos = {
        "nombre": "Carrera",
        "email": "carrera@example.com",
        "password": PASSWORD_VALIDO,
    }

    def registrar():
        with TestClient(app, raise_server_exceptions=False) as c:
            return c.post("/auth/registro", json=datos).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        estados = sorted(pool.map(lambda _: registrar(), range(2)))

    assert estados == [201, 409]


def test_login_correcto_devuelve_token_utilizable(client, registrarse, auth_headers):
    _, datos = registrarse(email="login@example.com")
    resp = client.post(
        "/auth/login",
        json={"email": datos["email"], "password": datos["password"]},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]

    me = client.get("/auth/me", headers=auth_headers(token))
    assert me.status_code == 200


def test_login_normaliza_email(client, registrarse):
    _, datos = registrarse(email="normalizado@example.com")
    resp = client.post(
        "/auth/login",
        json={"email": "  Normalizado@Example.COM ", "password": datos["password"]},
    )
    assert resp.status_code == 200


def test_login_password_incorrecta_401(client, registrarse):
    _, datos = registrarse(email="malpass@example.com")
    resp = client.post(
        "/auth/login",
        json={"email": datos["email"], "password": "otra-contrasena-distinta"},
    )
    assert resp.status_code == 401


def test_login_email_inexistente_401(client):
    resp = client.post(
        "/auth/login",
        json={"email": "no-existe@example.com", "password": PASSWORD_VALIDO},
    )
    assert resp.status_code == 401


def test_me_devuelve_usuario_sin_password_hash(client, registrarse, auth_headers):
    token, datos = registrarse(nombre="Ana", email="me@example.com")
    resp = client.get("/auth/me", headers=auth_headers(token))
    assert resp.status_code == 200
    assert resp.json() == {"id": 1, "nombre": "Ana", "email": "me@example.com"}
    assert "password_hash" not in resp.json()


def test_token_invalido_rechazado(client, registrarse, auth_headers):
    token, _ = registrarse()
    me_ok = client.get("/auth/me", headers=auth_headers(token))
    assert me_ok.status_code == 200

    for malo in ("esto.no.es-un-jwt", "eyJhbGciOiJIUzI1NiJ9.e30.firma-mala"):
        resp = client.get("/auth/me", headers=auth_headers(malo))
        assert resp.status_code == 401, malo


def test_me_sin_token_rechazado(client):
    resp = client.get("/auth/me")
    assert resp.status_code in (401, 403)
