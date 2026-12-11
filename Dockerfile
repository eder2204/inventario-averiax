# Imagen de la aplicación Flask (servida con Gunicorn)
FROM python:3.13-slim

# Versión (SHA del commit) que se muestra en el pie de la web y en /health
ARG APP_VERSION=local
ENV APP_VERSION=${APP_VERSION} \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Usuario sin privilegios: el contenedor nunca se ejecuta como root
RUN groupadd --system app && useradd --system --gid app --no-create-home app

# Dependencias primero (aprovecha la caché de capas de Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip==26.3.1 \
    && pip install --no-cache-dir -r requirements.txt

COPY --chown=app:app app/ app/
COPY --chown=app:app wsgi.py .

USER app
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "wsgi:app"]
