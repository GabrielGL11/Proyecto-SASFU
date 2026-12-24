"""Contraseñas: nunca se guardan en claro. `Hasheador` es la abstracción (DIP/OCP)."""
import hashlib
import hmac
import re
import secrets
from abc import ABC, abstractmethod

from sasfu.errores import ContrasenaInvalida


class Hasheador(ABC):
    @abstractmethod
    def hashear(self, contrasena: str) -> str: ...

    @abstractmethod
    def verificar(self, contrasena: str, almacenado: str) -> bool: ...


class HasheadorPBKDF2(Hasheador):
    """PBKDF2-HMAC-SHA256 con sal aleatoria. Formato: pbkdf2$iteraciones$sal$hash (hex)."""

    def __init__(self, iteraciones: int = 200_000):
        self._iteraciones = iteraciones

    def hashear(self, contrasena):
        sal = secrets.token_bytes(16)
        h = hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, self._iteraciones)
        return f"pbkdf2${self._iteraciones}${sal.hex()}${h.hex()}"

    def verificar(self, contrasena, almacenado):
        try:
            _, iteraciones, sal, esperado = almacenado.split("$")
            h = hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"),
                                    bytes.fromhex(sal), int(iteraciones))
        except (ValueError, TypeError):
            return False
        return hmac.compare_digest(h.hex(), esperado)


class PoliticaContrasena:
    """Reglas de la nueva contraseña."""

    MINIMO = 8

    @classmethod
    def validar(cls, nueva: str, usuario: str) -> None:
        if len(nueva) < cls.MINIMO:
            raise ContrasenaInvalida(f"Debe tener al menos {cls.MINIMO} caracteres.")
        if not re.search(r"[A-Za-z]", nueva) or not re.search(r"\d", nueva):
            raise ContrasenaInvalida("Debe incluir letras y números.")
        if nueva.strip().upper() == usuario.strip().upper():
            raise ContrasenaInvalida("No puede ser igual a su identificación o usuario.")
