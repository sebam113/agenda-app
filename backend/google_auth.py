"""Verificación de ID tokens de Google Identity Services.

Se usa PyJWKClient (PyJWT) para descargar y cachear las claves públicas de
Google y validar firma, emisor, audiencia y vencimiento. No se hace ninguna
llamada de red en los tests: `verificar_id_token_google` se reemplaza por un
doble en `tests/test_google_login.py`.
"""
import os

import jwt

GOOGLE_CERTS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("https://accounts.google.com", "accounts.google.com")


class TokenGoogleInvalido(Exception):
    """El ID token no pasó las validaciones."""


_jwk_client = None


def _obtener_jwk_client() -> jwt.PyJWKClient:
    global _jwk_client
    if _jwk_client is None:
        _jwk_client = jwt.PyJWKClient(GOOGLE_CERTS_URL, cache_keys=True)
    return _jwk_client


def verificar_id_token_google(token: str) -> dict:
    """Devuelve las claims del token o lanza TokenGoogleInvalido."""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    if not client_id:
        raise RuntimeError("GOOGLE_CLIENT_ID no está configurado")
    try:
        signing_key = _obtener_jwk_client().get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=client_id,
            issuer=list(GOOGLE_ISSUERS),
            options={"require": ["sub", "exp", "iat", "aud"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenGoogleInvalido("Token de Google inválido") from exc
    if not isinstance(claims.get("email"), str) or claims.get("email_verified") is not True:
        raise TokenGoogleInvalido("El email de Google no está verificado")
    return claims
