# Imagen de la aplicación Flask (servida con Gunicorn)
FROM python:3.13-slim

# Versión (SHA del commit) que se muestra en el pie de la web y en /health
ARG APP_VERSION=local
ENV APP_VERSION=${APP_VERSION} \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Parches de seguridad de Debian detectados por Trivy (versiones fijadas)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       libc6=2.41-12+deb13u6 libc-bin=2.41-12+deb13u6 \
       libssl3t64=3.5.10-1~deb13u1 openssl=3.5.10-1~deb13u1 \
       openssl-provider-legacy=3.5.10-1~deb13u1 \
       libzstd1=1.5.7+dfsg-1+deb13u1 \
    && rm -rf /var/lib/apt/lists/*

# Usuario sin privilegios con UID numérico: el contenedor nunca se ejecuta como root
RUN groupadd --system --gid 10001 app \
    && useradd --system --no-log-init --uid 10001 --gid 10001 --no-create-home app

# Dependencias primero (aprovecha la caché de capas de Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip==26.3.1 setuptools==84.2.1 \
    && pip install --no-cache-dir -r requirements.txt

COPY --chown=10001:10001 app/ app/
COPY --chown=10001:10001 wsgi.py .

USER 10001:10001
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "wsgi:app"]