"""Identificación del aspirante: cédula ecuatoriana o pasaporte.

`Identificacion` es abstracta; `Cedula` y `Pasaporte` la especializan (herencia +
polimorfismo). El resto del sistema solo usa la interfaz común. Son objetos de valor:
inmutables, comparables por valor y no se pueden crear si son inválidos.
"""
import re
from abc import ABC, abstractmethod
from functools import singledispatch

from sasfu.errores import IdentificacionInvalida

PROVINCIAS = {
    1: "Azuay", 2: "Bolívar", 3: "Cañar", 4: "Carchi", 5: "Cotopaxi", 6: "Chimborazo",
    7: "El Oro", 8: "Esmeraldas", 9: "Guayas", 10: "Imbabura", 11: "Loja",
    12: "Los Ríos", 13: "Manabí", 14: "Morona Santiago", 15: "Napo", 16: "Pastaza",
    17: "Pichincha", 18: "Tungurahua", 19: "Zamora Chinchipe", 20: "Galápagos",
    21: "Sucumbíos", 22: "Orellana", 23: "Santo Domingo de los Tsáchilas",
    24: "Santa Elena", 30: "Ecuatorianos residentes en el exterior",
}


class Identificacion(ABC):
    """Contrato común de los documentos de identidad."""

    __slots__ = ("_valor",)

    def __init__(self, valor: str):
        valor = str(valor).strip().upper()
        self._validar(valor)
        object.__setattr__(self, "_valor", valor)

    @classmethod
    @abstractmethod
    def _validar(cls, valor: str) -> None:
        """Lanza IdentificacionInvalida si el valor no es correcto."""

    @property
    @abstractmethod
    def tipo(self) -> str:
        """'CEDULA' o 'PASAPORTE'."""

    @property
    def valor(self) -> str:
        return self._valor

    def __setattr__(self, nombre, valor):
        raise AttributeError("Identificacion es inmutable")

    def __eq__(self, otro):
        return isinstance(otro, Identificacion) and self.valor == otro.valor

    def __hash__(self):
        return hash(self.valor)

    def __str__(self):
        return self.valor

    def __repr__(self):
        return f"{type(self).__name__}('{self.valor}')"


class Cedula(Identificacion):
    """Cédula ecuatoriana de 10 dígitos con validación completa."""

    __slots__ = ()
    _COEFICIENTES = (2, 1, 2, 1, 2, 1, 2, 1, 2)

    @property
    def tipo(self) -> str:
        return "CEDULA"

    @classmethod
    def _validar(cls, valor: str) -> None:
        if not re.fullmatch(r"\d{10}", valor):
            raise IdentificacionInvalida("La cédula debe tener exactamente 10 dígitos numéricos.")
        if int(valor[:2]) not in PROVINCIAS:
            raise IdentificacionInvalida("Código de provincia inválido (debe ser 01-24 o 30).")
        if int(valor[2]) > 5:
            raise IdentificacionInvalida("El tercer dígito debe estar entre 0 y 5 (persona natural).")
        if cls.digito_verificador(valor[:9]) != int(valor[9]):
            raise IdentificacionInvalida("El dígito verificador de la cédula no es correcto.")

    @classmethod
    def digito_verificador(cls, nueve_digitos: str) -> int:
        """Algoritmo módulo 10: coeficientes 2,1,2,1..., productos >9 menos 9."""
        suma = 0
        for digito, coef in zip(nueve_digitos, cls._COEFICIENTES):
            producto = int(digito) * coef
            suma += producto - 9 if producto > 9 else producto
        return (10 - suma % 10) % 10

    @property
    def provincia(self) -> str:
        return PROVINCIAS[int(self.valor[:2])]


class Pasaporte(Identificacion):
    """Pasaporte extranjero: 5 a 20 caracteres alfanuméricos."""

    __slots__ = ()

    @property
    def tipo(self) -> str:
        return "PASAPORTE"

    @classmethod
    def _validar(cls, valor: str) -> None:
        if not re.fullmatch(r"[A-Z0-9]{5,20}", valor):
            raise IdentificacionInvalida("El pasaporte debe tener de 5 a 20 letras o números.")
        if re.fullmatch(r"\d{10}", valor):
            raise IdentificacionInvalida("Un número de 10 dígitos se ingresa como cédula.")


@singledispatch
def crear_identificacion(dato) -> Identificacion:
    """Fábrica con 'sobrecarga' (singledispatch): acepta str, int o una Identificacion."""
    raise TypeError(f"No se puede crear una identificación desde {type(dato).__name__}")


@crear_identificacion.register
def _(dato: Identificacion) -> Identificacion:
    return dato


@crear_identificacion.register
def _(dato: int) -> Identificacion:
    # un int pierde el cero inicial de las provincias 01-09
    return crear_identificacion(str(dato).zfill(10))


@crear_identificacion.register
def _(dato: str) -> Identificacion:
    limpio = dato.strip()
    if re.fullmatch(r"\d{10}", limpio):
        return Cedula(limpio)
    return Pasaporte(limpio)
