"""Tests de recuperación y restablecimiento de contraseña (Etapa 6c)."""
import hashlib
from datetime import datetime, timedelta, timezone

import pytest

import auth_routes
import email_sender
import models
from database import SessionLocal

PASSWORD_NUEVA = "nueva-contrasena-segura-456"


class RelojFalso:
    def __init__(self, ahora=1000.0):
        self.ahora = ahora

    def __call__(self):
        return self.ahora


@pytest.fixture(autouse=True)
def limite_recuperacion_limpio():
    reloj_original = auth_routes.limitador_recuperacion._reloj
    auth_routes.limitador_recuperacion._reloj = lambda: 1000.0
    auth_routes.limitador_recuperacion.reiniciar()
    yield
    auth_routes.limitador_recuperacion.reiniciar()
    auth_routes.limitador_recuperacion._reloj = reloj_original


@pytest.fixture
def emails_enviados(monkeypatch):
    enviados = []

    def falso(destinatario, enlace):
        enviados.append({"destinatario": destinatario, "enlace": enlace})

    monkeypatch.setattr(email_sender, "enviar_email_recuperacion", falso)
    return enviados


def _token(enlace):
    return enlace.split("restablecer=", 1)[1].split("&", 1)[0]


def _solicitar(client, email):
    return client.post("/auth/recuperar", json={"email": email})


def _restablecer(client, token, password=PASSWORD_NUEVA):
    return client.post("/auth/restablecer", json={"token": token, "password": password})


def test_recuperar_responde_igual_exista_o_no_el_email(client, registrarse, emails_enviados):
    _, datos = registrarse(email="existe@example.com")

    existente = _solicitar(client, datos["email"])
    inexistente = _solicitar(client, "no-existe@example.com")

    assert existente.status_code == 202
    assert inexistente.status_code == 202
    assert existente.json() == inexistente.json()
    assert existente.json()["detail"]
    assert len(emails_enviados) == 1
    assert emails_enviados[0]["destinatario"] == "existe@example.com"


def test_recuperar_guarda_solo_el_hash_y_vence_en_30_minutos(
    client, registrarse, emails_enviados, monkeypatch
):
    monkeypatch.setenv("FRONTEND_URL", "https://agenda.example.com")
    _, datos = registrarse(email="hash@example.com")

    assert _solicitar(client, "  Hash@Example.COM ").status_code == 202
    enlace = emails_enviados[0]["enlace"]
    assert enlace.startswith("https://agenda.example.com/?restablecer=")
    token = _token(enlace)
    assert len(token) >= 32

    db = SessionLocal()
    try:
        registro = db.query(models.PasswordResetToken).one()
        assert registro.token_hash == hashlib.sha256(token.encode()).hexdigest()
        assert registro.token_hash != token
        assert registro.usado_en is None
        restante = registro.expira_en - datetime.now(timezone.utc)
        assert timedelta(minutes=29) < restante <= timedelta(minutes=30, seconds=5)
    finally:
        db.close()


def test_recuperar_no_envia_email_a_cuenta_solo_google(client, emails_enviados):
    db = SessionLocal()
    try:
        db.add(
            models.Usuario(
                nombre="Solo Google",
                email="sologoogle@example.com",
                password_hash=None,
                google_id="google-123",
            )
        )
        db.commit()
    finally:
        db.close()

    resp = _solicitar(client, "sologoogle@example.com")
    assert resp.status_code == 202
    assert emails_enviados == []
    db = SessionLocal()
    try:
        assert db.query(models.PasswordResetToken).count() == 0
    finally:
        db.close()


def test_recuperar_invalida_el_token_anterior(client, registrarse, emails_enviados):
    _, datos = registrarse(email="varios@example.com")
    assert _solicitar(client, datos["email"]).status_code == 202
    primero = _token(emails_enviados[0]["enlace"])
    assert _solicitar(client, datos["email"]).status_code == 202
    segundo = _token(emails_enviados[1]["enlace"])

    assert _restablecer(client, primero).status_code == 400
    assert _restablecer(client, segundo).status_code == 200


def test_restablecer_cambia_password_y_es_un_solo_uso(client, registrarse, emails_enviados):
    _, datos = registrarse(email="unico@example.com")
    assert _solicitar(client, datos["email"]).status_code == 202
    token = _token(emails_enviados[0]["enlace"])

    assert _restablecer(client, token).status_code == 200
    assert _restablecer(client, token).status_code == 400
    assert _restablecer(client, token, "otra-contrasena-789").status_code == 400

    db = SessionLocal()
    try:
        registro = db.query(models.PasswordResetToken).one()
        assert registro.usado_en is not None
        usuario = db.query(models.Usuario).filter_by(email="unico@example.com").one()
        assert usuario.password_changed_at is not None
        assert usuario.password_hash is not None
    finally:
        db.close()


