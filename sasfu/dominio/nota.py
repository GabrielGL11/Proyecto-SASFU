"""Cálculo de la nota final: ponderación examen/grado + puntos de acción afirmativa (parametrizable)."""
from dataclasses import dataclass, field
from typing import Dict

from sasfu.dominio.accion_afirmativa import AccionAfirmativa, Bloque
from sasfu.dominio.ciudadano import RegistroCiudadano


@dataclass
class ConfiguracionPuntaje:
    """Parámetros editables SOLO por el administrador y bloqueados al publicar resultados."""

    proceso: str
    peso_examen: float = 0.5
    peso_grado: float = 0.5
    tope_vulnerabilidad: float = 35
    puntos: Dict[AccionAfirmativa, float] = field(
        default_factory=lambda: {c: float(c.puntos_defecto) for c in AccionAfirmativa})

    def validar(self) -> None:
        if not (0 <= self.peso_examen <= 1 and 0 <= self.peso_grado <= 1):
            raise ValueError("Los pesos deben estar entre 0 y 1")
        if abs(self.peso_examen + self.peso_grado - 1) > 1e-9:
            raise ValueError("Los pesos de examen y nota de grado deben sumar 1 (100%)")
        if self.tope_vulnerabilidad < 0 or any(v < 0 for v in self.puntos.values()):
            raise ValueError("Los puntos no pueden ser negativos")


@dataclass(frozen=True)
class NotaFinal:
    nota_examen: float
    nota_grado: float                       # ya en escala 1000
    base: float                             # ponderación examen/grado
    detalle_puntos: Dict[AccionAfirmativa, float]
    puntos_accion_afirmativa: float
    nota_final: float


class CalculadoraNotaFinal:
    def calcular(self, registro: RegistroCiudadano, nota_examen: float, config: ConfiguracionPuntaje) -> NotaFinal:
        config.validar()
        grado_1000 = registro.nota_grado * 100
        base = grado_1000 * config.peso_grado + nota_examen * config.peso_examen
        detalle = {c: config.puntos[c] for c in registro.condiciones()}
        vulnerables = sum(p for c, p in detalle.items() if c.bloque is Bloque.VULNERABILIDAD)
        exceso = max(0.0, vulnerables - config.tope_vulnerabilidad)
        puntos = sum(detalle.values()) - exceso
        return NotaFinal(round(nota_examen, 2), round(grado_1000, 2), round(base, 2), detalle,
                         round(puntos, 2), round(base + puntos, 2))
