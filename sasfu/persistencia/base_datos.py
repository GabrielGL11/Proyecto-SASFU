"""Acceso a datos: una abstracción `BaseDatos` con dos implementaciones (SQLite y PostgreSQL).

Los repositorios escriben SQL con marcadores `?` y no saben qué motor hay debajo
(Inversión de Dependencias). Cada implementación adapta marcadores y tipos.
"""
import os
import re
import sqlite3
from abc import ABC, abstractmethod
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Sequence

RUTA_SCHEMA = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"


class BaseDatos(ABC):
    """Contrato mínimo que necesitan los repositorios."""

    @abstractmethod
    def ejecutar(self, sql: str, parametros: Sequence = ()) -> None: ...

    @abstractmethod
    def consultar(self, sql: str, parametros: Sequence = ()) -> List[Dict[str, Any]]: ...

    @abstractmethod
    def insertar_con_id(self, sql: str, parametros: Sequence = ()) -> int:
        """Inserta y devuelve el id autogenerado de la fila."""

    @abstractmethod
    def transaccion(self):
        """Context manager: confirma al salir bien, revierte si hay excepción."""

    @abstractmethod
    def cerrar(self) -> None: ...

    @property
    @abstractmethod
    def _tipo_id(self) -> str: ...

    def crear_esquema(self) -> None:
        """Ejecuta sql/schema.sql adaptando el tipo de clave autoincremental."""
        texto = RUTA_SCHEMA.read_text(encoding="utf-8").replace("{ID}", self._tipo_id)
        for sentencia in filter(None, (s.strip() for s in re.split(r";\s*\n", texto))):
            self.ejecutar(sentencia)

    def consultar_uno(self, sql: str, parametros: Sequence = ()):
        filas = self.consultar(sql, parametros)
        return filas[0] if filas else None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cerrar()


class BaseDatosSQLite(BaseDatos):
    _tipo_id = "INTEGER PRIMARY KEY AUTOINCREMENT"

    def __init__(self, ruta: str = ":memory:"):
        self._con = sqlite3.connect(ruta)
        self._con.row_factory = sqlite3.Row
        self._con.execute("PRAGMA foreign_keys = ON")
        self._en_transaccion = False

    def ejecutar(self, sql, parametros=()):
        self._con.execute(sql, tuple(parametros))
        if not self._en_transaccion:
            self._con.commit()

    def consultar(self, sql, parametros=()):
        return [dict(f) for f in self._con.execute(sql, tuple(parametros)).fetchall()]

    def insertar_con_id(self, sql, parametros=()):
        cur = self._con.execute(sql, tuple(parametros))
        if not self._en_transaccion:
            self._con.commit()
        return cur.lastrowid

    @contextmanager
    def transaccion(self):
        self._en_transaccion = True
        try:
            yield self
            self._con.commit()
        except Exception:
            self._con.rollback()
            raise
        finally:
            self._en_transaccion = False

    def cerrar(self):
        self._con.close()


class BaseDatosPostgres(BaseDatos):
    _tipo_id = "SERIAL PRIMARY KEY"

    def __init__(self, dsn: str):
        import psycopg2
        import psycopg2.extras
        self._extras = psycopg2.extras
        self._con = psycopg2.connect(dsn)
        self._en_transaccion = False

    @staticmethod
    def _adaptar(sql: str) -> str:
        return sql.replace("?", "%s")

    def _cursor(self):
        return self._con.cursor(cursor_factory=self._extras.RealDictCursor)

    def ejecutar(self, sql, parametros=()):
        with self._cursor() as cur:
            cur.execute(self._adaptar(sql), tuple(parametros))
        if not self._en_transaccion:
            self._con.commit()

    def consultar(self, sql, parametros=()):
        with self._cursor() as cur:
            cur.execute(self._adaptar(sql), tuple(parametros))
            filas = [dict(f) for f in cur.fetchall()]
        if not self._en_transaccion:
            self._con.commit()
        return filas

    def insertar_con_id(self, sql, parametros=()):
        with self._cursor() as cur:
            cur.execute(self._adaptar(sql) + " RETURNING id", tuple(parametros))
            nuevo = cur.fetchone()["id"]
        if not self._en_transaccion:
            self._con.commit()
        return nuevo

    @contextmanager
    def transaccion(self):
        self._en_transaccion = True
        try:
            yield self
            self._con.commit()
        except Exception:
            self._con.rollback()
            raise
        finally:
            self._en_transaccion = False

    def cerrar(self):
        self._con.close()


class FabricaBaseDatos:
    """Factory Method: elige el motor según configuración (variable de entorno o parámetros)."""

    @staticmethod
    def crear(motor: str = None, destino: str = None) -> BaseDatos:
        motor = (motor or os.getenv("SASFU_DB", "sqlite")).lower()
        if motor == "sqlite":
            return BaseDatosSQLite(destino or os.getenv("SASFU_SQLITE", "sasfu.db"))
        if motor in ("postgres", "postgresql"):
            dsn = destino or os.getenv(
                "SASFU_PG_DSN", "dbname=sasfu user=postgres password=postgres host=localhost")
            return BaseDatosPostgres(dsn)
        raise ValueError(f"Motor de base de datos no soportado: {motor}")


def a_fecha(valor) -> date:
    """SQLite devuelve texto; PostgreSQL devuelve date. Unifica."""
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return date.fromisoformat(str(valor)[:10])


def a_datetime(valor) -> datetime:
    if isinstance(valor, datetime):
        return valor
    return datetime.fromisoformat(str(valor))
