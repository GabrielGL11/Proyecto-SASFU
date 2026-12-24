"""Utilidades de prueba: arman la aplicación completa con la misma raíz de composición que el programa real."""
from datetime import date, datetime
from pathlib import Path

from sasfu.aplicacion import crear_aplicacion
from sasfu.dominio.usuario import Administrador

RAIZ = Path(__file__).resolve().parents[1]
CSV = RAIZ / "data" / "registro_nacional.csv"
BANCO = RAIZ / "data" / "banco_preguntas.csv"
HOY = datetime(2026, 7, 5, 10, 0)            # dentro de la inscripción
DIA_EVAL = datetime(2026, 7, 30, 9, 0)       # dentro de la evaluación
CLAVE_ADMIN = "Admin2026"


class Reloj:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def identificacion(n: int) -> str:
    """Identificación de la fila n (1 = primera persona) del registro de ejemplo."""
    return CSV.read_text(encoding="utf-8").splitlines()[n].split(",")[0]


def preparar_app(bd, simulador=False, habilitar=True, estructura="uleam", cargar_registro=True):
    """Devuelve (app, reloj, admin) con el proceso 2026-2 definido y, según se pida, listo para aspirantes."""
    reloj = Reloj(HOY)
    app = crear_aplicacion(bd, estructura=estructura, iteraciones_hash=1000, ahora=reloj)
    admin = Administrador("admin", "admin")
    if cargar_registro:
        app.servicio_registro.importar(admin, CSV)
    app.proceso.guardar_cronograma(admin, "2026-2", date(2026, 6, 23), date(2026, 7, 11),
                                   date(2026, 7, 28), date(2026, 8, 8))
    if simulador:
        app.proceso.activar_simulador(admin, True)
        app.banco.importar_csv(admin, BANCO)
    if habilitar:
        app.proceso.habilitar(admin)
    return app, reloj, admin


def entrar_aspirante(app, n, clave=None):
    """Inicia sesión como el aspirante n (clave inicial = identificación) y devuelve su Aspirante."""
    ident = identificacion(n)
    return app.autenticacion.iniciar_sesion(ident, clave or ident).usuario


def aspirante_listo(app, n, facultad="Ciencias de la Salud", carrera=None, sede=None, correo="a@b.com"):
    """Aspirante que ya completó su contacto y se inscribió."""
    a = entrar_aspirante(app, n)
    app.perfil.actualizar(a, correo=correo)
    carrera = carrera or app.catalogo.carreras(facultad)[0]
    app.inscripcion.inscribir(a, facultad, carrera, sede or app.catalogo.sedes()[0])
    return a
