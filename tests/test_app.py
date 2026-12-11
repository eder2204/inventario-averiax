"""Pruebas automáticas: se ejecutan en GitHub Actions antes de construir la imagen."""

import re

import pytest

from app import create_app
from app.db import ErrorBaseDatos
from app.validacion import validar_equipo


class RepoFalso:
    """Sustituye a MariaDB en las pruebas (no hace falta BD real)."""

    def __init__(self):
        self.equipos = {
            1: {"id": 1, "nombre": "PC-Aula1", "tipo": "Sobremesa", "ubicacion": "Aula 1",
                "estado": "Operativo", "fecha_alta": "2026-12-11 10:00"},
        }
        self.caida = False

    def comprobar(self):
        if self.caida:
            raise ErrorBaseDatos("caída")

    def listar(self):
        if self.caida:
            raise ErrorBaseDatos("caída")
        return list(self.equipos.values())

    def obtener(self, i):
        return self.equipos.get(i)

    def crear(self, d):
        nuevo = max(self.equipos, default=0) + 1
        self.equipos[nuevo] = {"id": nuevo, "fecha_alta": "2026-12-11 11:00", **d}
        return nuevo

    def actualizar(self, i, d):
        if i not in self.equipos:
            return False
        self.equipos[i].update(d)
        return True

    def eliminar(self, i):
        return self.equipos.pop(i, None) is not None


@pytest.fixture
def repo():
    return RepoFalso()


@pytest.fixture
def client(repo):
    app = create_app(repo)
    app.config["TESTING"] = True
    return app.test_client()


def token(client):
    html = client.get("/").get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def test_index_lista_equipos(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "PC-Aula1" in r.get_data(as_text=True)


def test_crear_equipo(client, repo):
    datos = {"nombre": "Servidor-01", "tipo": "Servidor", "ubicacion": "CPD",
             "estado": "Operativo", "csrf_token": token(client)}
    r = client.post("/equipos/nuevo", data=datos)
    assert r.status_code == 302
    assert any(e["nombre"] == "Servidor-01" for e in repo.equipos.values())


def test_editar_y_eliminar(client, repo):
    t = token(client)
    datos = {"nombre": "PC-Editado", "tipo": "Portátil", "ubicacion": "Aula 2",
             "estado": "Baja", "csrf_token": t}
    assert client.post("/equipos/1/editar", data=datos).status_code == 302
    assert repo.equipos[1]["nombre"] == "PC-Editado"
    assert client.post("/equipos/1/eliminar", data={"csrf_token": t}).status_code == 302
    assert 1 not in repo.equipos


def test_post_sin_csrf_rechazado(client, repo):
    r = client.post("/equipos/1/eliminar")
    assert r.status_code == 400
    assert 1 in repo.equipos


def test_validacion_rechaza_datos_incorrectos():
    _, errores = validar_equipo({"nombre": "", "tipo": "Tostadora", "estado": "x"})
    assert len(errores) == 3


def test_xss_se_escapa(client, repo):
    repo.equipos[1]["nombre"] = "<script>alert(1)</script>"
    html = client.get("/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_api_devuelve_json(client):
    r = client.get("/api/equipos")
    assert r.status_code == 200
    assert r.is_json
    assert r.get_json()["total"] == 1


def test_api_equipo_inexistente(client):
    assert client.get("/api/equipos/999").status_code == 404


def test_health_ok_y_bd_caida(client, repo):
    assert client.get("/health").status_code == 200
    repo.caida = True
    assert client.get("/health").status_code == 503
    assert client.get("/api/equipos").status_code == 503
