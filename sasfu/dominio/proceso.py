"""Proceso de admisión (p. ej. 2026-2) con su cronograma. Rescata la idea de CronogramaAcademico."""
from dataclasses import dataclass
from datetime import date
from enum import Enum


class Fase(Enum):
    ANTES = "Aún no inicia"
    INSCRIPCION = "Inscripción"
    ENTRE_FASES = "Entre inscripción y evaluación"
    EVALUACION = "Evaluación"
    CERRADO = "Evaluación finalizada"


@dataclass
class Proceso:
    codigo: str
    inscripcion_inicio: date
    inscripcion_fin: date
    evaluacion_inicio: date
    evaluacion_fin: date
    resultados_publicados: bool = False
    habilitado: bool = False            # el administrador abre el proceso a los aspirantes
    simulador_activo: bool = False      # examen simulado dentro de la app (opcional)

    def __post_init__(self):
        if self.inscripcion_inicio > self.inscripcion_fin or self.evaluacion_inicio > self.evaluacion_fin:
            raise ValueError("La fecha de inicio no puede ser posterior a la de fin")
        if self.evaluacion_inicio < self.inscripcion_inicio:
            raise ValueError("La evaluación no puede empezar antes que la inscripción")

    def fase(self, hoy: date) -> Fase:
        if hoy < self.inscripcion_inicio:
            return Fase.ANTES
        if hoy <= self.inscripcion_fin:
            return Fase.INSCRIPCION
        if hoy < self.evaluacion_inicio:
            return Fase.ENTRE_FASES
        if hoy <= self.evaluacion_fin:
            return Fase.EVALUACION
        return Fase.CERRADO

    def inscripcion_abierta(self, hoy: date) -> bool:
        return self.fase(hoy) is Fase.INSCRIPCION

    def evaluacion_abierta(self, hoy: date) -> bool:
        return self.fase(hoy) is Fase.EVALUACION
