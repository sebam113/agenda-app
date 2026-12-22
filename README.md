# Agenda-App

Proyecto fullstack de aprendizaje y portfolio: una agenda de contactos multiusuario con autenticación propia. Backend en FastAPI + PostgreSQL, frontend en React + Vite.

El caso de uso es una agenda de contactos (CRUD), pero el dominio es intercambiable a propósito: el objetivo es evolucionar hacia un sistema genérico reutilizable (turnos, clientes, socios) manteniendo la misma base de autenticación, usuarios y datos aislados por usuario.

## 🔗 Demo

- **Frontend (app en producción):** https://agenda-app-chi-bice.vercel.app
- **Backend (API):** https://agenda-app-sf2i.onrender.com
- **Docs interactivas de la API (Swagger):** https://agenda-app-sf2i.onrender.com/docs

> ⚠️ El backend está en el free tier de Render, que "duerme" tras 15 min de inactividad. El primer request puede tardar 30-50 segundos en responder mientras el servidor arranca — no es un bug.

## ✅ Funcionalidades

Autenticación:

- Registro de usuario con nombre, email y contraseña (`POST /auth/registro`). Devuelve un token.
- Login con email y contraseña (`POST /auth/login`). Devuelve un token.
- Recuperación de contraseña por email (`POST /auth/recuperar` y `POST /auth/restablecer`): envía un enlace de un solo uso que vence en 30 minutos. Al cambiar la contraseña se invalidan los tokens JWT emitidos antes.
- Login con Google (`POST /auth/google`): valida el ID token de Google Identity Services y devuelve un JWT propio. Si el email de Google ya tiene una cuenta local y está verificado, la vincula; si no existe, crea el usuario sin contraseña.
- Cierre de sesión en el frontend (se descarta el token guardado en el navegador).
- Consulta del usuario autenticado (`GET /auth/me`).
- Contraseñas hasheadas con bcrypt (nunca se guardan en texto plano).
- Token JWT firmado con HS256 y vencimiento de 24 horas.

Contactos (siempre acotados al usuario autenticado):

- Crear contacto (`POST /contactos`).
- Listar, buscar, ordenar y paginar contactos (`GET /contactos`). Acepta `?nombre=`, `?orden=nombre|email|reciente`, `?direccion=asc|desc`, `?pagina=` y `?por_pagina=` (1 a 100, por defecto 20).
- Actualizar contacto completo (`PUT /contactos/{id}`).
- Actualizar contacto parcial (`PATCH /contactos/{id}`).
- Eliminar contacto (`DELETE /contactos/{id}`).

Cada usuario solo puede ver, editar y borrar sus propios contactos: las consultas se filtran por `usuario_id` y un id ajeno responde `404`.

## 🔐 Endpoints

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| `POST` | `/auth/registro` | No | Crea un usuario. Responde `201` con `{ access_token, token_type }`. `409` si el email ya existe. |
| `POST` | `/auth/login` | No | Valida email y contraseña. Responde `{ access_token, token_type }`. `401` si son incorrectos. |
| `POST` | `/auth/recuperar` | No | Recibe `{ email }` y responde siempre `202` con un mensaje genérico. Si la cuenta tiene contraseña, envía al email un enlace a `/?restablecer=<token>` válido 30 minutos e invalida enlaces anteriores. Límite: 3 solicitudes por email cada 15 minutos (`429` con `Retry-After`). |
| `POST` | `/auth/restablecer` | No | Recibe `{ token, password }`. Valida que el enlace exista, no esté vencido ni usado; guarda la nueva contraseña y responde `200`. `400` si el enlace es inválido o venció; `422` si la contraseña no cumple los requisitos. |
| `POST` | `/auth/google` | No | Recibe `{ credential }` (ID token de Google Identity Services) y responde `{ access_token, token_type }`. `401` si el token es inválido o el email no está verificado; `503` si falta `GOOGLE_CLIENT_ID`; `409` si el email ya está vinculado a otra cuenta de Google. |
| `GET` | `/auth/me` | Bearer | Devuelve `{ id, nombre, email }` del usuario del token. |
| `POST` | `/contactos` | Bearer | Crea un contacto asociado al usuario. |
| `GET` | `/contactos` | Bearer | Lista los contactos del usuario en un envelope paginado `{ items, total, pagina, por_pagina, total_paginas }`. Acepta `?nombre=` (coincidencia parcial), `?orden=nombre\|email\|reciente`, `?direccion=asc\|desc`, `?pagina=` y `?por_pagina=` (1–100, por defecto 20). |
| `PUT` | `/contactos/{id}` | Bearer | Reemplaza todos los campos del contacto (`nombre`, `email`, `telefono`, `nota`). |
| `PATCH` | `/contactos/{id}` | Bearer | Modifica solo los campos enviados. |
| `DELETE` | `/contactos/{id}` | Bearer | Elimina el contacto. Responde `{ "mensaje": "Contacto eliminado" }`. |

Notas:

