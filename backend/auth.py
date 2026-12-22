import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from database import SessionLocal
import models

JWT_ALGORITHM = "HS256"
TOKEN_MINUTOS = 60 * 24
JWT_SECRET_MIN_LEN = 32


def cargar_jwt_secret() -> str:
    secreto = os.getenv("JWT_SECRET")
    if secreto is None or len(secreto.strip()) < JWT_SECRET_MIN_LEN:
        raise RuntimeError(
            "JWT_SECRET no está definido o es demasiado corto "
            f"(mínimo {JWT_SECRET_MIN_LEN} caracteres)"
        )
    return secreto


JWT_SECRET = cargar_jwt_secret()

bearer = HTTPBearer()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hashear_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verificar_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def crear_token(usuario_id: int) -> str:
    ahora = datetime.now(timezone.utc)
    vence = ahora + timedelta(minutes=TOKEN_MINUTOS)
    return jwt.encode(
        {"sub": str(usuario_id), "exp": vence, "iat": ahora.timestamp()},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )


def get_current_user(
    cred: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> models.Usuario:
    error = HTTPException(status_code=401, detail="Token inválido o vencido")
    try:
        datos = jwt.decode(cred.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        usuario_id = int(datos["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise error
    usuario = db.get(models.Usuario, usuario_id)
    if usuario is None:
        raise error
    if usuario.password_changed_at is not None:
        emitido = datos.get("iat")
        if not isinstance(emitido, (int, float)) or emitido < usuario.password_changed_at.timestamp():
            raise error
    return usuario
