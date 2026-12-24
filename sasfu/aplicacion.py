"""Raíz de composición: aquí (y solo aquí) se eligen las implementaciones concretas y se inyectan."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable

from sasfu.dominio.catalogo import Catalogo
from sasfu.dominio.examen import FabricaEstructura
from sasfu.dominio.seguridad import HasheadorPBKDF2
from sasfu.persistencia.base_datos import BaseDatos, FabricaBaseDatos
from sasfu.persistencia.repositorio_examen import RepositorioBancoSQL, RepositorioIntentosSQL
from sasfu.persistencia.repositorio_notas import RepositorioNotasSQL
from sasfu.persistencia.repositorio_perfil import RepositorioPerfilesSQL
from sasfu.persistencia.repositorio_puntaje import RepositorioConfiguracionSQL, RepositorioResultadosSQL
from sasfu.persistencia.repositorio_registro import RepositorioRegistroSQL
from sasfu.persistencia.repositorios import (RepositorioCuentasSQL, RepositorioInscripcionesSQL,
                                             RepositorioProcesosSQL)
from sasfu.servicios.autenticacion import ServicioAutenticacion
from sasfu.servicios.banco_preguntas import ServicioBanco
from sasfu.servicios.examen import ServicioExamen
from sasfu.servicios.importador_registro import ServicioRegistro
from sasfu.servicios.inscripcion import ServicioInscripcion
from sasfu.servicios.notas import ServicioNotas
from sasfu.servicios.perfil import ServicioPerfil
from sasfu.servicios.proceso import ServicioProceso
from sasfu.servicios.puntaje import ServicioConfiguracion, ServicioResultados


@dataclass
class Aplicacion:
    bd: BaseDatos
    catalogo: Catalogo
    autenticacion: ServicioAutenticacion
    inscripcion: ServicioInscripcion
    examen: ServicioExamen
    banco: ServicioBanco
    configuracion: ServicioConfiguracion
    resultados: ServicioResultados
    proceso: ServicioProceso
    registro: RepositorioRegistroSQL
    servicio_registro: ServicioRegistro
    notas: ServicioNotas
    perfil: ServicioPerfil


def crear_aplicacion(bd: BaseDatos = None, estructura: str = "uleam", duracion_minutos: int = 120,
                     iteraciones_hash: int = 200_000,
                     ahora: Callable[[], datetime] = datetime.now) -> Aplicacion:
    bd = bd or FabricaBaseDatos.crear()
    bd.crear_esquema()
    catalogo = Catalogo.desde_archivos()
    registro, cuentas = RepositorioRegistroSQL(bd), RepositorioCuentasSQL(bd)
    procesos, inscripciones = RepositorioProcesosSQL(bd), RepositorioInscripcionesSQL(bd)
    banco, perfiles, repo_notas = RepositorioBancoSQL(bd), RepositorioPerfilesSQL(bd), RepositorioNotasSQL(bd)
    intentos = RepositorioIntentosSQL(bd, banco, timedelta(minutes=duracion_minutos))
    config, resultados = RepositorioConfiguracionSQL(bd), RepositorioResultadosSQL(bd)
    notas = ServicioNotas(procesos, inscripciones, repo_notas, ahora)
    examen = ServicioExamen(procesos, inscripciones, banco, intentos, catalogo,
                            FabricaEstructura.crear(estructura), notas, ahora=ahora)
    return Aplicacion(
        bd=bd, catalogo=catalogo, registro=registro, servicio_registro=ServicioRegistro(registro),
        autenticacion=ServicioAutenticacion(cuentas, registro, HasheadorPBKDF2(iteraciones_hash), procesos, ahora),
        inscripcion=ServicioInscripcion(procesos, inscripciones, catalogo, perfiles, ahora),
        examen=examen, notas=notas, perfil=ServicioPerfil(perfiles, ahora),
        banco=ServicioBanco(banco),
        configuracion=ServicioConfiguracion(procesos, config, ahora),
        resultados=ServicioResultados(procesos, config, notas, examen, registro, resultados, ahora=ahora),
        proceso=ServicioProceso(procesos, registro, banco, repo_notas))
