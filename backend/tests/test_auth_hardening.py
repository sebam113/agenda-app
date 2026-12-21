"""Tests de endurecimiento de autenticación (Etapa 3)."""
import os
import subprocess
import sys

import pytest

import auth
import auth_routes
from login_limiter import LimitadorLogin


class RelojFalso:
    def __init__(self, ahora=1000.0):
        self.ahora = ahora

    def __call__(self):
        return self.ahora


@pytest.fixture(autouse=True)
def limitador_limpio():
    reloj_original = auth_routes.limitador._reloj
    auth_routes.limitador.reiniciar()
    yield
    auth_routes.limitador.reiniciar()
    auth_routes.limitador._reloj = reloj_original


# --- Limitador de intentos de login (endpoint) ---


def _login(client, email, password):
    return client.post("/auth/login", json={"email": email, "password": password})


def test_quinto_fallo_es_401_y_sexto_es_429(client, registrarse):
    _, datos = registrarse(email="bloqueo@example.com")
    for _ in range(5):
        assert _login(client, datos["email"], "incorrecta-123").status_code == 401

    resp = _login(client, datos["email"], datos["password"])
    assert resp.status_code == 429
    assert int(resp.headers["Retry-After"]) > 0


def test_429_antes_de_verificar_password(client, registrarse):
    _, datos = registrarse(email="temprano@example.com")
    for _ in range(5):
        _login(client, datos["email"], "incorrecta-123")
    # Aunque la contraseña sea correcta, el bloqueo se aplica antes de bcrypt
    assert _login(client, datos["email"], datos["password"]).status_code == 429


def test_bloqueo_expira_a_los_15_minutos(client, registrarse):
    _, datos = registrarse(email="expira@example.com")
    auth_routes.limitador._reloj = RelojFalso()
    for _ in range(5):
        _login(client, datos["email"], "incorrecta-123")
    assert _login(client, datos["email"], datos["password"]).status_code == 429

    auth_routes.limitador._reloj.ahora += 15 * 60 + 1
    assert _login(client, datos["email"], datos["password"]).status_code == 200


def test_retry_after_baja_con_el_tiempo(client, registrarse):
    _, datos = registrarse(email="retry@example.com")
    reloj = RelojFalso()
    auth_routes.limitador._reloj = reloj
    for _ in range(5):
        _login(client, datos["email"], "incorrecta-123")

    primero = _login(client, datos["email"], datos["password"])
    reloj.ahora += 60
    segundo = _login(client, datos["email"], datos["password"])
    assert primero.status_code == segundo.status_code == 429
    restante_inicial = int(primero.headers["Retry-After"])
    restante_luego = int(segundo.headers["Retry-After"])
    assert 0 < restante_luego < restante_inicial


def test_login_correcto_limpia_contador(client, registrarse):
    _, datos = registrarse(email="limpia@example.com")
    for _ in range(4):
        assert _login(client, datos["email"], "incorrecta-123").status_code == 401
    assert _login(client, datos["email"], datos["password"]).status_code == 200

    for _ in range(4):
        assert _login(client, datos["email"], "incorrecta-123").status_code == 401
    assert _login(client, datos["email"], datos["password"]).status_code == 200


def test_fallos_de_un_email_no_bloquean_a_otro(client, registrarse):
    _, datos = registrarse(email="afectado@example.com")
    _, otro = registrarse(email="intacto@example.com")
    for _ in range(5):
        _login(client, datos["email"], "incorrecta-123")

    assert _login(client, datos["email"], datos["password"]).status_code == 429
    assert _login(client, otro["email"], otro["password"]).status_code == 200


def test_variantes_de_email_comparten_contador(client, registrarse):
    _, datos = registrarse(email="variantes@example.com")
    for _ in range(5):
        _login(client, "  Variantes@Example.COM ", "incorrecta-123")
    assert _login(client, "variantes@example.com", "incorrecta-123").status_code == 429


