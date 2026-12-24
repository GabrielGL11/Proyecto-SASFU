"""Modelo del examen de ingreso: materias, preguntas, estructura (Strategy) y estados del intento (State)."""
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import List, Optional, Tuple

from sasfu.dominio.catalogo import Area
from sasfu.errores import ExamenNoDisponible


class Materia(Enum):
    VERBAL = "Razonamiento verbal"
    NUMERICO = "Razonamiento numérico"
    MATEMATICA = "Matemática"
    LENGUA = "Lengua y Literatura"
    FISICA = "Física"
    BIOLOGIA = "Biología"
    QUIMICA = "Química"
    HISTORIA = "Historia"


ESPECIFICAS = {
    Area.SALUD: (Materia.BIOLOGIA, Materia.QUIMICA),
    Area.ADMINISTRACION: (Materia.MATEMATICA, Materia.LENGUA),
    Area.INGENIERIA: (Materia.MATEMATICA, Materia.FISICA),
    Area.EDUCACION_SOCIALES: (Materia.LENGUA, Materia.HISTORIA),
}


@dataclass(frozen=True)
class Pregunta:
    materia: Materia
    enunciado: str
    opciones: Tuple[str, str, str, str]
    correcta: int                           # índice 0-3 en `opciones`
    id: Optional[int] = None

    def __post_init__(self):
        if len(self.opciones) != 4 or len(set(self.opciones)) != 4:
            raise ValueError("Cada pregunta necesita 4 opciones distintas")
        if not 0 <= self.correcta <= 3:
            raise ValueError("La opción correcta debe ser 0-3")


@dataclass(frozen=True)
class Bloque:
    materia: Materia
    cantidad: int
    puntos: float


# ------------------------------------------------------------------ Strategy: estructura
class EstructuraExamen(ABC):
    @abstractmethod
    def bloques(self, area: Area) -> List[Bloque]: ...

    def total_preguntas(self, area: Area) -> int:
        return sum(b.cantidad for b in self.bloques(area))


class EstructuraUleam(EstructuraExamen):
    """80 preguntas: 10 verbal + 10 numérico (11 pts) + 2 materias específicas de 30 (13 pts) = 1000."""

    def bloques(self, area):
        a, b = ESPECIFICAS[area]
        return [Bloque(Materia.VERBAL, 10, 11), Bloque(Materia.NUMERICO, 10, 11),
                Bloque(a, 30, 13), Bloque(b, 30, 13)]


