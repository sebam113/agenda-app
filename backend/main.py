import math
import os
from typing import Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlalchemy.orm import Session

import auth_routes
import models
import schemas
from auth import get_current_user, get_db

app = FastAPI()
app.include_router(auth_routes.router)

origenes = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origenes,
    allow_methods=["*"],
    allow_headers=["*"],
)


def buscar_propio(contacto_id: int, usuario: models.Usuario, db: Session) -> models.Contacto:
    contacto = db.query(models.Contacto).filter(
        models.Contacto.id == contacto_id,
        models.Contacto.usuario_id == usuario.id,
    ).first()
    if not contacto:
        raise HTTPException(status_code=404, detail="Contacto no encontrado")
    return contacto


@app.post("/contactos", response_model=schemas.ContactoResponse)
def crear_contacto(
    contacto: schemas.ContactoCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_current_user),
):
    nuevo = models.Contacto(**contacto.dict(), usuario_id=usuario.id)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


@app.get("/contactos", response_model=schemas.ContactosPagina)
def buscar_contactos(
    nombre: Optional[str] = None,
    orden: Literal["nombre", "email", "reciente"] = "nombre",
    direccion: Optional[Literal["asc", "desc"]] = None,
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_current_user),
):
    filtro = [models.Contacto.usuario_id == usuario.id]
    if nombre:
        filtro.append(models.Contacto.nombre.ilike(f"%{nombre}%"))

    total = db.query(func.count(models.Contacto.id)).filter(*filtro).scalar()

    # "reciente" ordena por id (más nuevo primero) salvo que se pida otra dirección.
    sentido = direccion or ("desc" if orden == "reciente" else "asc")
    if orden == "reciente":
        columna = models.Contacto.id
    else:
        columna = func.lower(getattr(models.Contacto, orden))
    criterio = columna.desc() if sentido == "desc" else columna.asc()

    items = (
        db.query(models.Contacto)
        .filter(*filtro)
        .order_by(criterio, models.Contacto.id.desc() if sentido == "desc" else models.Contacto.id.asc())
        .offset((pagina - 1) * por_pagina)
        .limit(por_pagina)
        .all()
    )
    return schemas.ContactosPagina(
        items=items,
        total=total,
        pagina=pagina,
        por_pagina=por_pagina,
        total_paginas=math.ceil(total / por_pagina) if total else 0,
    )


@app.put("/contactos/{contacto_id}", response_model=schemas.ContactoResponse)
def actualizar_contacto(
    contacto_id: int,
    contacto: schemas.ContactoUpdate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_current_user),
):
    existente = buscar_propio(contacto_id, usuario, db)
    for campo, valor in contacto.dict().items():
        setattr(existente, campo, valor)
    db.commit()
    db.refresh(existente)
    return existente


@app.patch("/contactos/{contacto_id}", response_model=schemas.ContactoResponse)
def modificar_contacto(
    contacto_id: int,
    contacto: schemas.ContactoPatch,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_current_user),
):
    existente = buscar_propio(contacto_id, usuario, db)
    for campo, valor in contacto.dict(exclude_unset=True).items():
        setattr(existente, campo, valor)
    db.commit()
    db.refresh(existente)
    return existente


@app.delete("/contactos/{contacto_id}")
def eliminar_contacto(
    contacto_id: int,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(get_current_user),
):
    db.delete(buscar_propio(contacto_id, usuario, db))
    db.commit()
    return {"mensaje": "Contacto eliminado"}