- Los endpoints protegidos esperan el header `Authorization: Bearer <token>`; un token inválido o vencido responde `401`.
- `404` cuando el contacto no existe o pertenece a otro usuario.
- La documentación interactiva (Swagger) está en `/docs`.
- `/auth/login` limita a 5 intentos fallidos por email en una ventana de 15 minutos; superado el límite responde `429` con el header `Retry-After`.
- `/auth/recuperar` no revela si el email está registrado ni si corresponde a una cuenta solo-Google, y el token se guarda hasheado (SHA-256) en la tabla `password_reset_tokens`.
- Si el envío del email falla, el endpoint responde igual y el error queda en los logs del servidor.

## 🔐 Seguridad

### Token JWT en `localStorage`

Hoy el frontend guarda el token en `localStorage` (clave `token`, ver `frontend/src/features/auth/authApi.js`) y lo envía como `Bearer` en cada request.

- **Riesgo:** cualquier vulnerabilidad XSS puede leer `localStorage` y robar el token. El token vale hasta 24 horas y no hay mecanismo de revocación, así que un token robado sirve hasta que vence.
- **Mitigaciones actuales:** React escapa el texto que renderiza (no se usa `dangerouslySetInnerHTML`), "Cerrar sesión" borra el token, y el vencimiento está acotado a 24 horas.
- **Recomendación a futuro (fuera de esta etapa):** mover el token a una cookie `HttpOnly`, `Secure` y `SameSite` (o implementar refresh tokens con rotación) y agregar una Content Security Policy.
- Esta etapa solo documenta el riesgo; no cambia dónde se guarda el token.

### Clave de los tokens

`JWT_SECRET` debe tener al menos 32 caracteres. Si falta o es más corto, el backend no arranca (falla al importar `auth.py` con un error explícito).

## 🛠️ Stack tecnológico

**Backend**

- FastAPI (Python) — framework de la API
- SQLAlchemy — ORM
- Pydantic — validación de datos (schemas)
- Alembic — migraciones de base de datos
- bcrypt — hash de contraseñas
- PyJWT — emisión y validación de tokens
- psycopg2 — driver de PostgreSQL
- python-dotenv — carga de variables de entorno
- uvicorn — servidor ASGI

**Frontend**

- React 19
- Vite — bundler / dev server
- ESLint — linting

**Base de datos**

