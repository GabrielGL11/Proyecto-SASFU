"""Datos del aspirante que sí puede completar o corregir (nombres, apellidos, correo y teléfono).

El registro original no se modifica: el perfil guarda solo lo que el aspirante cambió.
Reglas: debe haber al menos un medio de contacto (correo o teléfono); el otro es opcional.
"""
import re
from dataclasses import dataclass
from typing import Optional

from sasfu.errores import ValidacionPerfil

_NOMBRE = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:[ '\-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*")
_CORREO = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")
_TELEFONO = re.compile(r"09\d{8}")

CAMPOS_EDITABLES = ("nombres", "apellidos", "correo", "telefono")
CAMPOS_REPORTABLES = ("identificacion", "fecha_nacimiento", "nacionalidad", "nota_grado",
                      "acciones_afirmativas", "otro")


def validar_nombre(campo: str, valor: str) -> str:
    valor = " ".join(valor.split())
    if not (2 <= len(valor) <= 60) or not _NOMBRE.fullmatch(valor):
        raise ValidacionPerfil(f"{campo.capitalize()}: use solo letras (2 a 60 caracteres).")
    return valor


def validar_correo(valor: str) -> str:
    valor = valor.strip().lower()
    if len(valor) > 120 or not _CORREO.fullmatch(valor):
        raise ValidacionPerfil("Correo: formato inválido (ejemplo: nombre@dominio.com).")
    return valor


def validar_telefono(valor: str) -> str:
    valor = valor.strip().replace(" ", "")
    if not _TELEFONO.fullmatch(valor):
        raise ValidacionPerfil("Teléfono: debe tener 10 dígitos y empezar con 09 (ejemplo: 0991234567).")
    return valor


VALIDADORES = {"nombres": lambda v: validar_nombre("nombres", v), "apellidos": lambda v: validar_nombre("apellidos", v),
               "correo": validar_correo, "telefono": validar_telefono}


@dataclass(frozen=True)
class PerfilAspirante:
    """Valores vigentes; None en nombres/apellidos significa 'se usa el del registro'."""

    identificacion: str
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    correo: Optional[str] = None
    telefono: Optional[str] = None

    @property
    def contacto_completo(self) -> bool:
        return bool(self.correo or self.telefono)
