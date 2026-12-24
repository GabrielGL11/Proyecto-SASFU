"""Repositorios de la configuración de puntajes (con auditoría) y de los resultados publicados."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from sasfu.dominio.accion_afirmativa import AccionAfirmativa
from sasfu.dominio.nota import ConfiguracionPuntaje
from sasfu.persistencia.base_datos import BaseDatos, a_datetime


@dataclass
class CambioConfig:
    proceso: str
    usuario: str
    campo: str
    anterior: Optional[str]
    nuevo: str
    fecha: datetime


class RepositorioConfiguracion(ABC):
    @abstractmethod
    def obtener(self, proceso: str) -> ConfiguracionPuntaje:
        """Devuelve la configuración del proceso (valores por defecto si aún no existe)."""

    @abstractmethod
    def guardar(self, config: ConfiguracionPuntaje, cambios: List[CambioConfig]) -> None:
        """Guarda la configuración y su auditoría en una sola transacción."""

    @abstractmethod
    def auditoria(self, proceso: str) -> List[CambioConfig]: ...


class RepositorioConfiguracionSQL(RepositorioConfiguracion):
    def __init__(self, bd: BaseDatos):
        self._bd = bd

    def obtener(self, proceso):
        f = self._bd.consultar_uno("SELECT * FROM config_puntaje WHERE proceso = ?", (proceso,))
        if not f:
            return ConfiguracionPuntaje(proceso)
        cfg = ConfiguracionPuntaje(proceso, float(f["peso_examen"]), float(f["peso_grado"]),
                                   float(f["tope_vulnerabilidad"]))
        for fila in self._bd.consultar("SELECT * FROM config_puntos WHERE proceso = ?", (proceso,)):
            cfg.puntos[AccionAfirmativa[fila["condicion"]]] = float(fila["puntos"])
        return cfg

    def guardar(self, cfg, cambios):
        with self._bd.transaccion():
            self._bd.ejecutar("DELETE FROM config_puntos WHERE proceso = ?", (cfg.proceso,))
            self._bd.ejecutar("DELETE FROM config_puntaje WHERE proceso = ?", (cfg.proceso,))
            self._bd.ejecutar(
                "INSERT INTO config_puntaje (proceso, peso_examen, peso_grado, tope_vulnerabilidad) VALUES (?, ?, ?, ?)",
                (cfg.proceso, cfg.peso_examen, cfg.peso_grado, cfg.tope_vulnerabilidad))
            for c, p in cfg.puntos.items():
                self._bd.ejecutar("INSERT INTO config_puntos (proceso, condicion, puntos) VALUES (?, ?, ?)",
                                  (cfg.proceso, c.name, p))
            for x in cambios:
                self._bd.ejecutar(
                    "INSERT INTO config_auditoria (proceso, usuario, campo, anterior, nuevo, fecha) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (x.proceso, x.usuario, x.campo, x.anterior, x.nuevo, x.fecha.isoformat()))

    def auditoria(self, proceso):
        return [CambioConfig(f["proceso"], f["usuario"], f["campo"], f["anterior"], f["nuevo"], a_datetime(f["fecha"]))
                for f in self._bd.consultar("SELECT * FROM config_auditoria WHERE proceso = ? ORDER BY id", (proceso,))]


@dataclass
class ResultadoFinal:
    identificacion: str
    proceso: str
    nota_examen: float
    nota_grado: float
    puntos_accion_afirmativa: float
    nota_final: float
    condiciones: str
    publicada: datetime


class RepositorioResultados(ABC):
    @abstractmethod
    def guardar_muchos(self, resultados: List[ResultadoFinal]) -> None: ...

    @abstractmethod
    def buscar(self, identificacion: str, proceso: str) -> Optional[ResultadoFinal]: ...

    @abstractmethod
    def listar(self, proceso: str) -> List[ResultadoFinal]: ...


class RepositorioResultadosSQL(RepositorioResultados):
    def __init__(self, bd: BaseDatos):
        self._bd = bd

    @staticmethod
    def _a_res(f):
        return ResultadoFinal(f["identificacion"], f["proceso"], float(f["nota_examen"]), float(f["nota_grado"]),
                              float(f["puntos_accion_afirmativa"]), float(f["nota_final"]), f["condiciones"],
                              a_datetime(f["publicada"]))

    def guardar_muchos(self, resultados):
        with self._bd.transaccion():
            for r in resultados:
                self._bd.ejecutar(
                    "INSERT INTO resultado_final (identificacion, proceso, nota_examen, nota_grado, "
                    "puntos_accion_afirmativa, nota_final, condiciones, publicada) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (r.identificacion, r.proceso, r.nota_examen, r.nota_grado, r.puntos_accion_afirmativa,
                     r.nota_final, r.condiciones, r.publicada.isoformat()))

    def buscar(self, identificacion, proceso):
        f = self._bd.consultar_uno(
            "SELECT * FROM resultado_final WHERE identificacion = ? AND proceso = ?", (identificacion, proceso))
        return self._a_res(f) if f else None

    def listar(self, proceso):
        return [self._a_res(f) for f in self._bd.consultar(
            "SELECT * FROM resultado_final WHERE proceso = ? ORDER BY nota_final DESC", (proceso,))]
