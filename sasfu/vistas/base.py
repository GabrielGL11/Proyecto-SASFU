"""Contrato de las vistas: cualquier interfaz (consola, Tkinter, web...) se ejecuta igual."""
from abc import ABC, abstractmethod

from sasfu.controladores.controlador import ControladorSASFU


class Vista(ABC):
    def __init__(self, controlador: ControladorSASFU):
        self._c = controlador

    @abstractmethod
    def ejecutar(self) -> None:
        """Bucle principal de la interfaz."""