def test_email_inexistente_tambien_se_bloquea(client):
    for _ in range(5):
        assert _login(client, "fantasma@example.com", "incorrecta-123").status_code == 401
    resp = _login(client, "fantasma@example.com", "incorrecta-123")
    assert resp.status_code == 429


def test_requests_invalidos_422_no_cuentan(client, registrarse):
    _, datos = registrarse(email="invalidos@example.com")
    for _ in range(10):
        resp = client.post(
            "/auth/login", json={"email": datos["email"], "password": "x" * 73}
        )
        assert resp.status_code == 422

    for _ in range(5):
        assert _login(client, datos["email"], "incorrecta-123").status_code == 401
    assert _login(client, datos["email"], datos["password"]).status_code == 429


# --- Limitador (unitario) ---


def test_limitador_purga_claves_vencidas():
    reloj = RelojFalso()
    lim = LimitadorLogin(max_intentos=5, ventana_segundos=60, max_claves=2, reloj=reloj)
    lim.registrar_fallo("a@example.com")
    lim.registrar_fallo("b@example.com")
    reloj.ahora += 61
    lim.registrar_fallo("c@example.com")
    assert lim.claves_activas == 1

    reloj.ahora += 10
    lim.registrar_fallo("d@example.com")
    lim.registrar_fallo("e@example.com")
    assert lim.claves_activas == 2


def test_limitador_descarta_las_menos_activas_si_supera_el_tope():
    reloj = RelojFalso()
    lim = LimitadorLogin(max_intentos=5, ventana_segundos=600, max_claves=2, reloj=reloj)
    lim.registrar_fallo("vieja@example.com")
    reloj.ahora += 1
    lim.registrar_fallo("media@example.com")
    reloj.ahora += 1
    lim.registrar_fallo("nueva@example.com")

    assert lim.claves_activas == 2
    assert lim.segundos_de_bloqueo("vieja@example.com") is None
    assert lim.segundos_de_bloqueo("nueva@example.com") is None


# --- JWT_SECRET ---


def test_cargar_jwt_secret_rechaza_ausente_vacio_y_corto(monkeypatch):
    for valor in (None, "", "x" * 31, "   " * 10):
        monkeypatch.delenv("JWT_SECRET", raising=False)
        if valor is not None:
            monkeypatch.setenv("JWT_SECRET", valor)
        with pytest.raises(RuntimeError, match="JWT_SECRET"):
            auth.cargar_jwt_secret()


def test_cargar_jwt_secret_acepta_32_o_mas(monkeypatch):
    valor = "s" * 32
    monkeypatch.setenv("JWT_SECRET", valor)
    assert auth.cargar_jwt_secret() == valor

    valor = "s" * 64
    monkeypatch.setenv("JWT_SECRET", valor)
    assert auth.cargar_jwt_secret() == valor


def _importar_auth_en_subproceso(valor_secreto, tmp_path):
    env = os.environ.copy()
    env.pop("JWT_SECRET", None)
    if valor_secreto is not None:
        env["JWT_SECRET"] = valor_secreto
    env["DATABASE_URL"] = env["TEST_DATABASE_URL"]
    env["PYTHONPATH"] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return subprocess.run(
        [sys.executable, "-c", "import auth"],
        cwd=tmp_path,  # sin .env en el cwd
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


@pytest.mark.parametrize("secreto", [None, "", "corta"])
def test_importar_auth_falla_si_jwt_secret_invalido(secreto, tmp_path):
    resultado = _importar_auth_en_subproceso(secreto, tmp_path)
    assert resultado.returncode != 0
    assert "JWT_SECRET" in resultado.stderr


def test_importar_auth_funciona_con_jwt_secret_valido(tmp_path):
    resultado = _importar_auth_en_subproceso("z" * 32, tmp_path)
    assert resultado.returncode == 0, resultado.stderr
