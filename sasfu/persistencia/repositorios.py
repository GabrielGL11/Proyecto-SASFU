"""Repositorios de cuentas, procesos e inscripciones (interfaz + implementación SQL)."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from sasfu.dominio.proceso import Proceso
from sasfu.dominio.usuario import Cuenta, Rol
from sasfu.persistencia.base_datos import BaseDatos, a_datetime, a_fecha


# ---------------------------------------------------------------- cuentas
class RepositorioCuentas(ABC):
    @abstractmethod
    def buscar(self, usuario: str) -> Optional[Cuenta]: ...

    @abstractmethod
    def crear(self, cuenta: Cuenta) -> None: ...

    @abstractmethod
    def actualizar_contrasena(self, usuario: str, nuevo_hash: str, debe_cambiar: bool) -> None: ...


class RepositorioCuentasSQL(RepositorioCuentas):
    def __init__(self, bd: BaseDatos):
        self._bd = bd

    def buscar(self, usuario):
        f = self._bd.consultar_uno("SELECT * FROM cuenta WHERE usuario = ?", (usuario,))
        if not f:
            return None
        return Cuenta(f["usuario"], Rol(f["rol"]), f["hash_contrasena"],
                      bool(f["debe_cambiar"]), a_datetime(f["creada"]))

    def crear(self, c):
        self._bd.ejecutar(
            "INSERT INTO cuenta (usuario, rol, hash_contrasena, debe_cambiar, creada) VALUES (?, ?, ?, ?, ?)",
            (c.usuario, c.rol.value, c.hash_contrasena, int(c.debe_cambiar), c.creada.isoformat()))

    def actualizar_contrasena(self, usuario, nuevo_hash, debe_cambiar):
        self._bd.ejecutar("UPDATE cuenta SET hash_contrasena = ?, debe_cambiar = ? WHERE usuario = ?",
                          (nuevo_hash, int(debe_cambiar), usuario))


# ---------------------------------------------------------------- procesos
class RepositorioProcesos(ABC):
    @abstractmethod
    def buscar(self, codigo: str) -> Optional[Proceso]: ...

    @abstractmethod
    def guardar(self, proceso: Proceso) -> None: ...

    @abstractmethod
    def vigente(self) -> Optional[Proceso]:
        """El proceso más reciente (por código)."""


class RepositorioProcesosSQL(RepositorioProcesos):
    def __init__(self, bd: BaseDatos):
        self._bd = bd

    @staticmethod
    def _a_proceso(f):
        return Proceso(f["codigo"], a_fecha(f["inscripcion_inicio"]), a_fecha(f["inscripcion_fin"]),
                       a_fecha(f["evaluacion_inicio"]), a_fecha(f["evaluacion_fin"]),
                       bool(f["resultados_publicados"]), bool(f["habilitado"]), bool(f["simulador_activo"]))

    def buscar(self, codigo):
        f = self._bd.consultar_uno("SELECT * FROM proceso WHERE codigo = ?", (codigo,))
        return self._a_proceso(f) if f else None

    def vigente(self):
        f = self._bd.consultar_uno("SELECT * FROM proceso ORDER BY codigo DESC LIMIT 1")
        return self._a_proceso(f) if f else None

    def guardar(self, p):
        datos = (p.inscripcion_inicio.isoformat(), p.inscripcion_fin.isoformat(),
                 p.evaluacion_inicio.isoformat(), p.evaluacion_fin.isoformat(), int(p.resultados_publicados),
                 int(p.habilitado), int(p.simulador_activo))
        if self.buscar(p.codigo):
            self._bd.ejecutar(
                "UPDATE proceso SET inscripcion_inicio=?, inscripcion_fin=?, evaluacion_inicio=?, "
                "evaluacion_fin=?, resultados_publicados=?, habilitado=?, simulador_activo=? WHERE codigo=?",
                datos + (p.codigo,))
        else:
            self._bd.ejecutar(
                "INSERT INTO proceso (inscripcion_inicio, inscripcion_fin, evaluacion_inicio, "
                "evaluacion_fin, resultados_publicados, habilitado, simulador_activo, codigo) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", datos + (p.codigo,))


# ---------------------------------------------------------------- inscripciones
@dataclass
class Inscripcion:
    identificacion: str
    proceso: str
    facultad: str
    carrera: str
    sede: str
    fecha: datetime
    id: Optional[int] = None


class RepositorioInscripciones(ABC):
    @abstractmethod
    def buscar(self, identificacion: str, proceso: str) -> Optional[Inscripcion]: ...

    @abstractmethod
    def crear(self, inscripcion: Inscripcion) -> Inscripcion: ...

    @abstractmethod
    def listar(self, proceso: str) -> List[Inscripcion]: ...


class RepositorioInscripcionesSQL(RepositorioInscripciones):
    def __init__(self, bd: BaseDatos):
        self._bd = bd

    @staticmethod
    def _a_insc(f):
        return Inscripcion(f["identificacion"], f["proceso"], f["facultad"], f["carrera"],
                           f["sede"], a_datetime(f["fecha"]), f["id"])

    def buscar(self, identificacion, proceso):
        f = self._bd.consultar_uno(
            "SELECT * FROM inscripcion WHERE identificacion = ? AND proceso = ?", (identificacion, proceso))
        return self._a_insc(f) if f else None

    def crear(self, i):
        i.id = self._bd.insertar_con_id(
            "INSERT INTO inscripcion (identificacion, proceso, facultad, carrera, sede, fecha) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (i.identificacion, i.proceso, i.facultad, i.carrera, i.sede, i.fecha.isoformat()))
        return i

    def listar(self, proceso):
        return [self._a_insc(f) for f in self._bd.consultar(
            "SELECT * FROM inscripcion WHERE proceso = ? ORDER BY id", (proceso,))]
