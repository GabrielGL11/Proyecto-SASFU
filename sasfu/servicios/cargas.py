"""Resultado común de las cargas masivas (registro, notas): qué entró y qué falló, fila por fila."""
from dataclasses import dataclass, field
from typing import List


@dataclass
class ResultadoCarga:
    registradas: int = 0
    actualizadas: int = 0
    errores: List[str] = field(default_factory=list)

    @property
    def total_ok(self) -> int:
        return self.registradas + self.actualizadas

    def resumen(self) -> str:
        return (f"{self.registradas} nuevas, {self.actualizadas} actualizadas, "
                f"{len(self.errores)} con error")
