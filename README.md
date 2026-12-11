# Inventario informático Averiax · DevSecOps

Examen práctico de ASO, 2.º ASIR. **Alumno:** Eder Amilkart Huaripata Peña.

Es un CRUD hecho en Flask sobre MariaDB, con una API JSON propia y Adminer para administrar la base de datos. Funciona detrás de **Caddy**, que se encarga del HTTPS automático. Cada `push` a `main` pasa por un pipeline **DevSecOps** en GitHub Actions y, si todos los controles salen bien, se despliega solo en el VPS **Sauron** (OVHcloud, Debian 13).

| Servicio | URL |
|---|---|
| Web CRUD | https://app.averiax.es |
| API JSON (datos de la BD) | https://api.averiax.es |
| Adminer (pide usuario y contraseña) | https://adminer.averiax.es |

## Arquitectura

```
Internet ──443──► Caddy ──► app:8000 (Flask + Gunicorn) ──► db:3306 (MariaDB)
                    └─────► adminer:8080 ──────────────────┘
          red "frontend"                      red "backend" (internal: sin acceso desde fuera)
```

- La BD **no publica ningún puerto** y vive en una red interna de Docker.
- La app corre como usuario **no root**, con el sistema de ficheros en solo lectura y `no-new-privileges`.
- Seguridad en el código: consultas **parametrizadas** (contra SQLi), autoescape de Jinja (contra XSS), validación con lista blanca, token CSRF en los formularios y cabeceras de seguridad (CSP, HSTS…) en Caddy.

## Pipeline (`.github/workflows/ci-cd.yml`)

| Job | Herramienta | Qué detecta | Cuándo bloquea |
|---|---|---|---|
| 1 | **Ruff** | Errores y estilo del código Python | Cualquier error |
| 1 | **Bandit** | Vulnerabilidades en el código Python (SQLi, `shell=True`, secretos…) | Severidad media o alta |
| 1 | **Pytest** | Que el CRUD, la API, el CSRF y el escape de XSS funcionan | Cualquier test que falle |
| 2 | **Hadolint** | Malas prácticas en el Dockerfile | Cualquier aviso |
| 3 | **Trivy image** | CVE conocidas en la imagen construida | CRITICAL/HIGH que tengan parche |
| 3 | **Trivy config** | Errores de configuración en el Dockerfile | CRITICAL/HIGH |
| 4 | Deploy | Se ejecuta solo si 1, 2 y 3 están en verde (`needs`) | Si la nueva versión no queda *healthy*, vuelve a la anterior |

A producción va **la misma imagen que ha pasado Trivy** (`ghcr.io/<usuario>/<repo>:<SHA>`). Al final, el pipeline comprueba por HTTPS que `/health` devuelve el SHA del commit.

## Puesta en marcha (una sola vez)

1. **DNS en Nominalia:** registros A `app`, `api` y `adminer` → `51.83.159.50`.
2. **En Sauron:** crear `~/inventario/.env` a partir de `.env.example` y ejecutar `chmod 600 .env`.
3. **Clave SSH para despliegues:** `ssh-keygen -t ed25519 -f ~/.ssh/github_deploy -N ""`. Después, añadir la `.pub` a `~/.ssh/authorized_keys`.
4. **Secretos en GitHub** (Settings → Secrets and variables → Actions):
   `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY` (la clave privada) y `VPS_KNOWN_HOSTS` (la salida de `ssh-keyscan`).
5. Liberar los puertos 80/443 en Sauron (parar el proxy anterior) y hacer `push` a `main`.

## Demostraciones

**A) Despliegue correcto:** editar en GitHub el texto `Versión de la demo: 1` de `app/templates/base.html`, o el color `--fondo` de `app/static/style.css`, y hacer commit. El pipeline sale en verde y el cambio aparece en https://app.averiax.es. El pie de la web muestra el nuevo commit.

**B) Despliegue bloqueado (SQLi detectada por Bandit):** en `app/db.py`, dentro de `obtener()`, cambiar la consulta parametrizada por
`cur.execute(f"SELECT * FROM equipos WHERE id = {equipo_id}")`.
Bandit marca **B608 (SQL injection, CWE-89)**, el job 1 sale en rojo y *Deploy* aparece como *skipped*. La web sigue mostrando la versión anterior. Después se revierte el commit.

Otras formas de provocar un fallo: añadir `USER root` al final del Dockerfile (Hadolint DL3002) o cambiar un `assert` en `tests/` (Pytest).

## Estructura

```
app/            Flask (rutas, BD, validación, plantillas, estáticos)
tests/          Pytest
initdb/init.sql Tabla equipos + datos de prueba
Dockerfile      Imagen de la app
docker-compose.yml  caddy + app + db + adminer
Caddyfile       Proxy inverso y HTTPS
deploy/deploy.sh  Script que lanza Actions en el VPS
.github/workflows/ci-cd.yml  Pipeline DevSecOps
```
