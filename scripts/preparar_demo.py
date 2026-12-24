"""Prepara una base de datos vacía: crea el esquema y la cuenta del administrador.

Todo lo demás (Registro Nacional, cronograma, notas…) lo carga el administrador desde la aplicación,
como en la realidad. Los archivos de ejemplo están en la carpeta data/.

Uso:  python -m scripts.preparar_demo [--postgres]
El motor y el destino salen de las variables SASFU_DB / SASFU_SQLITE / SASFU_PG_DSN (ver README).
"""
import sys

from sasfu.aplicacion import crear_aplicacion
from sasfu.persistencia.base_datos import FabricaBaseDatos

ADMIN_USUARIO, ADMIN_CLAVE_INICIAL = "admin", "Admin2026"      # solo demostración: se obliga a cambiarla


def preparar(bd=None, iteraciones_hash=200_000):
    app = crear_aplicacion(bd or FabricaBaseDatos.crear(sys.argv[1].lstrip("-") if len(sys.argv) > 1 else None),
                           iteraciones_hash=iteraciones_hash)
    if not app.autenticacion.existe_cuenta(ADMIN_USUARIO):
        app.autenticacion.crear_administrador(ADMIN_USUARIO, ADMIN_CLAVE_INICIAL)
    return app


if __name__ == "__main__":
    preparar()
    print(f"Listo. Administrador: usuario '{ADMIN_USUARIO}', contraseña inicial '{ADMIN_CLAVE_INICIAL}' (se pide cambiarla).")
    print("Ingrese como administrador y siga la lista de pasos: registro (data/registro_nacional.csv), cronograma y habilitar.")