class EstructuraReducida(EstructuraExamen):
    """Versión corta para demostraciones y pruebas: misma proporción, `factor` veces menos preguntas."""

    def __init__(self, factor: int = 4):
        self._base, self._factor = EstructuraUleam(), factor

    def bloques(self, area):
        return [Bloque(b.materia, max(1, b.cantidad // self._factor), b.puntos) for b in self._base.bloques(area)]


class FabricaEstructura:
    """Factory: nombre de configuración -> estrategia."""

    _REGISTRO = {"uleam": EstructuraUleam, "reducida": EstructuraReducida}

    @classmethod
    def crear(cls, nombre: str = "uleam") -> EstructuraExamen:
        try:
            return cls._REGISTRO[nombre.lower()]()
        except KeyError:
            raise ValueError(f"Estructura de examen desconocida: {nombre}")


# ------------------------------------------------------------------ selección aleatoria
@dataclass
class PreguntaAsignada:
    """Una pregunta dentro de un intento: orden, permutación de opciones y respuesta del aspirante."""

    pregunta: Pregunta
    orden: int
    orden_opciones: Tuple[int, int, int, int]       # orden_opciones[i] = índice original que se muestra en la posición i
    puntos: float
    respuesta: Optional[int] = None                 # posición mostrada elegida

    @property
    def opciones_mostradas(self) -> List[str]:
        return [self.pregunta.opciones[i] for i in self.orden_opciones]

    @property
    def es_correcta(self) -> bool:
        return self.respuesta is not None and self.orden_opciones[self.respuesta] == self.pregunta.correcta


class SelectorPreguntas:
    """Sortea de cada materia las preguntas pedidas y mezcla el orden de las opciones."""

    def __init__(self, rng: random.Random = None):
        self._rng = rng or random.SystemRandom()

    def sortear(self, estructura: EstructuraExamen, area: Area, banco_por_materia: dict) -> List[PreguntaAsignada]:
        asignadas, orden = [], 1
        for bloque in estructura.bloques(area):
            disponibles = banco_por_materia.get(bloque.materia, [])
            if not disponibles:
                raise ExamenNoDisponible(f"El banco no tiene preguntas de {bloque.materia.value}.")
            elegidas = self._rng.sample(disponibles, min(bloque.cantidad, len(disponibles)))
            for p in elegidas:
                perm = list(range(4))
                self._rng.shuffle(perm)
                asignadas.append(PreguntaAsignada(p, orden, tuple(perm), bloque.puntos))
                orden += 1
        return asignadas


# ------------------------------------------------------------------ State: ciclo de vida del intento
class EstadoIntento(ABC):
    nombre: str

    @abstractmethod
    def responder(self, intento: "IntentoExamen", orden: int, posicion: int, ahora: datetime) -> None: ...

    @abstractmethod
    def finalizar(self, intento: "IntentoExamen", ahora: datetime) -> None: ...


class EnCurso(EstadoIntento):
    nombre = "EN_CURSO"

    def responder(self, intento, orden, posicion, ahora):
        if intento.tiempo_agotado(ahora):
            intento.finalizar(ahora)
            raise ExamenNoDisponible("El tiempo terminó; el examen se calificó con lo respondido.")
        if not 0 <= posicion <= 3:
            raise ValueError("La opción debe ser 0-3")
        intento.asignada(orden).respuesta = posicion

    def finalizar(self, intento, ahora):
        total = sum(a.puntos for a in intento.preguntas) or 1
        ganados = sum(a.puntos for a in intento.preguntas if a.es_correcta)
        intento.nota = round(1000 * ganados / total, 2)       # siempre sobre 1000
        intento.finalizado = min(ahora, intento.limite)
        intento._estado = RENDIDO


class Rendido(EstadoIntento):
    nombre = "RENDIDO"

    def responder(self, intento, orden, posicion, ahora):
        raise ExamenNoDisponible("El examen ya fue rendido.")

    def finalizar(self, intento, ahora):
        raise ExamenNoDisponible("El examen ya fue rendido.")


EN_CURSO, RENDIDO = EnCurso(), Rendido()
_ESTADOS = {e.nombre: e for e in (EN_CURSO, RENDIDO)}


@dataclass
class IntentoExamen:
    identificacion: str
    proceso: str
    area: Area
    iniciado: datetime
    preguntas: List[PreguntaAsignada]
    duracion: timedelta = timedelta(minutes=120)
    nota: Optional[float] = None
    finalizado: Optional[datetime] = None
    id: Optional[int] = None
    _estado: EstadoIntento = field(default=EN_CURSO, repr=False)

    @classmethod
    def con_estado(cls, nombre: str, **datos) -> "IntentoExamen":
        intento = cls(**datos)
        intento._estado = _ESTADOS[nombre]
        return intento

    @property
    def estado(self) -> str:
        return self._estado.nombre

    @property
    def limite(self) -> datetime:
        return self.iniciado + self.duracion

    def tiempo_agotado(self, ahora: datetime) -> bool:
        return ahora >= self.limite

    def asignada(self, orden: int) -> PreguntaAsignada:
        try:
            return self.preguntas[orden - 1]
        except IndexError:
            raise ValueError(f"No existe la pregunta {orden}")

    def responder(self, orden: int, posicion: int, ahora: datetime) -> None:
        self._estado.responder(self, orden, posicion, ahora)

    def finalizar(self, ahora: datetime) -> None:
        self._estado.finalizar(self, ahora)

    def respondidas(self) -> int:
        return sum(1 for a in self.preguntas if a.respuesta is not None)
