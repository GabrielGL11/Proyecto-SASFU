"""Repositorio de las notas de examen registradas."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from sasfu.persistencia.base_datos import BaseDatos, a_datetime


@dataclass
class NotaExamen:
    identificacion: str
    proceso: str
    nota: float
    origen: str                 # IMPORTACION | SIMULADOR
    registrada: datetime


class RepositorioNotas(ABC):
    @abstractmethod
    def guardar(self, nota: NotaExamen) -> bool:
        """Inserta o reemplaza. Devuelve True si ya existía una nota (actualización)."""

    @abstractmethod
    def buscar(self, identificacion: str, proceso: str) -> Optional[NotaExamen]: ...

    @abstractmethod
    def listar(self, proceso: str) -> List[NotaExamen]: ...


class RepositorioNotasSQL(RepositorioNotas):
    def __init__(self, bd: BaseDatos):
        self._bd = bd

    @staticmethod
    def _a_nota(f):
        return NotaExamen(f["identificacion"], f["proceso"], float(f["nota"]), f["origen"], a_datetime(f["registrada"]))

    def buscar(self, identificacion, proceso):
        f = self._bd.consultar_uno("SELECT * FROM nota_examen WHERE identificacion = ? AND proceso = ?",
                                   (identificacion, proceso))
        return self._a_nota(f) if f else None

    def guardar(self, n):
        existia = self.buscar(n.identificacion, n.proceso) is not None
        if existia:
            self._bd.ejecutar("UPDATE nota_examen SET nota = ?, origen = ?, registrada = ? "
                              "WHERE identificacion = ? AND proceso = ?",
                              (n.nota, n.origen, n.registrada.isoformat(), n.identificacion, n.proceso))
        else:
            self._bd.ejecutar("INSERT INTO nota_examen (identificacion, proceso, nota, origen, registrada) "
                              "VALUES (?, ?, ?, ?, ?)",
                              (n.identificacion, n.proceso, n.nota, n.origen, n.registrada.isoformat()))
        return existia

    def listar(self, proceso):
        return [self._a_nota(f) for f in self._bd.consultar(
            "SELECT * FROM nota_examen WHERE proceso = ? ORDER BY identificacion", (proceso,))]
