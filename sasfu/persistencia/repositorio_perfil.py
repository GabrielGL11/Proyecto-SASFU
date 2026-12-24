"""Repositorio del perfil editable del aspirante, su historial de cambios y los reportes de datos incorrectos."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from sasfu.dominio.perfil import PerfilAspirante
from sasfu.persistencia.base_datos import BaseDatos, a_datetime


@dataclass
class CambioPerfil:
    identificacion: str
    campo: str
    anterior: Optional[str]
    nuevo: Optional[str]
    fecha: datetime


@dataclass
class ReporteDato:
    identificacion: str
    campo: str
    detalle: str
    fecha: datetime
    atendido: bool = False
    id: Optional[int] = None


class RepositorioPerfiles(ABC):
    @abstractmethod
    def obtener(self, identificacion: str) -> PerfilAspirante: ...

    @abstractmethod
    def guardar(self, perfil: PerfilAspirante, cambios: List[CambioPerfil], ahora: datetime) -> None: ...

    @abstractmethod
    def cambios(self, identificacion: str) -> List[CambioPerfil]: ...

    @abstractmethod
    def reportar(self, reporte: ReporteDato) -> ReporteDato: ...

    @abstractmethod
    def reportes(self, solo_pendientes: bool = True) -> List[ReporteDato]: ...

    @abstractmethod
    def marcar_atendido(self, id_reporte: int) -> None: ...


class RepositorioPerfilesSQL(RepositorioPerfiles):
    def __init__(self, bd: BaseDatos):
        self._bd = bd

    def obtener(self, identificacion):
        f = self._bd.consultar_uno("SELECT * FROM perfil_aspirante WHERE identificacion = ?", (identificacion,))
        if not f:
            return PerfilAspirante(identificacion)
        return PerfilAspirante(identificacion, f["nombres"], f["apellidos"], f["correo"], f["telefono"])

    def guardar(self, p, cambios, ahora):
        valores = (p.nombres, p.apellidos, p.correo, p.telefono, ahora.isoformat())
        with self._bd.transaccion():
            if self._bd.consultar_uno("SELECT 1 AS x FROM perfil_aspirante WHERE identificacion = ?", (p.identificacion,)):
                self._bd.ejecutar("UPDATE perfil_aspirante SET nombres=?, apellidos=?, correo=?, telefono=?, "
                                  "actualizado=? WHERE identificacion=?", valores + (p.identificacion,))
            else:
                self._bd.ejecutar("INSERT INTO perfil_aspirante (nombres, apellidos, correo, telefono, actualizado, "
                                  "identificacion) VALUES (?, ?, ?, ?, ?, ?)", valores + (p.identificacion,))
            for c in cambios:
                self._bd.ejecutar("INSERT INTO perfil_cambio (identificacion, campo, anterior, nuevo, fecha) "
                                  "VALUES (?, ?, ?, ?, ?)",
                                  (c.identificacion, c.campo, c.anterior, c.nuevo, c.fecha.isoformat()))

    def cambios(self, identificacion):
        return [CambioPerfil(f["identificacion"], f["campo"], f["anterior"], f["nuevo"], a_datetime(f["fecha"]))
                for f in self._bd.consultar("SELECT * FROM perfil_cambio WHERE identificacion = ? ORDER BY id",
                                            (identificacion,))]

    def reportar(self, r):
        r.id = self._bd.insertar_con_id(
            "INSERT INTO reporte_dato (identificacion, campo, detalle, fecha, atendido) VALUES (?, ?, ?, ?, 0)",
            (r.identificacion, r.campo, r.detalle, r.fecha.isoformat()))
        return r

    def reportes(self, solo_pendientes=True):
        filtro = "WHERE atendido = 0 " if solo_pendientes else ""
        return [ReporteDato(f["identificacion"], f["campo"], f["detalle"], a_datetime(f["fecha"]),
                            bool(f["atendido"]), f["id"])
                for f in self._bd.consultar(f"SELECT * FROM reporte_dato {filtro}ORDER BY id")]

    def marcar_atendido(self, id_reporte):
        self._bd.ejecutar("UPDATE reporte_dato SET atendido = 1 WHERE id = ?", (id_reporte,))
