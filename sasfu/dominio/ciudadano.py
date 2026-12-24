"""Registro Nacional simulado: datos de una persona tal como los entregaría el servicio externo."""
from dataclasses import dataclass, field
from datetime import date
from typing import Dict

from sasfu.dominio.accion_afirmativa import AccionAfirmativa
from sasfu.dominio.identificacion import Identificacion


@dataclass(frozen=True)
class RegistroCiudadano:
    identificacion: Identificacion
    nombres: str
    apellidos: str
    fecha_nacimiento: date
    pais: str
    nacionalidad: str
    nota_grado: float                      # escala 0-10, la entrega el registro, no el usuario
    banderas: Dict[AccionAfirmativa, int] = field(default_factory=dict)   # 1 = tiene, 0 = no

    def __post_init__(self):
        if not 0 <= self.nota_grado <= 10:
            raise ValueError("La nota de grado debe estar entre 0 y 10")
        for bandera, v in self.banderas.items():
            if v not in (0, 1):
                raise ValueError(f"La bandera {bandera.name} debe ser 0 o 1")

    def edad(self, hoy: date = None) -> int:
        """La edad se calcula, no se guarda (cambia con el tiempo)."""
        hoy = hoy or date.today()
        cumplio = (hoy.month, hoy.day) >= (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
        return hoy.year - self.fecha_nacimiento.year - (0 if cumplio else 1)

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}"

    def tiene(self, condicion: AccionAfirmativa) -> bool:
        return self.banderas.get(condicion, 0) == 1

    def condiciones(self):
        return [c for c in AccionAfirmativa if self.tiene(c)]
