#!/usr/bin/env bash
# =====================================================================
#  deploy.sh · lo ejecuta GitHub Actions por SSH en Sauron (no se lanza a mano)
#  Uso: printf '%s' "$TOKEN" | APP_IMAGE=ghcr.io/... GHCR_USER=... bash deploy.sh
#  - Descarga EXACTAMENTE la imagen que pasó Trivy (etiquetada con el SHA).
#  - Actualiza solo lo necesario; el volumen de la BD no se toca.
#  - Si la nueva versión no queda "healthy", vuelve a la anterior.
# =====================================================================
set -euo pipefail
cd "$(dirname "$0")"

: "${APP_IMAGE:?Falta APP_IMAGE}"
: "${GHCR_USER:?Falta GHCR_USER}"
[ -f .env ] || { echo "ERROR: no existe .env en $(pwd)"; exit 1; }

fijar_imagen() {
  sed -i '/^APP_IMAGE=/d' .env
  echo "APP_IMAGE=$1" >> .env
}

anterior=$(grep -E '^APP_IMAGE=' .env | cut -d= -f2- || true)
echo "Versión anterior: ${anterior:-ninguna}"
echo "Versión nueva:    $APP_IMAGE"

# Login temporal en GHCR (el token llega por stdin y caduca al acabar el job)
docker login ghcr.io -u "$GHCR_USER" --password-stdin
trap 'docker logout ghcr.io >/dev/null 2>&1 || true' EXIT

fijar_imagen "$APP_IMAGE"
docker compose pull app
docker compose up -d --remove-orphans

# Recarga Caddy por si ha cambiado el Caddyfile (sin cortar conexiones)
docker compose exec -T caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile || true

# Espera a que la app esté healthy (HEALTHCHECK del Dockerfile: comprueba también la BD)
cid=$(docker compose ps -q app)
for _ in $(seq 1 40); do
  estado=$(docker inspect -f '{{.State.Health.Status}}' "$cid" 2>/dev/null || echo starting)
  if [ "$estado" = "healthy" ]; then
    echo "OK: nueva versión healthy"
    docker image prune -f >/dev/null || true
    exit 0
  fi
  sleep 3
done

echo "ERROR: la nueva versión no arranca bien. Volviendo a la anterior…"
docker compose logs --tail 30 app || true
if [ -n "$anterior" ]; then
  fijar_imagen "$anterior"
  docker compose up -d app
fi
exit 1
