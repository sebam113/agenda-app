import hashlib
import logging
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import email_sender
import google_auth
import models
import schemas
from auth import (
    crear_token, get_current_user, get_db,
    hashear_password, verificar_password,
)
from login_limiter import LimitadorLogin

router = APIRouter(prefix="/auth", tags=["auth"])
limitador = LimitadorLogin()
limitador_recuperacion = LimitadorLogin(max_intentos=3, ventana_segundos=15 * 60)
logger = logging.getLogger(__name__)

RESET_TOKEN_MINUTOS = 30
RESET_RESPUESTA = (
    "Si el email está registrado, te enviamos instrucciones para restablecer tu contraseña"
)


class RegistroIn(BaseModel):
    nombre: schemas.Nombre
    email: schemas.Email
    password: schemas.PasswordRegistro


class LoginIn(BaseModel):
    email: schemas.EmailLogin
    password: schemas.PasswordLogin


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RecuperarIn(BaseModel):
    email: schemas.Email


class RestablecerIn(BaseModel):
    token: str
    password: schemas.PasswordRegistro


class GoogleLoginIn(BaseModel):
    credential: str


@router.post("/registro", response_model=TokenOut, status_code=201)
def registro(datos: RegistroIn, db: Session = Depends(get_db)):
    email = datos.email.strip().lower()
    if db.query(models.Usuario).filter(models.Usuario.email == email).first():
        raise HTTPException(status_code=409, detail="Ese email ya está registrado")
    usuario = models.Usuario(
        nombre=datos.nombre.strip(),
        email=email,
        password_hash=hashear_password(datos.password),
    )
    db.add(usuario)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ese email ya está registrado")
    db.refresh(usuario)
    return TokenOut(access_token=crear_token(usuario.id))


@router.post("/login", response_model=TokenOut)
def login(datos: LoginIn, db: Session = Depends(get_db)):
    email = datos.email.strip().lower()
    espera = limitador.segundos_de_bloqueo(email)
    if espera is not None:
        raise HTTPException(
            status_code=429,
            detail="Demasiados intentos de inicio de sesión. Probá de nuevo más tarde.",
            headers={"Retry-After": str(espera)},
        )
    usuario = db.query(models.Usuario).filter(models.Usuario.email == email).first()
    if (
        usuario is None
        or usuario.password_hash is None
        or not verificar_password(datos.password, usuario.password_hash)
    ):
        limitador.registrar_fallo(email)
        raise HTTPException(status_code=401, detail="Email o contraseña incorrectos")
    limitador.limpiar(email)
    return TokenOut(access_token=crear_token(usuario.id))


@router.post("/google", response_model=TokenOut)
def login_google(datos: GoogleLoginIn, db: Session = Depends(get_db)):
    if not os.getenv("GOOGLE_CLIENT_ID"):
        raise HTTPException(
            status_code=503, detail="El inicio de sesión con Google no está configurado"
        )
    try:
        claims = google_auth.verificar_id_token_google(datos.credential)
    except google_auth.TokenGoogleInvalido as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    if claims.get("email_verified") is not True or not isinstance(claims.get("email"), str):
        raise HTTPException(status_code=401, detail="El email de Google no está verificado")

    google_id = str(claims["sub"])
    email = claims["email"].strip().lower()
    nombre = (claims.get("name") or email.split("@")[0]).strip()[: schemas.NOMBRE_MAX] or "Usuario"

    usuario = db.query(models.Usuario).filter(models.Usuario.google_id == google_id).first()
    if usuario is None:
        por_email = db.query(models.Usuario).filter(models.Usuario.email == email).first()
        if por_email is not None:
            if por_email.google_id is not None and por_email.google_id != google_id:
                raise HTTPException(
                    status_code=409,
                    detail="Ese email ya está vinculado a otra cuenta de Google",
                )
            por_email.google_id = google_id
            usuario = por_email
        else:
            usuario = models.Usuario(
                nombre=nombre,
                email=email,
                password_hash=None,
                google_id=google_id,
            )
            db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return TokenOut(access_token=crear_token(usuario.id))


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@router.post("/recuperar", status_code=202)
def recuperar_password(datos: RecuperarIn, db: Session = Depends(get_db)):
    email = datos.email.strip().lower()
    espera = limitador_recuperacion.segundos_de_bloqueo(email)
    if espera is not None:
        raise HTTPException(
            status_code=429,
            detail="Demasiadas solicitudes. Probá de nuevo más tarde.",
            headers={"Retry-After": str(espera)},
        )
    limitador_recuperacion.registrar_fallo(email)

    usuario = db.query(models.Usuario).filter(models.Usuario.email == email).first()
    if usuario is None or usuario.password_hash is None:
        return {"detail": RESET_RESPUESTA}

    ahora = datetime.now(timezone.utc)
    # Solo puede haber un enlace vigente por usuario.
    db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.usuario_id == usuario.id,
        models.PasswordResetToken.usado_en.is_(None),
    ).update({models.PasswordResetToken.usado_en: ahora}, synchronize_session=False)

    token = secrets.token_urlsafe(32)
    db.add(
        models.PasswordResetToken(
            usuario_id=usuario.id,
            token_hash=_hash_token(token),
            expira_en=ahora + timedelta(minutes=RESET_TOKEN_MINUTOS),
        )
    )
    db.commit()

    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    enlace = f"{frontend_url}/?restablecer={token}"
    try:
        email_sender.enviar_email_recuperacion(usuario.email, enlace)
    except Exception:
        # No se revela si el email existe ni el fallo del proveedor.
        logger.exception("No se pudo enviar el email de recuperación")
    return {"detail": RESET_RESPUESTA}


@router.post("/restablecer")
def restablecer_password(datos: RestablecerIn, db: Session = Depends(get_db)):
    ahora = datetime.now(timezone.utc)
    registro = (
        db.query(models.PasswordResetToken)
        .filter(models.PasswordResetToken.token_hash == _hash_token(datos.token))
        .first()
    )
    if (
        registro is None
        or registro.usado_en is not None
        or registro.expira_en <= ahora
    ):
        raise HTTPException(
            status_code=400,
            detail="El enlace para restablecer la contraseña no es válido o venció",
        )
    usuario = db.get(models.Usuario, registro.usuario_id)
    if usuario is None:
        raise HTTPException(status_code=400, detail="El enlace no es válido o venció")

    usuario.password_hash = hashear_password(datos.password)
    usuario.password_changed_at = ahora
    db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.usuario_id == usuario.id,
        models.PasswordResetToken.usado_en.is_(None),
    ).update({models.PasswordResetToken.usado_en: ahora}, synchronize_session=False)
    registro.usado_en = ahora
    db.commit()
    limitador.limpiar(usuario.email)
    return {"detail": "Contraseña actualizada"}


@router.get("/me")
def me(usuario: models.Usuario = Depends(get_current_user)):
    return {"id": usuario.id, "nombre": usuario.nombre, "email": usuario.email}
