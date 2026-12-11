"""Acceso a MariaDB. Todas las consultas son parametrizadas (%s) para evitar SQLi."""

import os
from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor


class ErrorBaseDatos(Exception):
    """Error de conexión o consulta a la base de datos."""


def _serializar(fila):
    if fila and fila.get("fecha_alta") is not None:
        fila["fecha_alta"] = fila["fecha_alta"].isoformat(sep=" ", timespec="minutes")
    return fila


class RepositorioEquipos:
    def __init__(self, host, port, user, password, database):
        self._params = {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "database": database,
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
            "autocommit": True,
            "connect_timeout": 5,
        }

    @classmethod
    def desde_entorno(cls):
        return cls(
            host=os.environ.get("DB_HOST", "db"),
            port=int(os.environ.get("DB_PORT", "3306")),
            user=os.environ.get("DB_USER", ""),
            password=os.environ.get("DB_PASSWORD", ""),
            database=os.environ.get("DB_NAME", "inventario"),
        )

    @contextmanager
    def _cursor(self):
        try:
            conexion = pymysql.connect(**self._params)
        except pymysql.MySQLError as e:
            raise ErrorBaseDatos(str(e)) from e
        try:
            with conexion.cursor() as cur:
                yield cur
        except pymysql.MySQLError as e:
            raise ErrorBaseDatos(str(e)) from e
        finally:
            conexion.close()

    def comprobar(self):
        with self._cursor() as cur:
            cur.execute("SELECT 1")

    def listar(self):
        with self._cursor() as cur:
            cur.execute(
                "SELECT id, nombre, tipo, ubicacion, estado, fecha_alta FROM equipos ORDER BY id"
            )
            return [_serializar(f) for f in cur.fetchall()]

    def obtener(self, equipo_id):
        with self._cursor() as cur:
            cur.execute(
                "SELECT id, nombre, tipo, ubicacion, estado, fecha_alta FROM equipos WHERE id = %s",
                (equipo_id,),
            )
            return _serializar(cur.fetchone())

    def crear(self, d):
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO equipos (nombre, tipo, ubicacion, estado) VALUES (%s, %s, %s, %s)",
                (d["nombre"], d["tipo"], d["ubicacion"], d["estado"]),
            )
            return cur.lastrowid

    def actualizar(self, equipo_id, d):
        with self._cursor() as cur:
            cur.execute(
                "UPDATE equipos SET nombre = %s, tipo = %s, ubicacion = %s, estado = %s "
                "WHERE id = %s",
                (d["nombre"], d["tipo"], d["ubicacion"], d["estado"], equipo_id),
            )
            return cur.rowcount > 0

    def eliminar(self, equipo_id):
        with self._cursor() as cur:
            cur.execute("DELETE FROM equipos WHERE id = %s", (equipo_id,))
            return cur.rowcount > 0
