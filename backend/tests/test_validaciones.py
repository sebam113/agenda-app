"""Tests de validaciones de entrada (Etapa 2)."""
import pytest

import models
from database import SessionLocal

PASSWORD_VALIDO = "contrasena-segura-123"

# Email válido de exactamente 150 caracteres (local de 1 char y dominio de 148)
EMAIL_150 = "a@" + "b" * 63 + "." + "c" * 63 + "." + "d" * 16 + ".com"
EMAIL_151 = "a@" + "b" * 63 + "." + "c" * 63 + "." + "d" * 17 + ".com"
assert len(EMAIL_150) == 150 and len(EMAIL_151) == 151

CONTACTO = {
    "nombre": "Bruno",
    "email": "bruno@example.com",
    "telefono": "351-555-1234",
    "nota": "Cliente de prueba",
}


# --- Contraseña: límite de 72 bytes (no caracteres) ---


def test_registro_password_72_bytes_ascii_ok_y_login(client, auth_headers):
    password = "x" * 72
    resp = client.post(
        "/auth/registro",
        json={"nombre": "Ana", "email": "ok72@example.com", "password": password},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    assert client.get("/auth/me", headers=auth_headers(token)).status_code == 200

    login = client.post(
        "/auth/login", json={"email": "ok72@example.com", "password": password}
    )
    assert login.status_code == 200


def test_registro_password_73_bytes_ascii_422(client):
    resp = client.post(
        "/auth/registro",
        json={"nombre": "Ana", "email": "mal73@example.com", "password": "x" * 73},
    )
    assert resp.status_code == 422


def test_registro_password_multibyte_74_bytes_37_chars_422(client):
    # 37 "ñ" = 37 caracteres pero 74 bytes UTF-8
    password = "ñ" * 37
    assert len(password) == 37 and len(password.encode("utf-8")) == 74
    resp = client.post(
        "/auth/registro",
        json={"nombre": "Ana", "email": "multi74@example.com", "password": password},
    )
    assert resp.status_code == 422


def test_registro_password_multibyte_72_bytes_36_chars_ok(client):
    password = "ñ" * 36
    assert len(password.encode("utf-8")) == 72
    resp = client.post(
        "/auth/registro",
        json={"nombre": "Ana", "email": "multi72@example.com", "password": password},
    )
    assert resp.status_code == 201, resp.text


def test_login_password_mas_de_72_bytes_422(client, registrarse):
    registrarse(email="login72@example.com")
    resp = client.post(
        "/auth/login",
        json={"email": "login72@example.com", "password": "x" * 73},
    )
    assert resp.status_code == 422


def test_login_password_72_bytes_incorrecta_401(client, registrarse):
    registrarse(email="login72b@example.com")
    resp = client.post(
        "/auth/login",
        json={"email": "login72b@example.com", "password": "y" * 72},
    )
    assert resp.status_code == 401


# --- Email: formato y largo ---


@pytest.mark.parametrize(
    "email",
    ["sin-arroba", "a@b", "a @b.com", "a@", "ana@", "ana@@example.com", "   "],
)
def test_registro_email_invalido_422(client, email):
    resp = client.post(
        "/auth/registro",
        json={"nombre": "Ana", "email": email, "password": PASSWORD_VALIDO},
    )
    assert resp.status_code == 422, email


@pytest.mark.parametrize(
    "email",
    ["ana+etiqueta@example.com", "ana@sub.example.com", "ana@example.co.uk"],
)
def test_registro_email_valido_201(client, email):
    resp = client.post(
        "/auth/registro",
        json={"nombre": "Ana", "email": email, "password": PASSWORD_VALIDO},
    )
    assert resp.status_code == 201, email


def test_registro_email_150_ok_y_151_422(client):
    ok = client.post(
        "/auth/registro",
        json={"nombre": "Ana", "email": EMAIL_150, "password": PASSWORD_VALIDO},
    )
    assert ok.status_code == 201, ok.text

    largo = client.post(
        "/auth/registro",
        json={"nombre": "Ana", "email": EMAIL_151, "password": PASSWORD_VALIDO},
    )
    assert largo.status_code == 422


def test_contacto_email_se_valida_en_post_put_patch(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)

    assert (
        client.post("/contactos", json={**CONTACTO, "email": "no-es-email"}, headers=headers).status_code
        == 422
    )
    creado = client.post("/contactos", json=CONTACTO, headers=headers).json()
    cid = creado["id"]

    assert (
        client.put(f"/contactos/{cid}", json={**CONTACTO, "email": "mal@correo"}, headers=headers).status_code
        == 422
    )
    assert (
        client.patch(f"/contactos/{cid}", json={"email": "otro-malo"}, headers=headers).status_code
        == 422
    )

    # No se modificó nada
    assert client.get("/contactos", headers=headers).json()["items"] == [creado]


def test_registro_email_con_espacios_se_recorta(client):
    resp = client.post(
        "/auth/registro",
        json={
            "nombre": "Ana",
            "email": "  espacios@example.com  ",
            "password": PASSWORD_VALIDO,
        },
    )
    assert resp.status_code == 201, resp.text
    login = client.post(
        "/auth/login",
        json={"email": "espacios@example.com", "password": PASSWORD_VALIDO},
    )
    assert login.status_code == 200


# --- Nombre obligatorio y largo máximo ---


@pytest.mark.parametrize("nombre", ["", "   ", "\t\n"])
def test_registro_nombre_vacio_blanco_422(client, nombre):
    resp = client.post(
        "/auth/registro",
        json={"nombre": nombre, "email": "nombre@example.com", "password": PASSWORD_VALIDO},
    )
    assert resp.status_code == 422, repr(nombre)


def test_registro_nombre_100_ok_y_101_422(client):
    ok = client.post(
        "/auth/registro",
        json={"nombre": "n" * 100, "email": "n100@example.com", "password": PASSWORD_VALIDO},
    )
    assert ok.status_code == 201

    largo = client.post(
        "/auth/registro",
        json={"nombre": "n" * 101, "email": "n101@example.com", "password": PASSWORD_VALIDO},
    )
    assert largo.status_code == 422


def test_registro_nombre_se_recorta(client):
    resp = client.post(
        "/auth/registro",
        json={"nombre": "  Ana  ", "email": "recorte@example.com", "password": PASSWORD_VALIDO},
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["nombre"] == "Ana"


def test_contacto_nombre_obligatorio_y_largo(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)

    for nombre in ("", "   ", "n" * 101):
        resp = client.post(
            "/contactos", json={**CONTACTO, "nombre": nombre}, headers=headers
        )
        assert resp.status_code == 422, repr(nombre)

    creado = client.post("/contactos", json=CONTACTO, headers=headers).json()
    cid = creado["id"]
    assert (
        client.put(f"/contactos/{cid}", json={**CONTACTO, "nombre": "   "}, headers=headers).status_code
        == 422
    )
    assert (
        client.patch(f"/contactos/{cid}", json={"nombre": ""}, headers=headers).status_code
        == 422
    )


# --- Largos máximos en contactos ---


def test_contacto_limites_de_campos(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)

    en_limite = {
        "nombre": "n" * 100,
        "email": EMAIL_150,
        "telefono": "9" * 30,
        "nota": "a" * 2000,
    }
    ok = client.post("/contactos", json=en_limite, headers=headers)
    assert ok.status_code == 200, ok.text
    assert ok.json()["telefono"] == "9" * 30
    assert ok.json()["nota"] == "a" * 2000

    fuera_de_limite = {
        "nombre": "n" * 101,
        "email": EMAIL_151,
        "telefono": "9" * 31,
        "nota": "a" * 2001,
    }
    for campo, valor in fuera_de_limite.items():
        resp = client.post(
            "/contactos", json={**en_limite, campo: valor}, headers=headers
        )
        assert resp.status_code == 422, campo


def test_patch_respeta_limites(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    creado = client.post("/contactos", json=CONTACTO, headers=headers).json()
    cid = creado["id"]

    assert (
        client.patch(f"/contactos/{cid}", json={"telefono": "9" * 31}, headers=headers).status_code
        == 422
    )
    assert (
        client.patch(f"/contactos/{cid}", json={"nota": "a" * 2001}, headers=headers).status_code
        == 422
    )


# --- PATCH: rechazar null en cualquier campo ---


@pytest.mark.parametrize("campo", ["nombre", "email", "telefono", "nota"])
def test_patch_rechaza_null_en_todos_los_campos(client, registrarse, auth_headers, campo):
    token, _ = registrarse()
    headers = auth_headers(token)
    creado = client.post("/contactos", json=CONTACTO, headers=headers).json()
    cid = creado["id"]

    resp = client.patch(f"/contactos/{cid}", json={campo: None}, headers=headers)
    assert resp.status_code == 422, campo
    assert client.get("/contactos", headers=headers).json()["items"] == [creado]


def test_patch_vacio_es_no_op(client, registrarse, auth_headers):
    token, _ = registrarse()
    headers = auth_headers(token)
    creado = client.post("/contactos", json=CONTACTO, headers=headers).json()

    resp = client.patch(f"/contactos/{creado['id']}", json={}, headers=headers)
    assert resp.status_code == 200
    assert resp.json() == creado


# --- Datos legacy: la respuesta no revalida filas existentes ---


def test_get_contactos_no_valida_filas_legacy(client, registrarse, auth_headers):
    token, _ = registrarse(email="legacy@example.com")
    headers = auth_headers(token)
    usuario_id = client.get("/auth/me", headers=headers).json()["id"]

    # Fila insertada directamente en DB: email inválido y nota > 2000
    db = SessionLocal()
    try:
        legacy = models.Contacto(
            usuario_id=usuario_id,
            nombre="Fila Legacy",
            email="esto-no-es-un-email",
            telefono="123",
            nota="z" * 2500,
        )
        db.add(legacy)
        db.commit()
        db.refresh(legacy)
    finally:
        db.close()

    resp = client.get("/contactos", headers=headers)
    assert resp.status_code == 200, resp.text
    assert len(resp.json()["items"]) == 1
    fila = resp.json()["items"][0]
    assert fila["email"] == "esto-no-es-un-email"
    assert fila["nota"] == "z" * 2500
