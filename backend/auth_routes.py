from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

import models
import schemas
from auth import (
    crear_token, get_current_user, get_db,
    hashear_password, verificar_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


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
    db.commit()
    db.refresh(usuario)
    return TokenOut(access_token=crear_token(usuario.id))


@router.post("/login", response_model=TokenOut)
def login(datos: LoginIn, db: Session = Depends(get_db)):
    email = datos.email.strip().lower()
    usuario = db.query(models.Usuario).filter(models.Usuario.email == email).first()
    if (
        usuario is None
        or usuario.password_hash is None
        or not verificar_password(datos.password, usuario.password_hash)
    ):
        raise HTTPException(status_code=401, detail="Email o contraseña incorrectos")
    return TokenOut(access_token=crear_token(usuario.id))


@router.get("/me")
def me(usuario: models.Usuario = Depends(get_current_user)):
    return {"id": usuario.id, "nombre": usuario.nombre, "email": usuario.email}
