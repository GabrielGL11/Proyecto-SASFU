"""Inscripción de aspirantes. Los requisitos se validan con una cadena de responsabilidad."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime
from typing import Callable, Optional

from sasfu.dominio.catalogo import Catalogo
from sasfu.dominio.proceso import Proceso
from sasfu.dominio.usuario import Aspirante, Permiso
from sasfu.errores import PermisoDenegado, ValidacionInscripcion
from sasfu.persistencia.repositorio_perfil import RepositorioPerfiles
from sasfu.persistencia.repositorios import Inscripcion, RepositorioInscripciones, RepositorioProcesos


@dataclass
class SolicitudInscripcion:
    aspirante: Aspirante
    proceso: Proceso
    facultad: str
    carrera: str
    sede: str
    hoy: date


class Validador(ABC):
    """Eslabón de la cadena (Chain of Responsibility): valida y pasa al siguiente."""

    def __init__(self):
        self._siguiente: Optional["Validador"] = None

    def luego(self, siguiente: "Validador") -> "Validador":
        self._siguiente = siguiente
        return siguiente

    def validar(self, s: SolicitudInscripcion) -> None:
        self._revisar(s)
        if self._siguiente:
            self._siguiente.validar(s)

    @abstractmethod
    def _revisar(self, s: SolicitudInscripcion) -> None: ...


class ProcesoAbierto(Validador):
    def _revisar(self, s):
        if not s.proceso.habilitado:
            raise ValidacionInscripcion("El proceso aún no fue habilitado por el administrador.")
        if not s.proceso.inscripcion_abierta(s.hoy):
            raise ValidacionInscripcion(
                f"La inscripción del proceso {s.proceso.codigo} no está abierta ({s.proceso.fase(s.hoy).value}).")


class ContactoCompleto(Validador):
    """Exige al menos un medio de contacto (correo o teléfono) para poder avisarle de su proceso."""

    def __init__(self, perfiles: RepositorioPerfiles):
        super().__init__()
        self._perfiles = perfiles

    def _revisar(self, s):
        if not self._perfiles.obtener(s.aspirante.usuario).contacto_completo:
            raise ValidacionInscripcion("Antes de inscribirse registre un correo o un teléfono de contacto.")


class CarreraYSedeValidas(Validador):
    def __init__(self, catalogo: Catalogo):
        super().__init__()
        self._catalogo = catalogo

    def _revisar(self, s):
        if not self._catalogo.existe(s.facultad, s.carrera):
            raise ValidacionInscripcion("La facultad y la carrera elegidas no existen en la oferta.")
        if s.sede not in self._catalogo.sedes():
            raise ValidacionInscripcion("La sede elegida no está habilitada.")


class NoInscritoAun(Validador):
    def __init__(self, inscripciones: RepositorioInscripciones):
        super().__init__()
        self._inscripciones = inscripciones

    def _revisar(self, s):
        if self._inscripciones.buscar(s.aspirante.usuario, s.proceso.codigo):
            raise ValidacionInscripcion("Ya está inscrito en este proceso.")


class ServicioInscripcion:
    def __init__(self, procesos: RepositorioProcesos, inscripciones: RepositorioInscripciones,
                 catalogo: Catalogo, perfiles: RepositorioPerfiles, ahora: Callable[[], datetime] = datetime.now):
        self._procesos, self._inscripciones, self._catalogo, self._ahora = procesos, inscripciones, catalogo, ahora
        self._cadena = ProcesoAbierto()
        self._cadena.luego(ContactoCompleto(perfiles)).luego(CarreraYSedeValidas(catalogo)).luego(NoInscritoAun(inscripciones))

    def inscribir(self, aspirante: Aspirante, facultad: str, carrera: str, sede: str) -> Inscripcion:
        if not aspirante.puede(Permiso.INSCRIBIRSE):
            raise PermisoDenegado("Su rol no puede inscribirse.")
        proceso = self._procesos.vigente()
        if proceso is None:
            raise ValidacionInscripcion("No hay un proceso de admisión configurado.")
        ahora = self._ahora()
        self._cadena.validar(SolicitudInscripcion(aspirante, proceso, facultad, carrera, sede, ahora.date()))
        return self._inscripciones.crear(
            Inscripcion(aspirante.usuario, proceso.codigo, facultad, carrera, sede, ahora))

    def mi_inscripcion(self, aspirante: Aspirante) -> Optional[Inscripcion]:
        proceso = self._procesos.vigente()
        return self._inscripciones.buscar(aspirante.usuario, proceso.codigo) if proceso else None
