"""Tests del login con Google OAuth (Etapa 6b).

La verificación del ID token se monkeypatchea: no se llama a Google.
"""
import time

import bcrypt
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

import auth_routes
import google_auth
import models
from database import SessionLocal

CLIENT_ID = "cliente-de-prueba.apps.googleusercontent.com"


def _claims(**extra):
    ahora = int(time.time())
    datos = {
        "sub": "google-123",
        "email": "nuevo@gmail.com",
        "email_verified": True,
        "name": "Nuevo Google",
        "aud": CLIENT_ID,
        "iss": "https://accounts.google.com",
        "iat": ahora,
        "exp": ahora + 3600,
    }
    datos.update(extra)
    return datos


@pytest.fixture(autouse=True)
def google_configurado(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", CLIENT_ID)


def _mock_verificar(monkeypatch, claims):
    monkeypatch.setattr(
        google_auth, "verificar_id_token_google", lambda token: claims
    )


def _login_google(client, credential="token-falso"):
    return client.post("/auth/google", json={"credential": credential})


def test_usuario_nuevo_se_crea_con_google_id_sin_password(client, monkeypatch):
    _mock_verificar(monkeypatch, _claims())
    resp = _login_google(client)
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    assert resp.json()["token_type"] == "bearer"

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "nuevo@gmail.com"
    assert me.json()["nombre"] == "Nuevo Google"

    db = SessionLocal()
    try:
        usuario = db.query(models.Usuario).filter_by(email="nuevo@gmail.com").one()
        assert usuario.google_id == "google-123"
        assert usuario.password_hash is None
    finally:
        db.close()


def test_usuario_ya_vinculado_inicia_sesion(client, monkeypatch):
    _mock_verificar(monkeypatch, _claims())
    primero = _login_google(client)
    assert primero.status_code == 200
    segundo = _login_google(client)
    assert segundo.status_code == 200
    assert segundo.json()["access_token"]

    db = SessionLocal()
    try:
        assert db.query(models.Usuario).filter_by(google_id="google-123").count() == 1
    finally:
        db.close()


def test_email_existente_se_vincula_si_google_lo_verifica(client, registrarse, monkeypatch):
    _, datos = registrarse(email="vinculado@example.com")
    _mock_verificar(monkeypatch, _claims(sub="google-vinc", email="vinculado@example.com"))

    resp = _login_google(client)
    assert resp.status_code == 200, resp.text

    db = SessionLocal()
    try:
        usuario = db.query(models.Usuario).filter_by(email="vinculado@example.com").one()
        assert usuario.google_id == "google-vinc"
        assert usuario.password_hash is not None
    finally:
        db.close()

    # La contraseña local sigue funcionando
    login = client.post(
        "/auth/login",
        json={"email": datos["email"], "password": datos["password"]},
    )
    assert login.status_code == 200


def test_email_existente_con_otro_google_id_responde_409(client, monkeypatch):
    _mock_verificar(monkeypatch, _claims(sub="google-uno", email="conflicto@example.com"))
    assert _login_google(client).status_code == 200

    _mock_verificar(monkeypatch, _claims(sub="google-dos", email="conflicto@example.com"))
    assert _login_google(client).status_code == 409


def test_email_no_verificado_es_rechazado_sin_crear_usuario(client, monkeypatch):
    _mock_verificar(monkeypatch, _claims(sub="google-sin-verificar", email_verified=False))
    assert _login_google(client).status_code == 401

    db = SessionLocal()
    try:
        assert db.query(models.Usuario).filter_by(email="nuevo@gmail.com").count() == 0
    finally:
        db.close()


def test_token_invalido_responde_401(client, monkeypatch):
    def fallar(token):
        raise google_auth.TokenGoogleInvalido("Token de Google inválido")

    monkeypatch.setattr(google_auth, "verificar_id_token_google", fallar)
    assert _login_google(client).status_code == 401


def test_sin_google_client_id_responde_503(client, monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    assert _login_google(client).status_code == 503


def test_cuenta_solo_google_no_puede_login_con_password(client, monkeypatch):
    _mock_verificar(monkeypatch, _claims(sub="google-solo", email="sologoogle@gmail.com"))
    assert _login_google(client).status_code == 200

    resp = client.post(
        "/auth/login",
        json={"email": "sologoogle@gmail.com", "password": "cualquier-password"},
    )
    assert resp.status_code == 401


def test_registro_normal_no_permite_email_ya_vinculado(client, monkeypatch):
    _mock_verificar(monkeypatch, _claims(sub="google-reg", email="google-reg@example.com"))
    assert _login_google(client).status_code == 200

    resp = client.post(
        "/auth/registro",
        json={"nombre": "Otro", "email": "google-reg@example.com", "password": "contrasena-123"},
    )
    assert resp.status_code == 409


# --- Verificador real (sin red) ---

def test_verificador_real_acepta_token_rs256_valido(monkeypatch):
    clave_privada = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    class ClienteFalso:
        def get_signing_key_from_jwt(self, token):
            return type("Clave", (), {"key": clave_privada.public_key()})()

    monkeypatch.setattr(google_auth, "_obtener_jwk_client", lambda: ClienteFalso())
    token = jwt.encode(_claims(), clave_privada, algorithm="RS256")
    claims = google_auth.verificar_id_token_google(token)
    assert claims["email"] == "nuevo@gmail.com"


def test_verificador_real_rechaza_email_no_verificado(monkeypatch):
    clave_privada = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    class ClienteFalso:
        def get_signing_key_from_jwt(self, token):
            return type("Clave", (), {"key": clave_privada.public_key()})()

    monkeypatch.setattr(google_auth, "_obtener_jwk_client", lambda: ClienteFalso())
    token = jwt.encode(_claims(email_verified=False), clave_privada, algorithm="RS256")
    with pytest.raises(google_auth.TokenGoogleInvalido):
        google_auth.verificar_id_token_google(token)


def test_verificador_real_rechaza_audiencia_incorrecta(monkeypatch):
    clave_privada = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    class ClienteFalso:
        def get_signing_key_from_jwt(self, token):
            return type("Clave", (), {"key": clave_privada.public_key()})()

    monkeypatch.setattr(google_auth, "_obtener_jwk_client", lambda: ClienteFalso())
    token = jwt.encode(_claims(aud="otro-cliente"), clave_privada, algorithm="RS256")
    with pytest.raises(google_auth.TokenGoogleInvalido):
        google_auth.verificar_id_token_google(token)
