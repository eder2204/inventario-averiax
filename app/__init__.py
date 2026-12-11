"""Inventario informático Averiax: CRUD Flask + API JSON sobre MariaDB."""

import os
import secrets

import requests
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .db import ErrorBaseDatos, RepositorioEquipos
from .validacion import ESTADOS, TIPOS, validar_equipo

# API externa (Open-Meteo, sin clave): tiempo actual en Madrid
URL_TIEMPO = "https://api.open-meteo.com/v1/forecast"
PARAMS_TIEMPO = {
    "latitude": 40.4168,
    "longitude": -3.7038,
    "current": "temperature_2m,wind_speed_10m",
    "timezone": "Europe/Madrid",
}


def create_app(repo=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
        APP_VERSION=os.environ.get("APP_VERSION", "local"),
    )
    repo = repo or RepositorioEquipos.desde_entorno()

    # ---------- Protección CSRF mínima para los formularios ----------
    @app.before_request
    def comprobar_csrf():
        if request.method == "POST":
            esperado = session.get("csrf_token", "")
            recibido = request.form.get("csrf_token", "")
            if not esperado or not secrets.compare_digest(esperado, recibido):
                abort(400, description="Token CSRF no válido")

    @app.context_processor
    def variables_plantilla():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return {
            "csrf_token": session["csrf_token"],
            "version": app.config["APP_VERSION"],
        }

    @app.errorhandler(ErrorBaseDatos)
    def error_bd(_error):
        if request.path.startswith("/api"):
            return jsonify(error="Base de datos no disponible"), 503
        return render_template("error.html", mensaje="Base de datos no disponible"), 503

    # ---------- Web CRUD ----------
    @app.get("/")
    def index():
        return render_template("index.html", equipos=repo.listar())

    @app.route("/equipos/nuevo", methods=["GET", "POST"])
    def nuevo():
        datos, errores = {}, []
        if request.method == "POST":
            datos, errores = validar_equipo(request.form)
            if not errores:
                repo.crear(datos)
                flash("Equipo creado correctamente.")
                return redirect(url_for("index"))
        return render_template(
            "form.html", equipo=datos, errores=errores, tipos=TIPOS, estados=ESTADOS,
            titulo="Nuevo equipo",
        ), (400 if errores else 200)

    @app.route("/equipos/<int:equipo_id>/editar", methods=["GET", "POST"])
    def editar(equipo_id):
        equipo = repo.obtener(equipo_id)
        if equipo is None:
            abort(404)
        errores = []
        if request.method == "POST":
            datos, errores = validar_equipo(request.form)
            if not errores:
                repo.actualizar(equipo_id, datos)
                flash("Equipo actualizado.")
                return redirect(url_for("index"))
            equipo = {**equipo, **datos}
        return render_template(
            "form.html", equipo=equipo, errores=errores, tipos=TIPOS, estados=ESTADOS,
            titulo=f"Editar equipo #{equipo_id}",
        ), (400 if errores else 200)

    @app.post("/equipos/<int:equipo_id>/eliminar")
    def eliminar(equipo_id):
        if not repo.eliminar(equipo_id):
            abort(404)
        flash("Equipo eliminado.")
        return redirect(url_for("index"))

    # ---------- Salud (la usan Docker y el pipeline) ----------
    @app.get("/health")
    def health():
        try:
            repo.comprobar()
        except ErrorBaseDatos:
            return jsonify(estado="error", bd="caida", version=app.config["APP_VERSION"]), 503
        return jsonify(estado="ok", bd="ok", version=app.config["APP_VERSION"])

    # ---------- API propia (JSON) ----------
    @app.get("/api")
    def api_indice():
        return jsonify(
            servicio="API Inventario Averiax",
            version=app.config["APP_VERSION"],
            rutas=["/api/equipos", "/api/equipos/<id>", "/api/tiempo"],
        )

    @app.get("/api/equipos")
    def api_equipos():
        equipos = repo.listar()
        return jsonify(total=len(equipos), equipos=equipos)

    @app.get("/api/equipos/<int:equipo_id>")
    def api_equipo(equipo_id):
        equipo = repo.obtener(equipo_id)
        if equipo is None:
            return jsonify(error="No encontrado"), 404
        return jsonify(equipo)

    # ---------- API externa: Open-Meteo ----------
    @app.get("/api/tiempo")
    def api_tiempo():
        try:
            r = requests.get(URL_TIEMPO, params=PARAMS_TIEMPO, timeout=4)
            r.raise_for_status()
            actual = r.json().get("current", {})
        except (requests.RequestException, ValueError):
            return jsonify(error="API externa no disponible"), 502
        return jsonify(
            ciudad="Madrid",
            temperatura_c=actual.get("temperature_2m"),
            viento_kmh=actual.get("wind_speed_10m"),
            fuente="open-meteo.com",
        )

    return app
