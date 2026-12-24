"""Oferta (facultades y carreras), sedes y área de conocimiento de cada facultad."""
import json
from enum import Enum
from pathlib import Path
from typing import Dict, List

DATOS = Path(__file__).resolve().parents[2] / "data"


class Area(Enum):
    """Define las dos materias del bloque específico del examen."""

    SALUD = "Salud"
    ADMINISTRACION = "Administración"
    INGENIERIA = "Ingeniería, TIC y Agro"
    EDUCACION_SOCIALES = "Educación, Sociales, Derecho y Servicios"


class Catalogo:
    def __init__(self, carreras: Dict[str, List[str]], sedes: List[str], areas: Dict[str, Area]):
        self._carreras, self._sedes, self._areas = carreras, sedes, areas
        faltan = set(carreras) - set(areas)
        if faltan:
            raise ValueError(f"Facultades sin área de conocimiento: {sorted(faltan)}")

    @classmethod
    def desde_archivos(cls, carpeta: Path = DATOS) -> "Catalogo":
        carreras = json.loads((carpeta / "facultad_carrera.json").read_text(encoding="utf-8"))
        sedes = [s["nombre"] for s in json.loads((carpeta / "sedes.json").read_text(encoding="utf-8"))
                 if s.get("activa", True)]
        areas = {f: Area[a] for f, a in
                 json.loads((carpeta / "areas_facultad.json").read_text(encoding="utf-8")).items()}
        return cls(carreras, sedes, areas)

    def facultades(self) -> List[str]:
        return list(self._carreras)

    def carreras(self, facultad: str) -> List[str]:
        return list(self._carreras.get(facultad, []))

    def sedes(self) -> List[str]:
        return list(self._sedes)

    def area_de(self, facultad: str) -> Area:
        return self._areas[facultad]

    def existe(self, facultad: str, carrera: str) -> bool:
        return carrera in self._carreras.get(facultad, [])
