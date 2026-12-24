"""Repositorio del Registro Nacional simulado."""
from abc import ABC, abstractmethod
from typing import Iterable, Optional

from sasfu.dominio.accion_afirmativa import AccionAfirmativa
from sasfu.dominio.ciudadano import RegistroCiudadano
from sasfu.dominio.identificacion import Identificacion, crear_identificacion
from sasfu.persistencia.base_datos import BaseDatos, a_fecha

_BANDERAS = [c.columna for c in AccionAfirmativa]
_COLUMNAS = ["identificacion", "tipo", "nombres", "apellidos", "fecha_nacimiento",
             "pais", "nacionalidad", "nota_grado"] + _BANDERAS


class RepositorioRegistro(ABC):
    """Interfaz que consume el dominio (DIP)."""

    @abstractmethod
    def buscar(self, identificacion: Identificacion) -> Optional[RegistroCiudadano]: ...

    @abstractmethod
    def guardar(self, registro: RegistroCiudadano) -> None: ...

    @abstractmethod
    def contar(self) -> int: ...


class RepositorioRegistroSQL(RepositorioRegistro):
    def __init__(self, bd: BaseDatos):
        self._bd = bd

    def buscar(self, identificacion):
        fila = self._bd.consultar_uno(
            "SELECT * FROM registro_nacional WHERE identificacion = ?", (identificacion.valor,))
        return self._a_registro(fila) if fila else None

    def guardar(self, registro):
        valores = [registro.identificacion.valor, registro.identificacion.tipo,
                   registro.nombres, registro.apellidos, registro.fecha_nacimiento.isoformat(),
                   registro.pais, registro.nacionalidad, registro.nota_grado]
        valores += [registro.banderas.get(c, 0) for c in AccionAfirmativa]
        marcadores = ", ".join("?" * len(_COLUMNAS))
        actualizar = ", ".join(f"{c} = ?" for c in _COLUMNAS[1:])
        if self.buscar(registro.identificacion):
            self._bd.ejecutar(
                f"UPDATE registro_nacional SET {actualizar} WHERE identificacion = ?",
                valores[1:] + [valores[0]])
        else:
            self._bd.ejecutar(
                f"INSERT INTO registro_nacional ({', '.join(_COLUMNAS)}) VALUES ({marcadores})", valores)

    def guardar_muchos(self, registros: Iterable[RegistroCiudadano]) -> int:
        n = 0
        with self._bd.transaccion():
            for r in registros:
                self.guardar(r)
                n += 1
        return n

    def contar(self):
        return int(self._bd.consultar_uno("SELECT COUNT(*) AS n FROM registro_nacional")["n"])

    @staticmethod
    def _a_registro(fila) -> RegistroCiudadano:
        return RegistroCiudadano(
            identificacion=crear_identificacion(fila["identificacion"]),
            nombres=fila["nombres"], apellidos=fila["apellidos"],
            fecha_nacimiento=a_fecha(fila["fecha_nacimiento"]),
            pais=fila["pais"], nacionalidad=fila["nacionalidad"],
            nota_grado=float(fila["nota_grado"]),
            banderas={c: int(fila[c.columna]) for c in AccionAfirmativa})
