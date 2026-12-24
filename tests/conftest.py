"""Fixture de base de datos: SQLite siempre; PostgreSQL si SASFU_PG_DSN está definida."""
import os

import pytest

from sasfu.persistencia.base_datos import BaseDatosPostgres, BaseDatosSQLite

MOTORES = ["sqlite"] + (["postgres"] if os.getenv("SASFU_PG_DSN") else [])


@pytest.fixture(params=MOTORES)
def bd(request):
    if request.param == "sqlite":
        base = BaseDatosSQLite(":memory:")
    else:
        base = BaseDatosPostgres(os.environ["SASFU_PG_DSN"])
        base.ejecutar("DROP SCHEMA public CASCADE")
        base.ejecutar("CREATE SCHEMA public")
    base.crear_esquema()
    yield base
    base.cerrar()
