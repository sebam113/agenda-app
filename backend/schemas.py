from typing import Annotated, Optional

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

NOMBRE_MAX = 100
EMAIL_MAX = 150
TELEFONO_MAX = 30
NOTA_MAX = 2000
PASSWORD_MAX_BYTES = 72


def _email_limpio(valor: object) -> object:
    if not isinstance(valor, str):
        return valor
    limpio = valor.strip()
    if len(limpio) > EMAIL_MAX:
        raise ValueError(f"El email no puede superar los {EMAIL_MAX} caracteres")
    return limpio


def _password_max_bytes(valor: str) -> str:
    if len(valor.encode("utf-8")) > PASSWORD_MAX_BYTES:
        raise ValueError(
            f"La contraseña no puede superar los {PASSWORD_MAX_BYTES} bytes"
        )
    return valor


Nombre = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NOMBRE_MAX)
]
Email = Annotated[EmailStr, BeforeValidator(_email_limpio)]
EmailLogin = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=EMAIL_MAX)
]
Telefono = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=TELEFONO_MAX)
]
Nota = Annotated[str, StringConstraints(max_length=NOTA_MAX)]
PasswordRegistro = Annotated[
    str, Field(min_length=8), AfterValidator(_password_max_bytes)
]
PasswordLogin = Annotated[str, AfterValidator(_password_max_bytes)]


class ContactoCreate(BaseModel):
    nombre: Nombre
    email: Email
    telefono: Optional[Telefono] = None
    nota: Optional[Nota] = None


class ContactoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    email: str
    telefono: Optional[str] = None
    nota: Optional[str] = None


class ContactoUpdate(ContactoCreate):
    pass


class ContactoPatch(BaseModel):
    nombre: Optional[Nombre] = None
    email: Optional[Email] = None
    telefono: Optional[Telefono] = None
    nota: Optional[Nota] = None

    @model_validator(mode="before")
    @classmethod
    def rechazar_nulos(cls, datos: object) -> object:
        if isinstance(datos, dict):
            nulos = sorted(campo for campo, valor in datos.items() if valor is None)
            if nulos:
                raise ValueError(
                    "En PATCH no se admite null; campos: " + ", ".join(nulos)
                )
        return datos


class ContactosPagina(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[ContactoResponse]
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int
