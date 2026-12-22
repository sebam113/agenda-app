# Plan de trabajo

Checklist de etapas para evolucionar Agenda-App. Una tarea por vez, cada una en su rama (ver [AGENTS.md](../AGENTS.md)).

## Etapa 0 — Base de trabajo

- [ ] Crear `AGENTS.md` con las reglas de trabajo.
- [ ] Confirmar que `backend/.env` usa la base **development** de Neon (lo verifica el responsable del proyecto).

## Etapa 1 — Tests y CI

- [ ] Migraciones: permitir crear la base desde cero (ninguna crea la tabla contactos), sin afectar las bases existentes.
- [ ] Tests con `pytest`: registro, login, contactos (CRUD) y aislamiento entre usuarios.
- [ ] GitHub Actions: correr tests, lint y build.

## Etapa 2 — Validaciones de entrada

- [ ] Límite de 72 bytes en la contraseña (registro y login).
- [ ] Validar formato de email.
- [ ] `nombre` obligatorio.
- [ ] Largos máximos en los campos.
- [ ] Rechazar `null` en `PATCH`.

## Etapa 3 — Endurecer autenticación

- [x] Limitar intentos de login.
- [x] No arrancar si falta `JWT_SECRET` o es demasiado corto.
- [x] Documentar el riesgo de guardar el token en `localStorage`.

## Etapa 4 — UX del frontend y lint

- [ ] Mostrar errores claros en el frontend.
- [ ] Confirmar antes de borrar un contacto.
- [ ] Poder cancelar la edición y mostrar el título "Editar contacto".
- [ ] Corregir los errores de lint.

## Etapa 5 — Higiene del proyecto

- [ ] `npm audit fix`.
- [ ] Agregar `.env.example`.
- [ ] Revisar que Render no use `--reload`.

## Etapa 6 — Nuevas funcionalidades

- [ ] Orden y paginación de contactos.
- [ ] Login con Google (OAuth).
- [x] Recuperación de cuenta por email.
