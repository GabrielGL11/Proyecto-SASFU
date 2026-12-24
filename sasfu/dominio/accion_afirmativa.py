"""Condiciones de acción afirmativa que pueden dar puntos adicionales (banderas 1/0)."""
from enum import Enum


class Bloque(Enum):
    GENERAL = "general"
    VULNERABILIDAD = "vulnerabilidad"   # tope configurable de puntos por bloque


class AccionAfirmativa(Enum):
    """valor = nombre de columna en la base; etiqueta; bloque; puntos por defecto."""

    CONDICION_SOCIOECONOMICA = ("condicion_socioeconomica", "Condición socioeconómica", Bloque.GENERAL, 15)
    RURALIDAD = ("ruralidad", "Ruralidad", Bloque.GENERAL, 5)
    TERRITORIALIDAD = ("territorialidad", "Territorialidad", Bloque.GENERAL, 10)
    PUEBLOS_NACIONALIDADES = ("pueblos_nacionalidades", "Pueblos y nacionalidades", Bloque.GENERAL, 10)
    DISCAPACIDAD = ("discapacidad", "Discapacidad", Bloque.VULNERABILIDAD, 5)
    BONO_JGL = ("bono_jgl", "Bono Joaquín Gallegos Lara", Bloque.VULNERABILIDAD, 5)
    VICTIMA_VIOLENCIA = ("victima_violencia", "Víctima de violencia", Bloque.VULNERABILIDAD, 5)
    MIGRANTE_RETORNADO = ("migrante_retornado", "Migrante retornado", Bloque.VULNERABILIDAD, 5)
    FEMICIDIO = ("femicidio", "Víctima indirecta de femicidio", Bloque.VULNERABILIDAD, 5)
    ENFERMEDAD_CATASTROFICA = ("enfermedad_catastrofica", "Enfermedad catastrófica", Bloque.VULNERABILIDAD, 5)
    CASA_ACOGIDA = ("casa_acogida", "Casa de acogida", Bloque.VULNERABILIDAD, 5)

    def __init__(self, columna, etiqueta, bloque, puntos_defecto):
        self.columna = columna
        self.etiqueta = etiqueta
        self.bloque = bloque
        self.puntos_defecto = puntos_defecto
