"""Carga del banco de preguntas desde CSV (solo administradores)."""
import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from sasfu.dominio.examen import Materia, Pregunta
from sasfu.dominio.usuario import Permiso, Usuario
from sasfu.errores import PermisoDenegado
from sasfu.persistencia.repositorio_examen import RepositorioBanco


@dataclass
class ResultadoImportacion:
    agregadas: int = 0
    repetidas: int = 0
    errores: List[str] = field(default_factory=list)


class ServicioBanco:
    LETRAS = "ABCD"

    def __init__(self, banco: RepositorioBanco):
        self._banco = banco

    def importar_csv(self, usuario: Usuario, ruta) -> ResultadoImportacion:
        if not usuario.puede(Permiso.CARGAR_BANCO):
            raise PermisoDenegado("Solo el administrador puede cargar el banco de preguntas.")
        res = ResultadoImportacion()
        with open(Path(ruta), newline="", encoding="utf-8") as f:
            for n, fila in enumerate(csv.DictReader(f), start=2):
                try:
                    pregunta = Pregunta(
                        Materia[fila["materia"].strip().upper()], fila["enunciado"].strip(),
                        tuple(fila[c].strip() for c in ("opcion_a", "opcion_b", "opcion_c", "opcion_d")),
                        self.LETRAS.index(fila["correcta"].strip().upper()))
                except (KeyError, ValueError, AttributeError) as e:
                    res.errores.append(f"Fila {n}: {e}")
                    continue
                if self._banco.agregar(pregunta):
                    res.agregadas += 1
                else:
                    res.repetidas += 1
        return res

    def resumen(self):
        return self._banco.contar_por_materia()