def test_restablecer_rechaza_token_invalido(client):
    assert _restablecer(client, "esto-no-es-un-token").status_code == 400


def test_restablecer_rechaza_token_vencido(client, registrarse, emails_enviados):
    _, datos = registrarse(email="vencido@example.com")
    assert _solicitar(client, datos["email"]).status_code == 202
    token = _token(emails_enviados[0]["enlace"])

    db = SessionLocal()
    try:
        registro = db.query(models.PasswordResetToken).one()
        registro.expira_en = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    finally:
        db.close()

    assert _restablecer(client, token).status_code == 400


@pytest.mark.parametrize("password", ["corta", "a" * 73, "contraseña-" + "é" * 40])
def test_restablecer_valida_largo_y_bytes_de_la_password(
    client, registrarse, emails_enviados, password
):
    _, datos = registrarse(email="debil@example.com")
    assert _solicitar(client, datos["email"]).status_code == 202
    token = _token(emails_enviados[0]["enlace"])

    assert _restablecer(client, token, password).status_code == 422


def test_login_con_password_vieja_falla_y_con_nueva_funciona(
    client, registrarse, emails_enviados
):
    _, datos = registrarse(email="cambio@example.com")
    assert _solicitar(client, datos["email"]).status_code == 202
    token = _token(emails_enviados[0]["enlace"])
    assert _restablecer(client, token).status_code == 200

    vieja = client.post(
        "/auth/login", json={"email": datos["email"], "password": datos["password"]}
    )
    assert vieja.status_code == 401
    nueva = client.post(
        "/auth/login", json={"email": datos["email"], "password": PASSWORD_NUEVA}
    )
    assert nueva.status_code == 200


def test_restablecer_invalida_tokens_jwt_emitidos_antes(
    client, registrarse, emails_enviados, auth_headers
):
    import time

    token_viejo, datos = registrarse(email="sesion@example.com")
    assert client.get("/auth/me", headers=auth_headers(token_viejo)).status_code == 200
    time.sleep(0.01)

    assert _solicitar(client, datos["email"]).status_code == 202
    reset = _token(emails_enviados[0]["enlace"])
    assert _restablecer(client, reset).status_code == 200

    assert client.get("/auth/me", headers=auth_headers(token_viejo)).status_code == 401
    nueva = client.post(
        "/auth/login", json={"email": datos["email"], "password": PASSWORD_NUEVA}
    )
    token_nuevo = nueva.json()["access_token"]
    assert client.get("/auth/me", headers=auth_headers(token_nuevo)).status_code == 200


def test_recuperar_limita_a_tres_solicitudes_por_15_minutos(
    client, registrarse, emails_enviados
):
    _, datos = registrarse(email="limite@example.com")
    reloj = RelojFalso()
    auth_routes.limitador_recuperacion._reloj = reloj

    for _ in range(3):
        assert _solicitar(client, datos["email"]).status_code == 202
    cuarta = _solicitar(client, datos["email"])
    assert cuarta.status_code == 429
    assert int(cuarta.headers["Retry-After"]) > 0
    assert len(emails_enviados) == 3

    reloj.ahora += 15 * 60 + 1
    assert _solicitar(client, datos["email"]).status_code == 202


def test_restablecer_limpia_el_bloqueo_de_login(client, registrarse, emails_enviados):
    _, datos = registrarse(email="desbloqueo@example.com")
    for _ in range(5):
        assert (
            client.post(
                "/auth/login",
                json={"email": datos["email"], "password": "incorrecta-123"},
            ).status_code
            == 401
        )
    assert (
        client.post(
            "/auth/login", json={"email": datos["email"], "password": datos["password"]}
        ).status_code
        == 429
    )

    assert _solicitar(client, datos["email"]).status_code == 202
    token = _token(emails_enviados[0]["enlace"])
    assert _restablecer(client, token).status_code == 200
    assert (
        client.post(
            "/auth/login", json={"email": datos["email"], "password": PASSWORD_NUEVA}
        ).status_code
        == 200
    )


def test_recuperar_valida_formato_de_email(client):
    assert _solicitar(client, "no-es-email").status_code == 422
