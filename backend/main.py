import os
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import Optional, List
import models
import schemas
import auth_routes
from database import engine, SessionLocal, Base


app = FastAPI()
app.include_router(auth_routes.router)

origenes = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origenes,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/contactos", response_model=schemas.ContactoResponse)
def crear_contacto(contacto: schemas.ContactoCreate, db: Session = Depends(get_db)):
    nuevo = models.Contacto(**contacto.dict())
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo

@app.get("/contactos", response_model=List[schemas.ContactoResponse])
def buscar_contactos(nombre: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(models.Contacto)
    if nombre:
        query = query.filter(models.Contacto.nombre.ilike(f"%{nombre}%"))
    return query.all()

@app.put("/contactos/{contacto_id}", response_model=schemas.ContactoResponse)
def actualizar_contacto(contacto_id: int, contacto: schemas.ContactoUpdate, db: Session = Depends(get_db)):
    existente = db.query(models.Contacto).filter(models.Contacto.id == contacto_id).first()
    if not existente:
        raise HTTPException(status_code=404, detail="Contacto no encontrado")
    for campo, valor in contacto.dict().items():
        setattr(existente, campo, valor)
    db.commit()
    db.refresh(existente)
    return existente

@app.patch("/contactos/{contacto_id}", response_model=schemas.ContactoResponse)
def modificar_contacto(contacto_id: int, contacto: schemas.ContactoPatch, db: Session = Depends(get_db)):
    existente = db.query(models.Contacto).filter(models.Contacto.id == contacto_id).first()
    if not existente:
        raise HTTPException(status_code=404, detail="Contacto no encontrado")
    for campo, valor in contacto.dict(exclude_unset=True).items():
        setattr(existente, campo, valor)
    db.commit()
    db.refresh(existente)
    return existente

@app.delete("/contactos/{contacto_id}")
def eliminar_contacto(contacto_id: int, db: Session = Depends(get_db)):
    existente = db.query(models.Contacto).filter(models.Contacto.id == contacto_id).first()
    if not existente:
        raise HTTPException(status_code=404, detail="Contacto no encontrado")
    db.delete(existente)
    db.commit()
    return {"mensaje": "Contacto eliminado"}