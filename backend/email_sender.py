"""Envío de emails transaccionales mediante la API HTTP de Resend.

En los tests `enviar_email_recuperacion` se reemplaza por un doble, así que no
se hace ninguna llamada de red.
"""
import os

import httpx

RESEND_API_URL = "https://api.resend.com/emails"


class EmailNoConfigurado(Exception):
    """Faltan las variables de entorno necesarias para enviar emails."""


def enviar_email_recuperacion(destinatario: str, enlace: str) -> None:
    api_key = os.getenv("RESEND_API_KEY")
    remitente = os.getenv("EMAIL_FROM")
    if not api_key or not remitente:
        raise EmailNoConfigurado(
            "Faltan RESEND_API_KEY o EMAIL_FROM para enviar emails"
        )

    respuesta = httpx.post(
        RESEND_API_URL,
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "from": remitente,
            "to": [destinatario],
            "subject": "Restablecé tu contraseña de Agenda",
            "text": (
                "Recibimos una solicitud para restablecer tu contraseña.\n\n"
                "Abrí este enlace para elegir una nueva (vence en 30 minutos):\n"
                f"{enlace}\n\n"
                "Si no fuiste vos, ignorá este mensaje."
            ),
        },
        timeout=10.0,
    )
    respuesta.raise_for_status()
