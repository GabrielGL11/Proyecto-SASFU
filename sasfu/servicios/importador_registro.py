"""Carga el CSV del Registro Nacional simulado (la fuente externa de personas y notas de grado)."""
import csv
from datetime import date
from pathlib import Path

from sasfu.dominio.accion_afirmativa import AccionAfirmativa
from sasfu.dominio.ciudadano import RegistroCiudadano
from sasfu.dominio.identificacion import crear_identificacion
from sasfu.dominio.usuario import Permiso, Usuario
from sasfu.errores import ErrorSASFU, PermisoDenegado
from sasfu.persistencia.repositorio_registro import RepositorioRegistroSQL
from sasfu.servicios.cargas import ResultadoCarga

COLUMNAS = ["identificacion", "nombres", "apellidos", "fecha_nacimiento", "pais", "nacionalidad", "nota_grado"] + \
           [c.columna for c in AccionAfirmativa]


class ImportadorRegistroCSV:
    def __init__(self, repositorio: RepositorioRegistroSQL):
        self._repo = repositorio

    def importar(self, ruta) -> ResultadoCarga:
        """Importa fila por fila: las filas inválidas se reportan y no detienen la carga."""
        resultado = ResultadoCarga()
        with open(Path(ruta), newline="", encoding="utf-8-sig") as f:
            lector = csv.DictReader(f)
            faltan = [c for c in COLUMNAS if c not in (lector.fieldnames or [])]
            if faltan:
                raise ErrorSASFU(f"Al archivo le faltan columnas: {', '.join(faltan)}")
            for n, fila in enumerate(lector, start=2):
                try:
                    ident = crear_identificacion(fila["identificacion"])
                    registro = RegistroCiudadano(
                        identificacion=ident, nombres=fila["nombres"].strip(), apellidos=fila["apellidos"].strip(),
                        fecha_nacimiento=date.fromisoformat(fila["fecha_nacimiento"]),
                        pais=fila["pais"].strip(), nacionalidad=fila["nacionalidad"].strip(),
                        nota_grado=float(fila["nota_grado"].replace(",", ".")),
                        banderas={c: int(fila[c.columna]) for c in AccionAfirmativa})
                    if not registro.nombres or not registro.apellidos:
                        raise ValueError("nombres y apellidos son obligatorios")
                except (ErrorSASFU, ValueError, KeyError) as e:
                    resultado.errores.append(f"Fila {n} ({fila.get('identificacion')}): {e}")
                    continue
                if self._repo.buscar(ident):
                    resultado.actualizadas += 1
                else:
                    resultado.registradas += 1
                self._repo.guardar(registro)
        return resultado


class ServicioRegistro:
    """Casos de uso del administrador sobre el registro simulado."""

    def __init__(self, repositorio: RepositorioRegistroSQL):
        self._repo = repositorio

    def importar(self, admin: Usuario, ruta) -> ResultadoCarga:
        if not admin.puede(Permiso.GESTIONAR_PROCESO):
            raise PermisoDenegado("Solo el administrador carga el registro.")
        return ImportadorRegistroCSV(self._repo).importar(ruta)

    def total(self) -> int:
        return self._repo.contar()
