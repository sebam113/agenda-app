# Reglas de trabajo

- Tomar una sola tarea de [docs/PLAN.md](docs/PLAN.md) por vez, cada una en su propia rama.
- Primero proponer qué se va a cambiar y en qué archivos, y esperar aprobación.
- No tocar archivos fuera de la tarea ni agregar cosas que no fueron pedidas.
- No abrir ni mostrar archivos `.env`.

## Ciclo git delegado

El harness puede crear la rama y correr `git status`, `git add`, `git commit` y `git push` por su cuenta, siempre en este orden:

0. Con la propuesta aprobada y antes de tocar archivos, crear la rama desde `main`: `git switch -c <rama> main`. Nunca trabajar sobre `main`.
1. Terminada la implementación, correr `git status` y el `git diff` de lo que va a entrar. Si aparece algún archivo fuera del alcance de la tarea, **frenar y avisar** antes de seguir.
2. Mostrar el diff completo, la lista de archivos y el mensaje de commit propuesto. **No stagear ni commitear todavía.**
3. Esperar la aprobación explícita de ese diff y de ese mensaje. Sin ese OK no se corre `git add`, `git commit` ni `git push`.
4. Con la aprobación, stagear solo los archivos aprobados, commitear con el mensaje aprobado y pushear la rama de la tarea. El primer push de la rama va con `git push -u origin <rama>`.

Límites del ciclo, sin excepción:

- Nunca mergear, nunca commitear ni pushear directo a `main`: siempre rama propia creada desde `main`.
- Nunca abrir, crear ni actualizar el PR (eso lo hace la persona).
- Nunca correr migraciones (`alembic upgrade`, `alembic revision`, etc.) contra Neon ni contra ninguna base remota. Las migraciones se proponen y, si se aprueban, se corren solo en local contra una base descartable.
- Si el push es rechazado o el commit falla, no forzar ni reescribir historia (`--force`, `--force-with-lease`, reset, rebase): frenar y avisar.
- Si el diff cambia después de aprobado, el mensaje de commit deja de valer: volver al paso 2.