- PostgreSQL (hosteado en [Neon](https://neon.tech), free tier)

**Infraestructura / Despliegue**

- Backend desplegado en [Render](https://render.com) (free tier)
- Frontend desplegado en [Vercel](https://vercel.com) (free tier)
- Entorno de desarrollo local containerizado con Docker Compose

## 📁 Estructura del proyecto

```
agenda-app/
├── backend/
│   ├── main.py            # App FastAPI: CORS y endpoints de /contactos
│   ├── auth.py            # Hash bcrypt, creación/validación de JWT, get_db, get_current_user
│   ├── auth_routes.py     # Router /auth: registro, login, me
│   ├── models.py          # Modelos SQLAlchemy: usuarios y contactos
│   ├── schemas.py         # Schemas Pydantic de contactos (create/update/patch/response)
│   ├── database.py        # Engine y sesión de SQLAlchemy
│   ├── alembic.ini        # Configuración de Alembic
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/      # Migraciones (usuarios + usuario_id en contactos)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx        # Sesión y composición de la página
│   │   ├── main.jsx
│   │   ├── components/    # Piezas genéricas (Hero, Sobre)
│   │   └── features/
│   │       ├── auth/      # FormularioAuth.jsx + authApi.js (login/registro/token)
│   │       └── contactos/ # FormularioContacto, BuscadorContactos + contactosApi.js
│   ├── package.json
│   └── Dockerfile
└── docker-compose.yml
```

El frontend está organizado por **features de dominio** (no por tipo de archivo): cada dominio tiene sus componentes y su propia lógica de conexión a la API (`*Api.js`), aislados de otros dominios. Eso permite agregar nuevos dominios sin tocar el código existente.

## 💻 Cómo correrlo localmente

Requisitos: Docker instalado.

```bash
# 1. Clonar el repo
git clone https://github.com/sebam113/agenda-app.git
cd agenda-app

# 2. Crear backend/.env a partir del ejemplo y completar los valores
cp backend/.env.example backend/.env

# 3. Crear frontend/.env.local a partir del ejemplo
cp frontend/.env.example frontend/.env.local

# 4. Levantar backend y frontend
docker compose up

# 5. En otra terminal, aplicar las migraciones de la base de datos
#    (hoy las migraciones requieren que la tabla contactos ya exista)
docker compose exec backend alembic upgrade head
```

Queda disponible:

- Backend en `http://localhost:8000` (Swagger en `http://localhost:8000/docs`)
- Frontend en `http://localhost:5173`

`docker-compose.yml` pasa `backend/.env` al contenedor del backend y monta ambos proyectos como volúmenes para desarrollo; en ese entorno local el backend corre con recarga automática (`--reload`). La imagen (`backend/Dockerfile`) no usa `--reload`, que es solo para desarrollo. El origen del frontend local (`http://localhost:5173`) tiene que estar incluido en `CORS_ORIGINS` para que el navegador pueda llamar a la API.

Despliegue en Render: el backend debe ejecutarse sin `--reload`. Si el servicio usa el `Dockerfile`, ya está cubierto; si en su lugar tiene un *Start Command* manual, verificá que sea `uvicorn main:app --host 0.0.0.0 --port $PORT` (sin `--reload`).

## 🔑 Variables de entorno

Solo nombres (los valores no se versionan):

| Variable | Dónde se usa | Para qué |
| --- | --- | --- |
| `DATABASE_URL` | backend | Conexión a PostgreSQL (app y migraciones de Alembic). |
| `JWT_SECRET` | backend | Clave con la que se firman y validan los tokens. Mínimo 32 caracteres; el backend no arranca si falta o es más corta. |
| `CORS_ORIGINS` | backend | Orígenes permitidos por CORS, separados por coma. |
| `GOOGLE_CLIENT_ID` | backend | Client ID web de Google Cloud con el que se valida la audiencia de los ID tokens de Google. Si falta, `/auth/google` responde `503`. |
| `VITE_API_URL` | frontend | URL base de la API que consume el frontend. |
| `RESEND_API_KEY` | backend | API key de [Resend](https://resend.com) para enviar el email de recuperación. Si falta, no se envían emails. |
| `EMAIL_FROM` | backend | Remitente verificado en Resend (por ejemplo `Agenda <no-reply@tudominio.com>`). |
| `FRONTEND_URL` | backend | URL pública del frontend para armar el enlace `/?restablecer=<token>`. Por defecto `http://localhost:5173`. |
| `VITE_GOOGLE_CLIENT_ID` | frontend | Client ID web de Google Cloud para renderizar "Continuar con Google". Si falta, el botón no se muestra. |

### Configurar la recuperación de contraseña

1. Creá una cuenta en [Resend](https://resend.com), verificá un dominio y generá una API key.
2. Cargá `RESEND_API_KEY`, `EMAIL_FROM` y `FRONTEND_URL` (la URL de Vercel) en Render.
3. La migración `4f2a9c7b1e6d` crea `password_reset_tokens` y agrega `usuarios.password_changed_at`; corré `alembic upgrade head` una sola vez contra cada base.

### Configurar el login con Google

1. En [Google Cloud Console](https://console.cloud.google.com/apis/credentials), creá un *OAuth 2.0 Client ID* de tipo **Aplicación web**.
2. En **Orígenes de JavaScript autorizados**, agregá `http://localhost:5173` y la URL pública del frontend en Vercel (por ejemplo `https://agenda-app-chi-bice.vercel.app`). No hace falta configurar URI de redireccionamiento: Google Identity Services devuelve el ID token en la página.
3. Cargá el mismo Client ID como `GOOGLE_CLIENT_ID` en Render (backend) y `VITE_GOOGLE_CLIENT_ID` en Vercel (frontend).
4. En local, cargá `VITE_GOOGLE_CLIENT_ID` en `frontend/.env.local` y `GOOGLE_CLIENT_ID` en `backend/.env`.

## 🗺️ Roadmap

El plan de trabajo detallado, por etapas y en formato checklist, está en **[docs/PLAN.md](docs/PLAN.md)**.

Resumen de etapas:

0. Documentación de reglas de trabajo (`AGENTS.md`) y verificación del entorno de base de datos.
1. Tests automatizados (pytest) y CI en GitHub Actions (tests, lint y build).
2. Validaciones de entrada (contraseña, email, nombre, largos máximos, `PATCH` con `null`).
3. Endurecimiento de autenticación (intentos de login, arranque sin `JWT_SECRET`, riesgo del token en `localStorage`).
4. Mejoras de UX en el frontend (errores claros, confirmación de borrado, cancelar edición).
5. Higiene del proyecto (`npm audit fix`, `.env.example`, revisión de despliegue).
6. Funcionalidades nuevas (orden y paginación, Google OAuth, recuperación por email).

## 📚 Aprendizajes del proyecto

Algunos aprendizajes clave durante el desarrollo:

- Verificar siempre el contenido real de un archivo antes de asumir que un cambio se aplicó correctamente.
- Nunca commitear `.env` ni entornos virtuales; si algo se trackeó por error, `.gitignore` no lo cubre retroactivamente.
- El comportamiento de "app dormida" en el free tier de Render es esperado, no un error.
- La importancia de separar la lógica de fetch por dominio (`*Api.js`) para mantener el frontend escalable.
- Filtrar por `usuario_id` en cada consulta es lo que hace que la agenda sea realmente multiusuario.

## 🤝 Sobre este proyecto

Este proyecto es parte de mi proceso de aprendizaje autodidacta en desarrollo backend, con orientación a ciberseguridad. La autenticación propia (registro, login con JWT y bcrypt) y el aislamiento de datos por usuario ya están implementados; el trabajo pendiente está detallado en el [roadmap](#️-roadmap).
