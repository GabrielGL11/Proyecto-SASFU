"""Lectores de archivos de notas: CSV, JSON o Excel. Cada formato es una estrategia (Strategy + Factory)."""
import csv
import json
import unicodedata
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List

from sasfu.errores import ErrorSASFU

_SINONIMOS = {
    "identificacion": {"identificacion", "cedula", "cedula_pasaporte", "id", "usuario", "documento"},
    "nota": {"nota", "calificacion", "puntaje", "nota_examen", "score", "grade"},
}


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def normalizar_columna(nombre) -> str:
    limpio = _sin_tildes(str(nombre).strip().lower()).replace(" ", "_").replace("/", "_")
    for oficial, variantes in _SINONIMOS.items():
        if limpio in variantes:
            return oficial
    return limpio


class LectorNotas(ABC):
    """Devuelve filas con las claves 'identificacion' y 'nota' (texto o número, sin validar)."""

    @abstractmethod
    def leer(self, ruta: Path) -> List[Dict]: ...

    @staticmethod
    def _normalizar(filas) -> List[Dict]:
        salida = []
        for fila in filas:
            salida.append({normalizar_columna(k): v for k, v in fila.items()})
        if salida and not {"identificacion", "nota"} <= set(salida[0]):
            raise ErrorSASFU("El archivo debe tener las columnas 'identificacion' y 'nota'.")
        return salida


class LectorCSV(LectorNotas):
    def leer(self, ruta):
        with open(ruta, newline="", encoding="utf-8-sig") as f:
            muestra = f.read(2048)
            f.seek(0)
            delimitador = ";" if muestra.count(";") > muestra.count(",") else ","
            return self._normalizar(list(csv.DictReader(f, delimiter=delimitador)))


class LectorJSON(LectorNotas):
    def leer(self, ruta):
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        if isinstance(datos, dict):
            datos = datos.get("notas") or datos.get("data") or []
        if not isinstance(datos, list) or not all(isinstance(x, dict) for x in datos):
            raise ErrorSASFU("El JSON debe ser una lista de objetos con 'identificacion' y 'nota'.")
        return self._normalizar(datos)


class LectorExcel(LectorNotas):
    def leer(self, ruta):
        try:
            from openpyxl import load_workbook
        except ImportError:
            raise ErrorSASFU("Para leer Excel instale openpyxl (pip install openpyxl) o guarde el archivo como CSV.")
        hoja = load_workbook(ruta, read_only=True, data_only=True).active
        filas = list(hoja.iter_rows(values_only=True))
        if not filas:
            return []
        encabezado = [str(c) if c is not None else "" for c in filas[0]]
        return self._normalizar([dict(zip(encabezado, f)) for f in filas[1:] if any(c is not None for c in f)])


class FabricaLectorNotas:
    _POR_EXTENSION = {".csv": LectorCSV, ".json": LectorJSON, ".xlsx": LectorExcel}

    @classmethod
    def para(cls, ruta) -> LectorNotas:
        ext = Path(ruta).suffix.lower()
        if ext not in cls._POR_EXTENSION:
            raise ErrorSASFU("Formato no soportado: use .csv, .json o .xlsx.")
        return cls._POR_EXTENSION[ext]()
