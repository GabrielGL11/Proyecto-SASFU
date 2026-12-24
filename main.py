"""Punto de entrada.  python main.py [consola|grafica]"""
import sys

from sasfu.aplicacion import crear_aplicacion
from sasfu.controladores.controlador import ControladorSASFU


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else "consola"
    controlador = ControladorSASFU(crear_aplicacion())
    if modo == "grafica":
        from sasfu.vistas.grafica import VistaGrafica
        vista = VistaGrafica(controlador)
    else:
        from sasfu.vistas.consola import VistaConsola
        vista = VistaConsola(controlador)
    vista.ejecutar()


if __name__ == "__main__":
    main()
